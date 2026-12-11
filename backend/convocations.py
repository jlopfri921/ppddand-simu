from datetime import datetime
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
        # Initial scope: manager owns drafts. Applicator assignments will be added
        # before any applicant data or published schedules become accessible.
        if "manager" not in user["roles"]: return {"convocations":[]}
        return {"convocations":conn.execute("SELECT c.*,g.name AS group_name,s.name AS subject_name FROM convocations c JOIN training_groups g ON g.id=c.group_id JOIN subjects s ON s.id=c.subject_id WHERE c.created_by=%s ORDER BY c.scheduled_at DESC,c.id DESC",(user["id"],)).fetchall()}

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
        row=conn.execute("UPDATE convocations SET group_id=%s,subject_id=%s,title=%s,part=%s,scheduled_at=%s,duration_minutes=%s WHERE id=%s AND created_by=%s AND status='draft' RETURNING id",(body.group_id,body.subject_id,body.title,body.part,body.scheduled_at,body.duration_minutes,convocation_id,user["id"])).fetchone()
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
