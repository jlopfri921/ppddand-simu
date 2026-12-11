import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field
from teachers import require_roles
from convocations import owned_draft

router=APIRouter(prefix="/api/teacher")
manager=require_roles("manager")
class SelectVersion(BaseModel):
    exam_version_id:int=Field(gt=0)

@router.get("/exam-models")
def models(response:Response,subject_id:int|None=None,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"models":conn.execute("SELECT m.id,m.subject_id,m.code,m.title,v.id AS version_id,v.version,v.content->>'review_status' AS review_status,jsonb_array_length(v.content->'questions') AS question_count FROM exam_models m JOIN exam_versions v ON v.model_id=m.id WHERE (%s::integer IS NULL OR m.subject_id=%s::integer) ORDER BY m.code,v.version DESC",(subject_id,subject_id)).fetchall()}

@router.get("/exam-models/versions/{version_id}")
def preview(version_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT m.title,m.code,v.version,v.content FROM exam_versions v JOIN exam_models m ON m.id=v.model_id WHERE v.id=%s",(version_id,)).fetchone()
        if not row: raise HTTPException(404,"Versión inexistente")
    return row

@router.put("/convocations/{cid}/exam-version")
def bind(cid:int,body:SelectVersion,user=Depends(manager)):
    with psycopg.connect() as conn:
        owned_draft(conn,cid,user)
        if not conn.execute("SELECT 1 FROM convocations c JOIN exam_models m ON m.subject_id=c.subject_id JOIN exam_versions v ON v.model_id=m.id WHERE c.id=%s AND v.id=%s",(cid,body.exam_version_id)).fetchone():
            raise HTTPException(422,"Modelo incompatible con la materia")
        conn.execute("UPDATE convocations SET exam_version_id=%s WHERE id=%s",(body.exam_version_id,cid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"exam_version_selected:{cid}:teacher:{user['id']}",))
    return {"ok":True}
