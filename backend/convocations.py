from datetime import datetime
import secrets
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from security import digest
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field,field_validator
from teachers import require_roles

router=APIRouter(prefix="/api/teacher/convocations")
manager=require_roles("manager")
reader=require_roles("manager","applicator")

class ConvocationInput(BaseModel):
    group_id:int=Field(gt=0)
    subject_id:int=Field(gt=0)
    title:str=Field(min_length=1,max_length=160)
    part:str=Field(min_length=1,max_length=80)
    scheduled_at:datetime
    duration_minutes:int=Field(ge=5,le=240)
    @field_validator("scheduled_at")
    @classmethod
    def timezone_required(cls,v):
        if v.utcoffset() is None: raise ValueError("Fecha con zona horaria obligatoria")
        return v
    @field_validator("title","part")
    @classmethod
    def nonempty(cls,v):
        if not v.strip(): raise ValueError("Campo obligatorio")
        return v.strip()

def check_catalog(conn,body):
    if not conn.execute("SELECT 1 FROM training_groups g JOIN academic_years y ON y.id=g.year_id WHERE g.id=%s AND y.active",(body.group_id,)).fetchone():
        raise HTTPException(422,"Grupo del curso activo obligatorio")
    if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():
        raise HTTPException(422,"Materia activa obligatoria")

@router.get("/catalog")
def catalog(response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"groups":conn.execute("SELECT g.id,g.name,g.capacity,y.start_year FROM training_groups g JOIN academic_years y ON y.id=g.year_id WHERE y.active ORDER BY g.name").fetchall(),"subjects":conn.execute("SELECT id,code,name FROM subjects WHERE active ORDER BY id").fetchall()}

@router.get("")
def list_convocations(response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        # Managers see their own drafts; applicators see assigned convocations.
        return {"convocations":conn.execute("SELECT c.*,g.name AS group_name,s.name AS subject_name FROM convocations c JOIN training_groups g ON g.id=c.group_id JOIN subjects s ON s.id=c.subject_id WHERE (%s AND c.created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s)) ORDER BY c.scheduled_at DESC,c.id DESC",("manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchall()}

@router.post("",status_code=201)
def create(body:ConvocationInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        check_catalog(conn,body)
        row=conn.execute("INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,duration_minutes) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",(body.group_id,body.subject_id,user["id"],body.title,body.part,body.scheduled_at,body.duration_minutes)).fetchone()
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_created:{row[0]}:teacher:{user['id']}",))
    return {"id":row[0],"status":"draft"}

@router.put("/{convocation_id}")
def edit(convocation_id:int,body:ConvocationInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        check_catalog(conn,body)
        row=conn.execute("UPDATE convocations SET exam_version_id=NULL,group_id=%s,subject_id=%s,title=%s,part=%s,scheduled_at=%s,duration_minutes=%s WHERE id=%s AND created_by=%s AND status='draft' AND NOT EXISTS (SELECT 1 FROM participants p WHERE p.convocation_id=convocations.id) RETURNING id",(body.group_id,body.subject_id,body.title,body.part,body.scheduled_at,body.duration_minutes,convocation_id,user["id"])).fetchone()
        if not row: raise HTTPException(404,"Borrador no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_updated:{convocation_id}:teacher:{user['id']}",))
    return {"ok":True}

@router.post("/{convocation_id}/cancel")
def cancel(convocation_id:int,user=Depends(manager)):
    with psycopg.connect() as conn:
        row=conn.execute("UPDATE convocations SET status='cancelled' WHERE id=%s AND created_by=%s AND status='draft' RETURNING id",(convocation_id,user["id"])).fetchone()
        if not row: raise HTTPException(404,"Borrador no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_cancelled:{convocation_id}:teacher:{user['id']}",))
    return {"ok":True}


class Assignment(BaseModel):
    teacher_ids:list[int]=Field(max_length=20)
class Generate(BaseModel):
    count:int=Field(ge=1,le=33)
class Distributed(BaseModel):
    distributed:bool

def owned_draft(conn,cid,user):
    row=conn.execute("SELECT c.id,g.capacity FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE c.id=%s AND c.created_by=%s AND c.status='draft' FOR UPDATE OF c",(cid,user["id"])).fetchone()
    if not row: raise HTTPException(404,"Borrador no disponible")
    return row

def accessible(conn,cid,user):
    row=conn.execute("SELECT id FROM convocations c WHERE id=%s AND status='draft' AND ((%s AND created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE",(cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
    if not row: raise HTTPException(404,"Convocatoria no disponible")

@router.get("/applicators")
def applicators(user=Depends(manager)):
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"teachers":conn.execute("SELECT id,idea_id FROM teachers WHERE enabled AND password_hash IS NOT NULL AND 'applicator'=ANY(roles) ORDER BY idea_id").fetchall()}

@router.put("/{cid}/applicators")
def assign(cid:int,body:Assignment,user=Depends(manager)):
    with psycopg.connect() as conn:
        owned_draft(conn,cid,user)
        ids=sorted(set(body.teacher_ids))
        for tid in ids:
            if not conn.execute("SELECT 1 FROM teachers WHERE id=%s AND enabled AND password_hash IS NOT NULL AND 'applicator'=ANY(roles)",(tid,)).fetchone():
                raise HTTPException(422,"Aplicador no disponible")
        conn.execute("DELETE FROM convocation_applicators WHERE convocation_id=%s",(cid,))
        for tid in ids:
            conn.execute("INSERT INTO convocation_applicators VALUES (%s,%s)",(cid,tid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"applicators_assigned:{cid}:teacher:{user['id']}",))
    return {"ok":True}

@router.get("/{cid}/participants")
def participants(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        accessible(conn,cid,user)
        rows=conn.execute("SELECT position,distributed FROM participants WHERE convocation_id=%s ORDER BY position",(cid,)).fetchall()
        assigned=conn.execute("SELECT teacher_id FROM convocation_applicators WHERE convocation_id=%s ORDER BY teacher_id",(cid,)).fetchall()
    return {"participants":[{"position":p,"username":f"SIM{cid}-{p:02d}","distributed":d} for p,d in rows],"applicator_ids":[x[0] for x in assigned]}

@router.post("/{cid}/credentials")
def credentials(cid:int,body:Generate,user=Depends(manager)):
    with psycopg.connect() as conn:
        _,capacity=owned_draft(conn,cid,user)
        if body.count>capacity: raise HTTPException(422,"Capacidad excedida")
        if conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s AND distributed",(cid,)).fetchone():
            raise HTTPException(409,"No se pueden regenerar credenciales repartidas")
        conn.execute("DELETE FROM participants WHERE convocation_id=%s",(cid,))
        buffer=BytesIO()
        pdf=canvas.Canvas(buffer,pagesize=A4)
        for p in range(1,body.count+1):
            password=secrets.token_urlsafe(16)
            conn.execute("INSERT INTO participants(convocation_id,position,password_hash) VALUES (%s,%s,%s)",(cid,p,digest(password)))
            k=(p-1)%8
            x=35+(k%2)*265
            y=640-(k//2)*180
            pdf.rect(x,y,250,155)
            pdf.setFont("Helvetica-Bold",12)
            pdf.drawString(x+10,y+132,"PPDDAND-SIMU | Acceso ficticio")
            pdf.setFont("Helvetica",11)
            pdf.drawString(x+10,y+105,f"Convocatoria: SIM-{cid}")
            pdf.drawString(x+10,y+84,f"Usuario: SIM{cid}-{p:02d}")
            pdf.drawString(x+10,y+63,f"Clave: {password}")
            pdf.setFont("Helvetica",9)
            pdf.drawString(x+10,y+36,"No usar credenciales reales de Seneca.")
            pdf.drawString(x+10,y+20,"Material privado de entrenamiento.")
            if k==7: pdf.showPage()
        pdf.save()
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"credentials_generated:{cid}:teacher:{user['id']}",))
    return Response(buffer.getvalue(),media_type="application/pdf",headers={"Cache-Control":"no-store","Content-Disposition":f'attachment; filename="SIM-{cid}-tarjetas.pdf"'})

@router.put("/{cid}/participants/{position}/distributed")
def distribute(cid:int,position:int,body:Distributed,user=Depends(reader)):
    with psycopg.connect() as conn:
        accessible(conn,cid,user)
        row=conn.execute("UPDATE participants SET distributed=%s WHERE convocation_id=%s AND position=%s RETURNING position",(body.distributed,cid,position)).fetchone()
        if not row: raise HTTPException(404,"Participante inexistente")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"distribution_updated:{cid}:{position}:teacher:{user['id']}",))
    return {"ok":True}


@router.post("/{cid}/open")
def open_convocation(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        accessible(conn,cid,user)
        row=conn.execute("SELECT exam_version_id FROM convocations WHERE id=%s",(cid,)).fetchone()
        if not row[0]: raise HTTPException(409,"Vincule un modelo de prueba")
        if not conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s",(cid,)).fetchone():
            raise HTTPException(409,"Genere las credenciales")
        if not conn.execute("SELECT 1 FROM convocation_applicators a JOIN teachers t ON t.id=a.teacher_id WHERE a.convocation_id=%s AND t.enabled AND t.password_hash IS NOT NULL AND 'applicator'=ANY(t.roles)",(cid,)).fetchone():
            raise HTTPException(409,"Asigne un aplicador activo")
        conn.execute("UPDATE convocations SET status='open',opened_at=now() WHERE id=%s",(cid,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_opened:{cid}:teacher:{user['id']}",))
    return {"status":"open"}

@router.post("/{cid}/close")
def close_convocation(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT id FROM convocations c WHERE id=%s AND status='open' AND ((%s AND created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE",(cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
        if not row: raise HTTPException(404,"Convocatoria abierta no disponible")
        conn.execute("UPDATE convocations SET status='closed',closed_at=now() WHERE id=%s",(cid,))
        conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s",(cid,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_closed:{cid}:teacher:{user['id']}",))
    return {"status":"closed"}
