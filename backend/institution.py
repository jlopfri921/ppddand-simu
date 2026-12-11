from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from psycopg.rows import dict_row
from psycopg.errors import UniqueViolation, ForeignKeyViolation
import psycopg
from security import require_admin

router=APIRouter(prefix="/api/admin/institution", dependencies=[Depends(require_admin)])

class InstitutionInput(BaseModel):
    name: str = Field(min_length=1,max_length=200)
    code: str = Field(max_length=30)
    locality: str = Field(max_length=120)
    province: str = Field(max_length=120)
    contact_email: str = Field(max_length=254)

class YearInput(BaseModel):
    start_year: int = Field(ge=2000,le=2200)

class SubjectInput(BaseModel):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{1,23}$")
    name: str = Field(min_length=1,max_length=120)
    language: str | None = Field(default=None,max_length=35,pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")

class GroupInput(BaseModel):
    year_id: int
    name: str = Field(min_length=1,max_length=100)
    capacity: int = Field(default=33,ge=1,le=33)

def audit(conn,event):
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(event,))

@router.get("")
def get_config():
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"institution":conn.execute("SELECT name,code,locality,province,contact_email FROM institution WHERE id=1").fetchone(),
                "years":conn.execute("SELECT * FROM academic_years ORDER BY start_year DESC").fetchall(),
                "subjects":conn.execute("SELECT * FROM subjects ORDER BY id").fetchall(),
                "groups":conn.execute("SELECT * FROM training_groups ORDER BY year_id,name").fetchall()}

@router.put("")
def update_config(body:InstitutionInput):
    if not body.name.strip():
        raise HTTPException(422,"Nombre obligatorio")
    with psycopg.connect() as conn:
        conn.execute("UPDATE institution SET name=%s,code=%s,locality=%s,province=%s,contact_email=%s WHERE id=1",
                     tuple(v.strip() for v in (body.name,body.code,body.locality,body.province,body.contact_email)))
        audit(conn,"institution_updated")
    return {"ok":True}

@router.post("/years",status_code=201)
def add_year(body:YearInput):
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO academic_years(start_year,active) VALUES (%s,false) RETURNING id",(body.start_year,)).fetchone()
            audit(conn,"academic_year_created")
        return {"id":row[0]}
    except UniqueViolation:
        raise HTTPException(409,"Curso existente")

@router.put("/years/{year_id}/activate")
def activate_year(year_id:int):
    with psycopg.connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(27002027)")
        if not conn.execute("SELECT 1 FROM academic_years WHERE id=%s",(year_id,)).fetchone():
            raise HTTPException(404,"Curso inexistente")
        conn.execute("UPDATE academic_years SET active=false WHERE active")
        conn.execute("UPDATE academic_years SET active=true WHERE id=%s",(year_id,))
        audit(conn,"academic_year_activated")
    return {"ok":True}

@router.post("/subjects",status_code=201)
def add_subject(body:SubjectInput):
    if not body.name.strip():
        raise HTTPException(422,"Nombre obligatorio")
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO subjects(code,name,language,active) VALUES (%s,%s,%s,true) RETURNING id",(body.code,body.name.strip(),body.language)).fetchone()
            audit(conn,"subject_created")
        return {"id":row[0]}
    except UniqueViolation:
        raise HTTPException(409,"Código existente")

@router.post("/groups",status_code=201)
def add_group(body:GroupInput):
    if not body.name.strip():
        raise HTTPException(422,"Nombre obligatorio")
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO training_groups(year_id,name,capacity) VALUES (%s,%s,%s) RETURNING id",(body.year_id,body.name.strip(),body.capacity)).fetchone()
            audit(conn,"training_group_created")
        return {"id":row[0]}
    except UniqueViolation:
        raise HTTPException(409,"Grupo existente en ese curso")
    except ForeignKeyViolation:
        raise HTTPException(404,"Curso inexistente")
