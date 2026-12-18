from typing import Literal
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import Field
from evaluation_profiles import EvaluationProfile, StrictProfileModel
from teachers import require_roles, recheck_teacher_write

router = APIRouter(prefix="/api/teacher/profile-management")
manager = require_roles("manager")

class RevisionInput(StrictProfileModel):
    expected_revision: int = Field(gt=0)
    profile: EvaluationProfile

def add_version(conn, pid, revision, profile, actor):
    vid = conn.execute("""INSERT INTO evaluation_profile_versions
        (profile_id,revision,schema_version,content,created_by)
        VALUES (%s,%s,%s,%s,%s) RETURNING id""",
        (pid,revision,profile.schema_version,Jsonb(profile.model_dump(mode="json")),actor)).fetchone()[0]
    conn.execute("INSERT INTO evaluation_profile_events(version_id,status,actor_id,note) VALUES (%s,'draft',%s,%s)",(vid,actor,"Nueva revisión"))
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"evaluation_profile_version:{pid}:{revision}:teacher:{actor}",))
    return {"id":pid,"version_id":vid,"revision":revision,"status":"draft"}

@router.get("")
def library(response: Response, user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"profiles":conn.execute("""SELECT p.id,p.key,p.owner_id,v.id AS version_id,v.revision,v.content,e.status
          FROM evaluation_profiles p
          JOIN LATERAL (SELECT * FROM evaluation_profile_versions WHERE profile_id=p.id ORDER BY revision DESC LIMIT 1) v ON true
          JOIN LATERAL (SELECT status FROM evaluation_profile_events WHERE version_id=v.id ORDER BY id DESC LIMIT 1) e ON true
          ORDER BY p.key""").fetchall(),"user_id":user["id"]}

@router.get("/{pid}/versions")
def versions(pid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT v.id AS version_id,v.revision,v.content,v.created_by,v.created_at,e.status
          FROM evaluation_profile_versions v
          JOIN LATERAL (SELECT status FROM evaluation_profile_events WHERE version_id=v.id ORDER BY id DESC LIMIT 1) e ON true
          WHERE v.profile_id=%s ORDER BY v.revision DESC""",(pid,)).fetchall()
        if not rows: raise HTTPException(404,"Perfil no disponible")
        return {"versions":rows}

@router.post("",status_code=201)
def create(body:EvaluationProfile,user=Depends(manager)):
    if body.key=="and-eso-2025-2026":
        raise HTTPException(409,"Identificador reservado para la referencia histórica integrada")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("INSERT INTO evaluation_profiles(key,owner_id) VALUES (%s,%s) ON CONFLICT (key) DO NOTHING RETURNING id",(body.key,user["id"])).fetchone()
        if not row: raise HTTPException(409,"Identificador de perfil existente")
        return add_version(conn,row[0],1,body,user["id"])

@router.post("/{pid}/versions",status_code=201)
def revise(pid:int,body:RevisionInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT key FROM evaluation_profiles WHERE id=%s AND owner_id=%s FOR UPDATE",(pid,user["id"])).fetchone()
        if not row: raise HTTPException(404,"Perfil propio no disponible")
        if row[0]!=body.profile.key: raise HTTPException(422,"El identificador del perfil no puede cambiar")
        current=conn.execute("SELECT max(revision) FROM evaluation_profile_versions WHERE profile_id=%s",(pid,)).fetchone()[0]
        if current!=body.expected_revision: raise HTTPException(409,"Existe una revisión más reciente")
        return add_version(conn,pid,current+1,body.profile,user["id"])

class StatusInput(StrictProfileModel):
    expected_status: Literal["draft","in_review","approved","archived"]
    status: Literal["in_review","approved","archived","draft"]
    note: str = Field(min_length=1,max_length=2000)

@router.get("/versions/{vid}/events")
def events(vid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("SELECT id,status,actor_id,note,created_at FROM evaluation_profile_events WHERE version_id=%s ORDER BY id",(vid,)).fetchall()
        if not rows: raise HTTPException(404,"Versión no disponible")
        return {"events":rows}

@router.post("/versions/{vid}/status")
def transition(vid:int,body:StatusInput,user=Depends(manager)):
    actor=user["id"]
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("""SELECT p.owner_id,v.created_by FROM evaluation_profile_versions v
            JOIN evaluation_profiles p ON p.id=v.profile_id WHERE v.id=%s FOR UPDATE OF p,v""",(vid,)).fetchone()
        if not row: raise HTTPException(404,"Versión no disponible")
        owner,author=row
        current=conn.execute("SELECT status FROM evaluation_profile_events WHERE version_id=%s ORDER BY id DESC LIMIT 1",(vid,)).fetchone()[0]
        if current!=body.expected_status: raise HTTPException(409,"El estado ha cambiado")
        allowed={("draft","in_review"),("in_review","approved"),("in_review","draft"),("draft","archived"),("approved","archived")}
        if (current,body.status) not in allowed: raise HTTPException(409,"Transición no permitida")
        if body.status=="approved":
            if actor in (owner,author): raise HTTPException(403,"La aprobación requiere otro gestor")
        elif current=="in_review" and body.status=="draft":
            if actor in (owner,author): raise HTTPException(403,"La devolución requiere otro gestor")
        elif actor!=owner:
            raise HTTPException(403,"Operación reservada al propietario")
        conn.execute("INSERT INTO evaluation_profile_events(version_id,status,actor_id,note) VALUES (%s,%s,%s,%s)",(vid,body.status,actor,body.note))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"evaluation_profile_status:{vid}:{body.status}:teacher:{actor}",))
    return {"version_id":vid,"status":body.status}

@router.get("/approved")
def approved_profiles(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"profiles":conn.execute("""SELECT p.key,v.id AS version_id,v.revision,v.content
          FROM evaluation_profile_versions v JOIN evaluation_profiles p ON p.id=v.profile_id
          JOIN LATERAL (SELECT status FROM evaluation_profile_events WHERE version_id=v.id ORDER BY id DESC LIMIT 1) e ON true
          WHERE e.status='approved' ORDER BY p.key,v.revision DESC""").fetchall()}
