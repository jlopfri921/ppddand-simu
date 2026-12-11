"""Recovery actions are limited to the trusted server console."""
import argparse
import os
import secrets
from getpass import getpass
from pathlib import Path
import psycopg
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from security import hasher, verify, digest

def new_password():
    p=getpass("Nueva contraseña (12–256 caracteres): ")
    if not 12<=len(p)<=256 or p.casefold()=="admin" or p!=getpass("Repita la contraseña: "):
        raise SystemExit("Contraseña inválida o no coincidente")
    return p

def make_codes():
    return [secrets.token_hex(16) for _ in range(25)]

def write_pdf(path,codes):
    # Exclusive creation and owner-only permissions; never overwrite existing secrets.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"wb") as stream:
            doc=canvas.Canvas(stream,pagesize=A4)
            doc.setTitle("PPDDAND-SIMU - Recuperacion privada")
            doc.setFont("Helvetica-Bold",16)
            doc.drawString(35,795,"PPDDAND-SIMU | Recuperacion privada")
            doc.setFont("Helvetica",10)
            doc.drawString(35,775,"25 codigos de un solo uso. Custodiar fuera del servidor.")
            for i,code in enumerate(codes):
                x=35+(i%5)*105
                y=700-(i//5)*100
                doc.rect(x,y,105,90)
                doc.setFont("Helvetica-Bold",10)
                doc.drawString(x+6,y+68,f"{chr(65+i//5)}{i%5+1}")
                doc.setFont("Courier",9)
                for j in range(4):
                    doc.drawString(x+8,y+48-j*11,code[j*8:(j+1)*8])
            doc.save()
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise

def enroll(path):
    password=getpass("Contraseña actual: ")
    question=input("Pregunta secreta complementaria: ").strip()
    answer=getpass("Respuesta secreta: ").strip()
    if not 5<=len(question)<=200 or not 4<=len(answer)<=256:
        raise SystemExit("Pregunta o respuesta no válida")
    codes=make_codes()
    created=False
    try:
        with psycopg.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(27002026)")
            row=conn.execute("SELECT password_hash FROM admin_credentials WHERE id=1 FOR UPDATE").fetchone()
            if not row or not verify(row[0],password):
                raise SystemExit("Credenciales incorrectas")
            write_pdf(path,codes)
            created=True
            conn.execute("INSERT INTO admin_recovery VALUES (1,%s,%s) ON CONFLICT(id) DO UPDATE SET question=excluded.question,answer_hash=excluded.answer_hash",(question,hasher.hash(answer)))
            conn.execute("DELETE FROM recovery_codes")
            for i,code in enumerate(codes,1):
                conn.execute("INSERT INTO recovery_codes(position,code_hash) VALUES (%s,%s)",(i,digest(code)))
            conn.execute("DELETE FROM admin_sessions")
            conn.execute("UPDATE admin_credentials SET configured=true WHERE id=1")
            conn.execute("INSERT INTO security_audit(event) VALUES ('recovery_enrolled')")
    except BaseException:
        if created:
            Path(path).unlink(missing_ok=True)
        raise
    print("Matriz creada. Copie el PDF a un soporte privado y elimine la copia del servidor.")

def recover():
    with psycopg.connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(27002026)")
        row=conn.execute("SELECT question,answer_hash FROM admin_recovery WHERE id=1").fetchone()
        if not row:
            raise SystemExit("Recuperación no configurada")
        print(row[0])
        answer=getpass("Respuesta: ").strip()
        code="".join(getpass("Código de recuperación: ").split()).lower()
        match=conn.execute("SELECT position FROM recovery_codes WHERE code_hash=%s AND used_at IS NULL FOR UPDATE",(digest(code),)).fetchone()
        if not match or not verify(row[1],answer):
            raise SystemExit("Recuperación rechazada")
        password=new_password()
        conn.execute("UPDATE recovery_codes SET used_at=now() WHERE position=%s",(match[0],))
        conn.execute("UPDATE admin_credentials SET password_hash=%s WHERE id=1",(hasher.hash(password),))
        conn.execute("DELETE FROM admin_sessions")
        conn.execute("UPDATE admin_login_guard SET failures=0,blocked_until=NULL WHERE id=1")
        conn.execute("INSERT INTO security_audit(event) VALUES ('password_recovered')")
    print("Contraseña actualizada; sesiones anteriores revocadas.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["enroll","recover"])
    parser.add_argument("--pdf",default="/tmp/ppdd-recovery.pdf")
    args=parser.parse_args()
    enroll(args.pdf) if args.action=="enroll" else recover()
