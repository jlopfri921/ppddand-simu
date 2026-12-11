from datetime import datetime, timedelta, timezone
from typing import Literal
import secrets
import psycopg
from psycopg.rows import dict_row
from psycopg.errors import UniqueViolation
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from security import require_admin, hasher, digest

router=APIRouter()
Role=Literal["manager","applicator","corrector","analysis","results","leadership"]
class TeacherInput(BaseModel):
    idea_id:str=Field(pattern=r"^[a-zA-Z0-9._-]{1,100}$")
    email:str=Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",max_length=254)
    roles:list[Role]=Field(min_length=1,max_length=6)
class Activation(BaseModel):
    code:str=Field(min_length=32,max_length=100)
    password:str=Field(min_length=12,max_length=256)
class Permissions(BaseModel):
    enabled:bool
    roles:list[Role]=Field(min_length=1,max_length=6)

def audit(conn,event,teacher_id):
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"{event}:{teacher_id}",))
def issue():
    code=secrets.token_urlsafe(32)
    return code,digest(code),datetime.now(timezone.utc)+timedelta(hours=24)

@router.get("/api/admin/teachers",dependencies=[Depends(require_admin)])
def list_teachers(response:Response):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"teachers":conn.execute("SELECT id,idea_id,email,roles,enabled,password_hash IS NOT NULL AS activated FROM teachers ORDER BY idea_id").fetchall()}

@router.post("/api/admin/teachers",status_code=201,dependencies=[Depends(require_admin)])
def add_teacher(body:TeacherInput,response:Response):
    code,h,expiry=issue()
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO teachers(idea_id,email,roles,activation_hash,activation_expires) VALUES (%s,%s,%s,%s,%s) RETURNING id",(body.idea_id.lower(),body.email.lower(),sorted(set(body.roles)),h,expiry)).fetchone()
            audit(conn,"teacher_created",row[0])
    except UniqueViolation:
        raise HTTPException(409,"Identificador o correo existente")
    response.headers["Cache-Control"]="no-store"
    return {"id":row[0],"activation_code":code,"expires_at":expiry}

@router.put("/api/admin/teachers/{teacher_id}/permissions",dependencies=[Depends(require_admin)])
def permissions(teacher_id:int,body:Permissions):
    with psycopg.connect() as conn:
        row=conn.execute("UPDATE teachers SET enabled=%s,roles=%s WHERE id=%s RETURNING id",(body.enabled,sorted(set(body.roles)),teacher_id)).fetchone()
        if not row: raise HTTPException(404,"Docente inexistente")
        conn.execute("DELETE FROM teacher_sessions WHERE teacher_id=%s",(teacher_id,))
        if not body.enabled:
            conn.execute("UPDATE teachers SET activation_hash=NULL,activation_expires=NULL WHERE id=%s",(teacher_id,))
        audit(conn,"teacher_permissions_changed",teacher_id)
    return {"ok":True}

@router.post("/api/admin/teachers/{teacher_id}/activation",dependencies=[Depends(require_admin)])
def reissue(teacher_id:int,response:Response):
    code,h,expiry=issue()
    with psycopg.connect() as conn:
        row=conn.execute("UPDATE teachers SET activation_hash=%s,activation_expires=%s WHERE id=%s AND enabled AND password_hash IS NULL RETURNING id",(h,expiry,teacher_id)).fetchone()
        if not row: raise HTTPException(409,"Docente no disponible para activación")
        audit(conn,"teacher_activation_reissued",teacher_id)
    response.headers["Cache-Control"]="no-store"
    return {"activation_code":code,"expires_at":expiry}

@router.post("/api/teacher/activate")
def activate(body:Activation):
    if body.password.casefold()=="admin": raise HTTPException(422,"Contraseña no válida")
    with psycopg.connect() as conn:
        row=conn.execute("SELECT id FROM teachers WHERE activation_hash=%s AND activation_expires>now() AND enabled AND password_hash IS NULL FOR UPDATE",(digest(body.code),)).fetchone()
        if not row: raise HTTPException(400,"Código no válido o caducado")
        conn.execute("UPDATE teachers SET password_hash=%s,activation_hash=NULL,activation_expires=NULL WHERE id=%s",(hasher.hash(body.password),row[0]))
        audit(conn,"teacher_activated",row[0])
    return {"activated":True}
