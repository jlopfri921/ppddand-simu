import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field
from teachers import require_roles, recheck_teacher_write
router=APIRouter(prefix="/api/teacher/bank/stimuli")
manager=require_roles("manager")
class Stimulus(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    text:str=Field(min_length=1,max_length=12000)
    language:str=Field(default="",max_length=16)
    source_note:str=Field(default="Original docente",max_length=500)
class Create(Stimulus):
    subject_id:int=Field(gt=0)
class Revise(Stimulus):
    expected_version:int=Field(gt=0)
def content(body):
    if not body.title.strip() or not body.text.strip():raise HTTPException(422,"Título y texto obligatorios")
    return Jsonb({"type":"text","provenance":"teacher_original",**body.model_dump(exclude={"subject_id","expected_version"})})
@router.get("")
def library(response:Response,subject_id:int|None=None,limit:int=Query(default=50,ge=1,le=100),offset:int=Query(default=0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"stimuli":conn.execute("""SELECT s.id,s.subject_id,s.owner_id,v.id AS version_id,v.version,v.content FROM bank_stimuli s JOIN LATERAL (SELECT * FROM bank_stimulus_versions WHERE stimulus_id=s.id ORDER BY version DESC LIMIT 1) v ON true WHERE (%s::integer IS NULL OR s.subject_id=%s) ORDER BY s.id DESC LIMIT %s OFFSET %s""",(subject_id,subject_id,limit,offset)).fetchall(),"user_id":user["id"]}
@router.get("/{sid}/versions")
def history(sid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("SELECT id,version,content FROM bank_stimulus_versions WHERE stimulus_id=%s ORDER BY version DESC",(sid,)).fetchall()
        if not rows:raise HTTPException(404,"Estímulo no disponible")
        return {"versions":rows}
@router.post("",status_code=201)
def create(body:Create,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        sid=conn.execute("INSERT INTO bank_stimuli(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(body.subject_id,user["id"])).fetchone()[0]
        vid=conn.execute("INSERT INTO bank_stimulus_versions(stimulus_id,version,content) VALUES (%s,1,%s) RETURNING id",(sid,content(body))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"stimulus_created:{sid}:teacher:{user['id']}",))
    return {"id":sid,"version":1,"version_id":vid}
@router.post("/{sid}/versions",status_code=201)
def revise(sid:int,body:Revise,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM bank_stimuli WHERE id=%s AND owner_id=%s FOR UPDATE",(sid,user["id"])).fetchone():raise HTTPException(404,"Estímulo propio no disponible")
        current=conn.execute("SELECT max(version) FROM bank_stimulus_versions WHERE stimulus_id=%s",(sid,)).fetchone()[0]
        if current!=body.expected_version:raise HTTPException(409,"Existe una versión más reciente")
        data=content(body).obj
        previous=conn.execute("SELECT id,content FROM bank_stimulus_versions WHERE stimulus_id=%s AND version=%s",(sid,current)).fetchone()
        if previous[1].get("provenance")=="imported_unverified":
            data.update(provenance="imported_unverified",revision_of=previous[0])
        if previous[1].get("ai_generation"):
            data.update(provenance="ai_assisted_revised",ai_generation=previous[1]["ai_generation"],revision_of=previous[0])
        vid=conn.execute("INSERT INTO bank_stimulus_versions(stimulus_id,version,content) VALUES (%s,%s,%s) RETURNING id",(sid,current+1,Jsonb(data))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"stimulus_revised:{sid}:teacher:{user['id']}",))
    return {"id":sid,"version":current+1,"version_id":vid}
