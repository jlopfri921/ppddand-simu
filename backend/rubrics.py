from decimal import Decimal
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field,model_validator
from teachers import require_roles, recheck_teacher_write
router=APIRouter(prefix="/api/teacher/rubrics")
manager=require_roles("manager")
class Level(BaseModel):
    label:str=Field(min_length=1,max_length=100)
    descriptor:str=Field(min_length=1,max_length=1000)
    points:Decimal=Field(ge=0,le=100,decimal_places=2,max_digits=5)
    response_code:str|None=Field(default=None,min_length=1,max_length=32)
class Criterion(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    levels:list[Level]=Field(min_length=2,max_length=10)
    @model_validator(mode="after")
    def check_levels(self):
        codes=[]
        for level in self.levels:
            if level.response_code is not None:
                level.response_code=level.response_code.strip()
                if not level.response_code:raise ValueError("Código de nivel vacío")
                codes.append(level.response_code)
        if codes and (len(codes)!=len(self.levels) or len(set(codes))!=len(codes)):
            raise ValueError("Configure códigos distintos para todos los niveles del criterio o ninguno")
        points=[l.points for l in self.levels]
        if points[0]!=0 or any(a>=b for a,b in zip(points,points[1:])):
            raise ValueError("Los niveles deben comenzar en cero y aumentar estrictamente")
        return self
class Rubric(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    competency:str|None=Field(default=None,min_length=1,max_length=160)
    criteria:list[Criterion]=Field(min_length=1,max_length=20)
    @model_validator(mode="after")
    def check_total(self):
        if self.competency is not None:
            self.competency=self.competency.strip()
            if not self.competency:raise ValueError("Competencia de rúbrica no válida")
        if sum(c.levels[-1].points for c in self.criteria)>100:
            raise ValueError("La puntuación máxima total no puede superar 100")
        return self
class Create(Rubric):
    subject_id:int=Field(gt=0)
class Revise(Rubric):
    expected_version:int=Field(gt=0)
def content(body):
    return body.model_dump(mode="json",include={"title","criteria","competency"},exclude_none=True)
def audit(conn,rid,user):
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"rubric_version_created:{rid}:teacher:{user['id']}",))
@router.get("")
def library(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"rubrics":conn.execute("""SELECT r.id,r.subject_id,r.owner_id,v.id AS version_id,v.version,v.content
          FROM rubrics r JOIN LATERAL (SELECT * FROM rubric_versions WHERE rubric_id=r.id ORDER BY version DESC LIMIT 1) v ON true ORDER BY r.id""").fetchall(),"user_id":user["id"]}
@router.get("/{rid}/versions")
def versions(rid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("SELECT id,version,content FROM rubric_versions WHERE rubric_id=%s ORDER BY version DESC",(rid,)).fetchall()
        if not rows:raise HTTPException(404,"Rúbrica no disponible")
        return {"versions":rows}
@router.post("",status_code=201)
def create(body:Create,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        rid=conn.execute("INSERT INTO rubrics(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(body.subject_id,user["id"])).fetchone()[0]
        vid=conn.execute("INSERT INTO rubric_versions(rubric_id,version,content) VALUES (%s,1,%s) RETURNING id",(rid,Jsonb(content(body)))).fetchone()[0]
        audit(conn,rid,user)
    return {"id":rid,"version":1,"version_id":vid}
@router.post("/{rid}/versions",status_code=201)
def revise(rid:int,body:Revise,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM rubrics WHERE id=%s AND owner_id=%s FOR UPDATE",(rid,user["id"])).fetchone():raise HTTPException(404,"Rúbrica propia no disponible")
        current=conn.execute("SELECT max(version) FROM rubric_versions WHERE rubric_id=%s",(rid,)).fetchone()[0]
        if current!=body.expected_version:raise HTTPException(409,"Existe una versión más reciente")
        data=content(body)
        previous=conn.execute("SELECT id,content FROM rubric_versions WHERE rubric_id=%s AND version=%s",(rid,current)).fetchone()
        if previous[1].get("provenance")=="imported_unverified":
            data.update(provenance="imported_unverified",revision_of=previous[0])
        if previous[1].get("ai_generation"):
            data.update(provenance="ai_assisted_revised",ai_generation=previous[1]["ai_generation"],revision_of=previous[0])
        vid=conn.execute("INSERT INTO rubric_versions(rubric_id,version,content) VALUES (%s,%s,%s) RETURNING id",(rid,current+1,Jsonb(data))).fetchone()[0]
        audit(conn,rid,user)
    return {"id":rid,"version":current+1,"version_id":vid}
