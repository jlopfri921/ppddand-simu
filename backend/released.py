from typing import Literal
import json
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field,ConfigDict
from teachers import require_roles, recheck_teacher_write
from bank import Create as BankQuestion, snapshot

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
        recheck_teacher_write(conn,user)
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
        recheck_teacher_write(conn,user)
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

@router.get("/{iid}/candidates/{cid}/preview/{reference_index}")
def preview(iid:int,cid:int,reference_index:int,user=Depends(manager)):
    """Render a single referenced page from a provisioned, owner-isolated private store."""
    import os
    import hashlib
    import re
    import subprocess
    from pathlib import Path
    from tempfile import TemporaryDirectory
    with psycopg.connect(row_factory=dict_row) as conn:
        owned(conn,iid,user)
        row=conn.execute("""SELECT c.evidence,i.source_sha256 FROM released_candidates c
            JOIN released_imports i ON i.id=c.import_id WHERE c.id=%s AND i.id=%s""",(cid,iid)).fetchone()
    if not row:raise HTTPException(404,"Candidato no disponible")
    refs=row["evidence"]["references"]
    if not 0<=reference_index<len(refs):raise HTTPException(404,"Referencia no disponible")
    ref=refs[reference_index]
    configured=os.environ.get("RELEASED_PRIVATE_ROOT")
    if not configured:raise HTTPException(503,"Almacén privado no configurado")
    root=Path(configured)/str(user["id"])
    digest=ref["sha256"]
    source=row["source_sha256"]
    if not re.fullmatch(HASH,digest) or not re.fullmatch(HASH,source):raise HTTPException(404,"Referencia no disponible")
    manifest=root/("manifest-"+source+".json")
    objects=root/"objects"
    obj=objects/digest
    try:
        if any(p.is_symlink() for p in (root,manifest,objects,obj)):raise ValueError()
        if manifest.stat().st_size>16*1024*1024:raise ValueError()
        data=json.loads(manifest.read_text(encoding="utf-8"))
        if data.get("source_sha256")!=source or data.get("storage")!="private_local" or data.get("publication_allowed") is not False:raise ValueError()
        if not any(e.get("archive")==ref["archive"] and e.get("path")==ref["path"] and e.get("object_id")==digest and e.get("status")=="inventoried" for e in data["entries"]):raise ValueError()
        if not obj.is_file() or obj.stat().st_size>128*1024*1024:raise ValueError()
        with obj.open("rb") as stream:
            raw=stream.read(128*1024*1024+1)
        if len(raw)>128*1024*1024 or not raw.startswith(b"%PDF-") or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError()
    except (OSError,ValueError,KeyError,TypeError):
        raise HTTPException(404,"Original privado no disponible o no verificado")
    page=str(ref["page"])
    try:
        with TemporaryDirectory() as tmp:
            pdf=Path(tmp)/"source.pdf"
            pdf.write_bytes(raw)
            output=Path(tmp)/"page"
            subprocess.run(["pdftoppm","-f",page,"-l",page,"-singlefile","-scale-to","1600","-png",str(pdf),str(output)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20,check=True)
            png=output.with_suffix(".png")
            if png.stat().st_size>16*1024*1024:raise ValueError()
            payload=png.read_bytes()
    except (OSError,ValueError,subprocess.SubprocessError):
        raise HTTPException(422,"No se ha podido renderizar la página")
    return Response(content=payload,media_type="image/png",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'none'; sandbox"})

def private_media_index(iid,cid,user):
    import os
    import re
    from pathlib import Path
    with psycopg.connect(row_factory=dict_row) as conn:
        owned(conn,iid,user)
        row=conn.execute("""SELECT c.evidence,i.source_sha256 FROM released_candidates c
            JOIN released_imports i ON i.id=c.import_id WHERE c.id=%s AND i.id=%s""",(cid,iid)).fetchone()
    if not row:raise HTTPException(404,"Candidato no disponible")
    configured=os.environ.get("RELEASED_PRIVATE_ROOT")
    if not configured:raise HTTPException(503,"Almacén privado no configurado")
    root=Path(configured)/str(user["id"])
    source=row["source_sha256"]
    if root.is_symlink() or not re.fullmatch(HASH,source):raise HTTPException(404,"Almacén no disponible")
    def load(prefix):
        p=root/(prefix+"-"+source+".json")
        if not p.exists():return {}
        if p.is_symlink() or not p.is_file() or p.stat().st_size>16*1024*1024:raise ValueError()
        data=json.loads(p.read_text(encoding="utf-8"))
        if data.get("schema_version")!=1 or data.get("source_sha256")!=source or data.get("publication_allowed") is not False:raise ValueError()
        return data
    try:
        refs=row["evidence"]["references"]
        pages={(r["archive"],r["path"],r["sha256"],r["page"]) for r in refs}
        archives={r["archive"] for r in refs}
        images=[]
        for doc in load("images").get("documents",[]):
            if doc.get("status")!="needs_review":continue
            for page in doc["pages"]:
                if (doc["archive"],doc["path"],doc["document_sha256"],page["page"]) not in pages:continue
                for item in page["images"]:
                    images.append({"object_id":item["object_id"],"path":doc["path"],"page":page["page"],"width":item["width"],"height":item["height"],"association":"page_candidate"})
        audio=[]
        for item in load("audio").get("audio",[]):
            if item.get("archive") in archives and item.get("status")=="needs_review":
                audio.append({"object_id":item["object_id"],"path":item["path"],"duration_seconds":item["duration_seconds"],"detected_format":item["detected_format"],"association":"archive_candidate"})
        return root,{"images":images,"audio":audio,"publication_allowed":False}
    except (OSError,ValueError,TypeError,KeyError):
        raise HTTPException(422,"Índice multimedia privado no válido")

@router.get("/{iid}/candidates/{cid}/media")
def private_media(iid:int,cid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    return private_media_index(iid,cid,user)[1]

@router.get("/{iid}/candidates/{cid}/media/{kind}/{digest}")
def private_media_preview(iid:int,cid:int,kind:Literal["images","audio"],digest:str,user=Depends(manager)):
    import re
    import hashlib
    import subprocess
    from io import BytesIO
    root,index=private_media_index(iid,cid,user)
    if not re.fullmatch(HASH,digest):raise HTTPException(404,"Recurso no disponible")
    item=next((x for x in index[kind] if x["object_id"]==digest),None)
    if not item:raise HTTPException(404,"Recurso no disponible")
    folder=root/("derived_images" if kind=="images" else "objects")
    path=folder/digest
    try:
        limit=32*1024**2 if kind=="images" else 128*1024**2
        if folder.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size>limit:raise ValueError()
        with path.open("rb") as stream:raw=stream.read(limit+1)
        if len(raw)>limit or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError()
        if kind=="images":
            from PIL import Image
            with Image.open(BytesIO(raw)) as im:
                if im.width*im.height>20000000:raise ValueError()
                im.thumbnail((1600,1600))
                buf=BytesIO()
                im.convert("RGB").save(buf,format="PNG")
                payload=buf.getvalue()
            mime="image/png"
        else:
            fmt=item["detected_format"]
            if fmt not in {"wav","ogg","mp3"}:raise ValueError()
            payload=subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","pipe","-f",fmt,"-i","pipe:0","-map","0:a:0","-vn","-sn","-dn","-t","300","-ac","1","-ar","24000","-map_metadata","-1","-c:a","libmp3lame","-b:a","96k","-f","mp3","pipe:1"],input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=25,check=True).stdout
            if not payload:raise ValueError()
            mime="audio/mpeg"
    except (OSError,ValueError,subprocess.SubprocessError):
        raise HTTPException(422,"Recurso multimedia no disponible o no verificado")
    return Response(content=payload,media_type=mime,headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Security-Policy":"default-src 'none'; sandbox"})

class Transfer(BaseModel):
    model_config=ConfigDict(extra="forbid")
    expected_revision:int=Field(ge=2)
    justification:str=Field(min_length=12,max_length=2000)
    question:BankQuestion

@router.post("/{iid}/candidates/{cid}/transfer",status_code=201)
def transfer(iid:int,cid:int,body:Transfer,response:Response,user=Depends(manager)):
    """Create a bank draft, never a published question, from an explicitly reviewed candidate."""
    response.headers["Cache-Control"]="no-store"
    justification=body.justification.strip()
    if len(justification)<12:raise HTTPException(422,"Justificación obligatoria")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        owned(conn,iid,user)
        row=conn.execute("""SELECT c.revision,c.review_status,c.rights_status,c.variant,c.source_item_id,c.evidence,i.source_sha256
            FROM released_candidates c JOIN released_imports i ON i.id=c.import_id
            WHERE c.id=%s AND i.id=%s FOR UPDATE OF c""",(cid,iid)).fetchone()
        if not row:raise HTTPException(404,"Candidato no disponible")
        revision,review_status,rights_status,variant,source_item,evidence,source=row
        if revision!=body.expected_revision:raise HTTPException(409,"Existe una revisión posterior")
        if review_status!="reviewed" or rights_status!="permitted" or variant=="unknown":
            raise HTTPException(409,"Revisión pedagógica, derechos y variante deben estar confirmados")
        if conn.execute("SELECT 1 FROM released_bank_transfers WHERE candidate_id=%s",(cid,)).fetchone():
            raise HTTPException(409,"Candidato ya incorporado")
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.question.subject_id,)).fetchone():
            raise HTTPException(422,"Materia no disponible")
        data=snapshot(conn,body.question,body.question.subject_id)
        data["provenance"]="released_resource_digitized"
        data["official_assessment"]=False
        data["released_source"]={"candidate_id":cid,"import_id":iid,"candidate_revision":revision,"source_item_id":source_item,"variant":variant,"source_sha256":source,"references":evidence["references"]}
        qid=conn.execute("INSERT INTO bank_questions(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(body.question.subject_id,user["id"])).fetchone()[0]
        vid=conn.execute("""INSERT INTO bank_question_versions(question_id,version,content,stimulus_version_id,review_status)
            VALUES (%s,1,%s,%s,'draft') RETURNING id""",(qid,Jsonb(data),body.question.stimulus_version_id)).fetchone()[0]
        conn.execute("""INSERT INTO released_bank_transfers(candidate_id,candidate_revision,question_id,version_id,teacher_id,justification)
            VALUES (%s,%s,%s,%s,%s,%s)""",(cid,revision,qid,vid,user["id"],justification))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"released_transfer:{cid}:question:{qid}:teacher:{user['id']}",))
    return {"question_id":qid,"version_id":vid,"review_status":"draft","publication_allowed":False}


class MediaTransfer(BaseModel):
    model_config=ConfigDict(extra="forbid")
    expected_revision:int=Field(ge=2)
    subject_id:int=Field(gt=0)
    title:str=Field(min_length=1,max_length=160)
    description:str=Field(min_length=1,max_length=2000)
    transcript:str=Field(default="",max_length=12000)
    justification:str=Field(min_length=12,max_length=2000)
    association_confirmed:Literal[True]
    rights_confirmed:Literal[True]

@router.post("/{iid}/candidates/{cid}/media/{kind}/{digest}/transfer",status_code=201)
def transfer_media(iid:int,cid:int,kind:Literal["images","audio"],digest:str,body:MediaTransfer,response:Response,user=Depends(manager)):
    import hashlib
    import re
    from media import normalize,MAX_BYTES
    response.headers["Cache-Control"]="no-store"
    if not re.fullmatch(HASH,digest):raise HTTPException(404,"Recurso no disponible")
    if not body.title.strip() or not body.description.strip() or len(body.justification.strip())<12:
        raise HTTPException(422,"Complete título, descripción y justificación")
    if kind=="audio" and not body.transcript.strip():
        raise HTTPException(422,"El audio requiere transcripción")
    def check(conn,lock=False):
        owned(conn,iid,user)
        row=conn.execute("""SELECT revision,review_status,rights_status,variant FROM released_candidates
            WHERE id=%s AND import_id=%s"""+(" FOR UPDATE" if lock else ""),(cid,iid)).fetchone()
        if not row:raise HTTPException(404,"Candidato no disponible")
        if row[0]!=body.expected_revision:raise HTTPException(409,"Existe una revisión posterior")
        if row[1]!="reviewed" or row[2]!="permitted" or row[3]=="unknown":
            raise HTTPException(409,"Revisión, derechos y variante deben estar confirmados")
        if conn.execute("SELECT 1 FROM released_media_transfers WHERE candidate_id=%s AND source_sha256=%s AND kind=%s",(cid,digest,kind)).fetchone():
            raise HTTPException(409,"Recurso ya incorporado para este candidato")
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():
            raise HTTPException(422,"Materia no disponible")
    with psycopg.connect() as conn:check(conn)
    root,index=private_media_index(iid,cid,user)
    item=next((x for x in index[kind] if x["object_id"]==digest),None)
    if not item:raise HTTPException(404,"Recurso no disponible")
    folder=root/("derived_images" if kind=="images" else "objects")
    path=folder/digest
    try:
        if folder.is_symlink() or path.is_symlink() or not path.is_file() or path.stat().st_size>MAX_BYTES:raise ValueError()
        with path.open("rb") as stream:raw=stream.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError()
    except (OSError,ValueError):
        raise HTTPException(422,"Original no verificado o superior al límite de la biblioteca")
    mime,payload=normalize(raw)
    if len(payload)>MAX_BYTES or not mime.startswith("image/" if kind=="images" else "audio/"):
        raise HTTPException(422,"Tipo o tamaño normalizado incompatible")
    normalized_sha=hashlib.sha256(payload).hexdigest()
    note=("Recurso liberado; candidato "+str(cid)+"; SHA256 "+digest+"; "+item["path"])[:500]
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        check(conn,True)
        mid=conn.execute("""INSERT INTO bank_media(subject_id,owner_id,title,mime_type,sha256,payload,description,transcript,source_note)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(body.subject_id,user["id"],body.title.strip(),mime,normalized_sha,payload,body.description.strip(),body.transcript.strip(),note)).fetchone()[0]
        conn.execute("""INSERT INTO released_media_transfers(candidate_id,candidate_revision,media_id,source_sha256,kind,teacher_id,justification)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""",(cid,body.expected_revision,mid,digest,kind,user["id"],body.justification.strip()))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"released_media_transfer:{cid}:media:{mid}:teacher:{user['id']}",))
    return {"id":mid,"mime_type":mime,"sha256":normalized_sha,"source_sha256":digest,"size":len(payload),"review_required":True,"publication_allowed":False}
