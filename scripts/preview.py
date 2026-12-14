"""One-time, local sample data for the disposable preview project only."""
import os
import secrets
from getpass import getpass

import psycopg
import exams
import teachers

MARK = "local_teacher_preview_v1"
ROLES = ["manager", "applicator", "corrector", "analysis", "results", "leadership"]


def prepare():
    if os.getenv("PPDD_SAMPLE_MODE") != "isolated-local-preview":
        raise SystemExit("Solo para el proyecto local de prueba.")
    with psycopg.connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(62104, 2)")
        if conn.execute("SELECT 1 FROM admin_credentials").fetchone():
            raise SystemExit("Hay una cuenta de administracion. No se modificara esta instalacion.")
        if conn.execute("SELECT 1 FROM security_audit WHERE event=%s", (MARK,)).fetchone():
            print("La prueba ya existe. Se conserva la clave de docente.")
            return
        if conn.execute("""SELECT 1 WHERE EXISTS(SELECT FROM teachers)
            OR EXISTS(SELECT FROM convocations) OR EXISTS(SELECT FROM academic_years)
            OR EXISTS(SELECT FROM bank_questions)""").fetchone():
            raise SystemExit("La base no esta vacia. No se modificara.")
        password = getpass("Elige una clave de prueba para docente (12-256 caracteres): ")
        if not 12 <= len(password) <= 256 or password != getpass("Repite la clave: "):
            raise SystemExit("Clave corta o distinta. Repite el inicio de prueba.")
        uid = conn.execute("""INSERT INTO teachers(idea_id,email,roles,password_hash)
            VALUES('docente','docente@example.invalid',%s,%s) RETURNING id""",
            (ROLES, teachers.hasher.hash(password))).fetchone()[0]
        year = conn.execute("INSERT INTO academic_years(start_year,active) VALUES(2026,true) RETURNING id").fetchone()[0]
        for group in ("2 ESO A", "2 ESO B"):
            conn.execute("""INSERT INTO training_groups(year_id,name,capacity,exceptional_authorized,grade_code)
                VALUES(%s,%s,30,false,'eso_2')""", (year, group))
        token = teachers.digest(secrets.token_urlsafe(32))
        conn.execute("INSERT INTO teacher_sessions VALUES (%s,%s,now()+interval '5 minutes')", (token, uid))
        user = teachers.TeacherPrincipal(dict(id=uid, roles=ROLES), token)
        for key in ("mat", "len", "eng", "fra", "costa"):
            result = exams.load_starter(exams.StarterConfirmation(confirmed=True, collection=key),
                                        user, transaction=conn)
            if result["question_count"] != 20:
                raise RuntimeError("Coleccion de prueba incompleta")
        conn.execute("DELETE FROM teacher_sessions WHERE token_hash=%s", (token,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)", (MARK,))
    print("Muestra preparada. 2 grupos, 5 borradores y 100 actividades.")


if __name__ == "__main__":
    prepare()
