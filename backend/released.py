from typing import Literal
import json
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field,ConfigDict
from teachers import require_roles

router=APIRouter(prefix="/api/teacher/released-imports")
manager=require_roles("manager")
HASH=r"^[0-9a-f]{64}$"

class Reference(BaseModel):
    model_config=ConfigDict(extra="forbid")
    archive:str=Field(min_length=1,max_length=2000)
    path:str=Field(min_length=1,max_length=2000)
    sha256:str=Field(pattern=HASH)
    page:int=Field(ge=1,le=500)
    kind:Literal["guide","booklet","unknown"]
    variant:Literal["ordinary","adapted","unknown"]

class Candidate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:str=Field(pattern=HASH)
    source_item_id:str=Field(min_length=1,max_length=160)
    archive:str=Field(min_length=1,max_length=2000)
    variant:Literal["ordinary","adapted","unknown"]
    status:Literal["candidate_pair","ambiguous","missing_counterpart"]
    references:list[Reference]=Field(min_length=1,max_length=100)
    review_required:Literal[True]=True
    publishable:Literal[False]=False
    rights:Literal["unverified"]="unverified"

class Import(BaseModel):
    model_config=ConfigDict(extra="forbid")
    title:str=Field(min_length=1,max_length=160)
    source_sha256:str=Field(pattern=HASH)
    schema_version:Literal[1]=1
    official_assessment:Literal[False]=False
    publication_allowed:Literal[False]=False
    records:list[Candidate]=Field(min_length=1,max_length=2000)

class Review(BaseModel):
    model_config=ConfigDict(extra="forbid")
    expected_revision:int=Field(ge=1)
    review_status:Literal["pending","reviewed","rejected"]
    rights_status:Literal["unverified","permitted","restricted"]
    note:str=Field(min_length=12,max_length=2000)

@router.post("",status_code=201)
def create(body:Import,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    if not body.title.strip() or len({r.id for r in body.records})!=len(body.records):
        raise HTTPException(422,"Título o identificadores duplicados no válidos")
    if len(body.model_dump_json().encode())>8*1024*1024:
        raise HTTPException(413,"Lote demasiado grande")
    with psycopg.connect() as conn:
        row=conn.execute("""INSERT INTO released_imports(owner_id,source_sha256,title)
            VALUES (%s,%s,%s) ON CONFLICT(owner_id,source_sha256) DO NOTHING RETURNING id""",
            (user["id"],body.source_sha256,body.title.strip())).fetchone()
        if not row:raise HTTPException(409,"Este origen ya está registrado")
        iid=row[0]
        with conn.cursor() as cur:
            cur.executemany("""INSERT INTO released_candidates(import_id,candidate_key,source_item_id,variant,link_status,evidence)
                VALUES (%s,%s,%s,%s,%s,%s)""",[(iid,r.id,r.source_item_id,r.variant,r.status,Jsonb(r.model_dump(mode="json"))) for r in body.records])
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"released_import:{iid}:teacher:{user['id']}",))
    return {"id":iid,"candidate_count":len(body.records),"publication_allowed":False}

@router.get("")
def imports(response:Response,limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT i.id,i.title,i.source_sha256,i.created_at,
            count(c.id) AS candidate_count,count(c.id) FILTER(WHERE c.review_status='reviewed') AS reviewed_count
            FROM released_imports i LEFT JOIN released_candidates c ON c.import_id=i.id
            WHERE i.owner_id=%s GROUP BY i.id ORDER BY i.id DESC LIMIT %s OFFSET %s""",(user["id"],limit,offset)).fetchall()
    return {"imports":rows,"publication_allowed":False}

def owned(conn,iid,user):
    if not conn.execute("SELECT id FROM released_imports WHERE id=%s AND owner_id=%s",(iid,user["id"])).fetchone():
        raise HTTPException(404,"Lote no disponible")

@router.get("/{iid}/candidates")
def candidates(iid:int,response:Response,status:Literal["pending","reviewed","rejected"]|None=None,limit:int=Query(50,ge=1,le=100),offset:int=Query(0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        owned(conn,iid,user)
        rows=conn.execute("""SELECT id,source_item_id,variant,link_status,review_status,rights_status,revision
            FROM released_candidates WHERE import_id=%s AND (%s::text IS NULL OR review_status=%s)
            ORDER BY id LIMIT %s OFFSET %s""",(iid,status,status,limit,offset)).fetchall()
    return {"candidates":rows,"publication_allowed":False}

@router.get("/{iid}/candidates/{cid}")
def detail(iid:int,cid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        owned(conn,iid,user)
        row=conn.execute("SELECT * FROM released_candidates WHERE id=%s AND import_id=%s",(cid,iid)).fetchone()
        if not row:raise HTTPException(404,"Candidato no disponible")
        history=conn.execute("SELECT revision,teacher_id,review_status,rights_status,note,created_at FROM released_review_events WHERE candidate_id=%s ORDER BY revision DESC",(cid,)).fetchall()
    return {"candidate":row,"history":history,"publication_allowed":False}

@router.put("/{iid}/candidates/{cid}/review")
def save_review(iid:int,cid:int,body:Review,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    note=body.note.strip()
    if len(note)<12:raise HTTPException(422,"Justificación obligatoria")
    with psycopg.connect() as conn:
        owned(conn,iid,user)
        row=conn.execute("SELECT revision FROM released_candidates WHERE id=%s AND import_id=%s FOR UPDATE",(cid,iid)).fetchone()
        if not row:raise HTTPException(404,"Candidato no disponible")
        if row[0]!=body.expected_revision:raise HTTPException(409,"Existe una revisión posterior")
        revision=row[0]+1
        conn.execute("UPDATE released_candidates SET review_status=%s,rights_status=%s,revision=%s WHERE id=%s",(body.review_status,body.rights_status,revision,cid))
        conn.execute("""INSERT INTO released_review_events(candidate_id,teacher_id,revision,review_status,rights_status,note)
            VALUES (%s,%s,%s,%s,%s,%s)""",(cid,user["id"],revision,body.review_status,body.rights_status,note))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"released_review:{cid}:{revision}:teacher:{user['id']}",))
    return {"revision":revision,"publication_allowed":False}
