"""Atomic preparation of common exam versions for groups in the active year."""
from datetime import datetime
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field,field_validator,model_validator
from teachers import require_roles
router=APIRouter(prefix="/api/teacher/campaigns")
manager=require_roles("manager")
class GroupSchedule(BaseModel):
    group_id:int=Field(gt=0)
    scheduled_at:datetime
    @field_validator("scheduled_at")
    @classmethod
    def timezone_required(cls,v):
        if v.utcoffset() is None:raise ValueError("Fecha con zona horaria obligatoria")
        return v
class Campaign(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    exam_version_id:int=Field(gt=0)
    groups:list[GroupSchedule]=Field(min_length=1,max_length=100)
    @model_validator(mode="after")
    def unique_groups(self):
        if not self.title.strip() or len({g.group_id for g in self.groups})!=len(self.groups):raise ValueError("Título y grupos únicos obligatorios")
        return self
@router.get("")
def library(response:Response,limit:int=Query(default=25,ge=1,le=100),offset:int=Query(default=0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"campaigns":conn.execute("""SELECT c.*,m.title AS model_title,s.name AS subject_name,
        (SELECT count(*) FROM convocations v WHERE v.campaign_id=c.id) AS group_count
        FROM evaluation_campaigns c JOIN exam_versions e ON e.id=c.exam_version_id JOIN exam_models m ON m.id=e.model_id JOIN subjects s ON s.id=c.subject_id
        WHERE c.owner_id=%s ORDER BY c.id DESC LIMIT %s OFFSET %s""",(user["id"],limit,offset)).fetchall()}
@router.get("/{campaign_id}")
def detail(campaign_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT * FROM evaluation_campaigns WHERE id=%s AND owner_id=%s",(campaign_id,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Campaña no disponible")
        groups=conn.execute("SELECT c.id,c.group_id,g.name AS group_name,c.scheduled_at,c.status,c.duration_minutes,c.exam_version_id FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE c.campaign_id=%s ORDER BY g.name",(campaign_id,)).fetchall()
        return {"campaign":row,"convocations":groups}
@router.post("",status_code=201)
def create(body:Campaign,user=Depends(manager)):
    with psycopg.connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(27002027)")
        year=conn.execute("SELECT id FROM academic_years WHERE active").fetchone()
        if not year:raise HTTPException(422,"Curso activo obligatorio")
        model=conn.execute("SELECT m.subject_id,v.content FROM exam_versions v JOIN exam_models m ON m.id=v.model_id JOIN subjects s ON s.id=m.subject_id WHERE v.id=%s AND s.active",(body.exam_version_id,)).fetchone()
        if not model:raise HTTPException(422,"Modelo no disponible")
        policy=model[1].get("evaluation")
        if not policy or policy.get("mode") not in ("faithful","training"):raise HTTPException(422,"Modelo con política de evaluación versionada obligatorio")
        duration=policy["duration_minutes"]
        ids=[g.group_id for g in body.groups]
        if conn.execute("SELECT count(*) FROM training_groups WHERE year_id=%s AND id=ANY(%s)",(year[0],ids)).fetchone()[0]!=len(ids):raise HTTPException(422,"Todos los grupos deben pertenecer al curso activo")
        campaign=conn.execute("INSERT INTO evaluation_campaigns(year_id,subject_id,exam_version_id,owner_id,title,duration_minutes,mode) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",(year[0],model[0],body.exam_version_id,user["id"],body.title.strip(),duration,policy["mode"])).fetchone()[0]
        created=[]
        for g in body.groups:
            cid=conn.execute("INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,duration_minutes,exam_version_id,campaign_id) VALUES (%s,%s,%s,%s,'Prueba completa',%s,%s,%s,%s) RETURNING id",(g.group_id,model[0],user["id"],body.title.strip(),g.scheduled_at,duration,body.exam_version_id,campaign)).fetchone()[0]
            created.append(cid)
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"campaign_created:{campaign}:teacher:{user['id']}",))
    return {"id":campaign,"convocation_ids":created,"duration_minutes":duration,"mode":policy["mode"]}
