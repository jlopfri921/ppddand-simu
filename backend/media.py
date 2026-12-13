"""Local immutable assets, no arbitrary URLs or executable media."""
import base64
import binascii
import hashlib
import io
import warnings
import wave
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field
from typing import Literal
from PIL import Image,UnidentifiedImageError
from teachers import require_roles, recheck_teacher_write
from audio_codec import normalize_compressed
router=APIRouter(prefix="/api/teacher/bank/media")
manager=require_roles("manager")
MAX_BYTES=10*1024*1024
Image.MAX_IMAGE_PIXELS=16000000
class Upload(BaseModel):
    subject_id:int=Field(gt=0)
    title:str=Field(min_length=1,max_length=160)
    data_base64:str=Field(min_length=4,max_length=13981016)
    description:str=Field(min_length=1,max_length=2000)
    transcript:str=Field(default="",max_length=12000)
    source_note:str=Field(min_length=1,max_length=500)
def normalize(raw):
    if not raw or len(raw)>MAX_BYTES:raise HTTPException(422,"Tamaño de archivo no permitido")
    if raw.startswith(b"RIFF") and raw[8:12]==b"WAVE":
        try:
            with wave.open(io.BytesIO(raw),"rb") as w:
                channels,width,rate,frames=w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes()
                if channels not in (1,2) or width not in (1,2,3,4) or not 8000<=rate<=48000 or not 0<frames<=rate*300 or frames*channels*width>MAX_BYTES:raise ValueError()
                pcm=w.readframes(frames)
                if len(pcm)!=frames*channels*width:raise ValueError()
            out=io.BytesIO()
            with wave.open(out,"wb") as w:
                w.setnchannels(channels);w.setsampwidth(width);w.setframerate(rate);w.writeframes(pcm)
            return "audio/wav",out.getvalue()
        except (wave.Error,EOFError,ValueError,OverflowError):
            raise HTTPException(422,"WAV PCM no válido")
    if raw.startswith((b"OggS",b"ID3")) or (len(raw)>2 and raw[0]==255 and raw[1]&224==224 and not raw.startswith(b"\xff\xd8")):
        return normalize_compressed(raw)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw),formats=["PNG","JPEG"]) as img:
                if img.width*img.height>16000000 or getattr(img,"n_frames",1)!=1:raise ValueError()
                img.load()
                fmt=img.format
                cleaned=img.convert("RGBA" if fmt=="PNG" and ("A" in img.getbands() or "transparency" in img.info) else "RGB")
                cleaned.info.clear()
                out=io.BytesIO()
                cleaned.save(out,format=fmt)
                if out.tell()>MAX_BYTES:raise ValueError()
                return ("image/png" if fmt=="PNG" else "image/jpeg"),out.getvalue()
    except (UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning):
        raise HTTPException(422,"Solo PNG, JPEG, WAV PCM, MP3 y OGG válidos")
@router.post("",status_code=201)
def upload(body:Upload,user=Depends(manager)):
    if not all(s.strip() for s in (body.title,body.description,body.source_note)):raise HTTPException(422,"Complete título, descripción y procedencia")
    try:raw=base64.b64decode(body.data_base64,validate=True)
    except (ValueError,binascii.Error):raise HTTPException(422,"Archivo no válido")
    mime,payload=normalize(raw)
    if len(payload)>MAX_BYTES:raise HTTPException(422,"Recurso normalizado demasiado grande")
    if mime.startswith("audio/") and not body.transcript.strip():raise HTTPException(422,"El audio requiere transcripción")
    digest=hashlib.sha256(payload).hexdigest()
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        mid=conn.execute("INSERT INTO bank_media(subject_id,owner_id,title,mime_type,sha256,payload,description,transcript,source_note) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",(body.subject_id,user["id"],body.title,mime,digest,payload,body.description,body.transcript,body.source_note)).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"media_uploaded:{mid}:teacher:{user['id']}",))
    return {"id":mid,"mime_type":mime,"sha256":digest,"size":len(payload)}
@router.get("")
def library(response:Response,subject_id:int|None=None,limit:int=Query(default=25,ge=1,le=100),offset:int=Query(default=0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"media":conn.execute("SELECT id,subject_id,owner_id,title,mime_type,sha256,octet_length(payload) AS size,description,transcript,source_note FROM bank_media WHERE (%s::integer IS NULL OR subject_id=%s) ORDER BY id DESC LIMIT %s OFFSET %s",(subject_id,subject_id,limit,offset)).fetchall()}
class PortableAudio(BaseModel):
    model_config={"extra":"forbid"}
    title:str=Field(min_length=1,max_length=160)
    description:str=Field(min_length=1,max_length=2000)
    transcript:str=Field(min_length=1,max_length=12000)
    source_note:str=Field(min_length=1,max_length=500)
    mime_type:Literal["audio/wav","audio/mpeg","audio/ogg"]
    sha256:str=Field(pattern=r"^[0-9a-f]{64}$")
    data_base64:str=Field(min_length=4,max_length=13981016)

class AudioPackage(BaseModel):
    model_config={"extra":"forbid"}
    schema_version:Literal[1]
    subject_code:str=Field(min_length=1,max_length=40)
    rights_confirmed:Literal[True]
    audio:list[PortableAudio]=Field(min_length=1,max_length=20)

class AudioExport(BaseModel):
    model_config={"extra":"forbid"}
    media_ids:list[int]=Field(min_length=1,max_length=20)
    rights_confirmed:Literal[True]

@router.post("/packages/export")
def export_audio_package(body:AudioExport,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    if any(i<=0 for i in body.media_ids) or len(set(body.media_ids))!=len(body.media_ids):
        raise HTTPException(422,"Identificadores de audio no válidos")
    with psycopg.connect(row_factory=dict_row) as conn:
        return build_audio_export(conn,body.media_ids).model_dump(mode="json")


def build_audio_export(conn,media_ids):
    if not media_ids or len(media_ids)>20 or any(i<=0 for i in media_ids) or len(set(media_ids))!=len(media_ids):
        raise HTTPException(422,"Identificadores de audio no válidos")
    rows=conn.execute("""SELECT m.id,m.title,m.description,m.transcript,m.source_note,m.mime_type,m.sha256,m.payload,s.code,
        (SELECT decision FROM media_reviews WHERE media_id=m.id ORDER BY id DESC LIMIT 1) AS decision,
        EXISTS(SELECT 1 FROM released_media_transfers WHERE media_id=m.id) AS released
        FROM bank_media m JOIN subjects s ON s.id=m.subject_id WHERE m.id=ANY(%s)""",(media_ids,)).fetchall()
    if len(rows)!=len(media_ids) or len({r["code"] for r in rows})!=1:
        raise HTTPException(422,"Seleccione audios existentes de una materia")
    if sum(len(r["payload"]) for r in rows)>10*1024*1024:
        raise HTTPException(422,"Paquete de audio superior a 10 MiB")
    by_id={r["id"]:r for r in rows}
    audio=[]
    for mid in media_ids:
        r=by_id[mid]
        if r["mime_type"] not in ("audio/wav","audio/mpeg","audio/ogg") or r["decision"]!="validated" or r["released"] or r["source_note"].startswith("Importado sin acreditar:"):
            raise HTTPException(422,"Audio sin revisión favorable o de procedencia incompatible")
        raw=bytes(r["payload"])
        if hashlib.sha256(raw).hexdigest()!=r["sha256"]:
            raise HTTPException(422,"Integridad de audio no válida")
        audio.append(PortableAudio(**{k:r[k] for k in ("title","description","transcript","source_note","mime_type","sha256")},data_base64=base64.b64encode(raw).decode("ascii")))
    return AudioPackage(schema_version=1,subject_code=rows[0]["code"],rights_confirmed=True,audio=audio)


@router.post("/packages/import",status_code=201)
def import_audio_package(body:AudioPackage,user=Depends(manager)):
    prepared=prepare_portable_audio(body.audio)
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        subject=conn.execute("SELECT id FROM subjects WHERE code=%s AND active",(body.subject_code,)).fetchone()
        if not subject:raise HTTPException(422,"Materia del paquete no disponible")
        ids=insert_portable_audio(conn,subject[0],user,prepared)
    return {"imported":len(ids),"media_ids":ids,"review_status":"unreviewed"}

def prepare_portable_audio(audio):
    if sum(len(a.data_base64) for a in audio)>13981016:
        raise HTTPException(422,"Paquete de audio superior al límite")
    prepared=[]
    for a in audio:
        if not all(s.strip() for s in (a.title,a.description,a.transcript,a.source_note)):
            raise HTTPException(422,"Metadatos de audio incompletos")
        try:raw=base64.b64decode(a.data_base64,validate=True)
        except (ValueError,binascii.Error):raise HTTPException(422,"Audio base64 no válido")
        if hashlib.sha256(raw).hexdigest()!=a.sha256:
            raise HTTPException(422,"Hash de audio no coincide")
        mime,payload=normalize(raw)
        if mime!=a.mime_type:raise HTTPException(422,"Formato de audio incompatible")
        prepared.append((a,payload))
    if sum(len(p) for _,p in prepared)>10*1024*1024:
        raise HTTPException(422,"Audio normalizado superior a 10 MiB")
    return prepared

def insert_portable_audio(conn,subject_id,user,prepared):
    ids=[]
    for a,payload in prepared:
        digest=hashlib.sha256(payload).hexdigest()
        mid=conn.execute("""INSERT INTO bank_media(subject_id,owner_id,title,mime_type,sha256,payload,description,transcript,source_note)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(subject_id,user["id"],a.title,a.mime_type,digest,payload,a.description,a.transcript,("Importado sin acreditar: "+a.source_note)[:500])).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"media_package_import:{mid}:teacher:{user['id']}",))
        ids.append(mid)
    return ids

@router.get("/inventory")
def inventory(response:Response,user=Depends(manager)):
    """Count stored media and distinct normalized payload hashes without exposing content."""
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            rows=conn.execute("""SELECT s.id AS subject_id,s.code AS subject_code,s.name AS subject_name,
                m.mime_type,CASE WHEN EXISTS (SELECT 1 FROM released_media_transfers t WHERE t.media_id=m.id)
                    THEN 'released_transfer' ELSE 'unclassified' END AS provenance,
                COALESCE(r.decision,'unreviewed') AS review_status,
                count(*) AS media_count,count(DISTINCT m.sha256) AS unique_hashes
                FROM bank_media m JOIN subjects s ON s.id=m.subject_id
                LEFT JOIN LATERAL (SELECT decision FROM media_reviews WHERE media_id=m.id ORDER BY id DESC LIMIT 1) r ON true
                GROUP BY 1,2,3,4,5,6 ORDER BY 2,4,5,6""").fetchall()
            counts=conn.execute("""SELECT count(*) AS media_count,count(DISTINCT sha256) AS unique_hashes,
                count(*) FILTER (WHERE mime_type LIKE 'audio/%%') AS audio_count,
                count(DISTINCT sha256) FILTER (WHERE mime_type LIKE 'audio/%%') AS unique_audio_hashes,
                count(DISTINCT sha256) FILTER (WHERE mime_type LIKE 'audio/%%' AND r.decision='validated') AS reviewed_audio_hashes
                FROM bank_media m LEFT JOIN LATERAL
                (SELECT decision FROM media_reviews WHERE media_id=m.id ORDER BY id DESC LIMIT 1) r ON true""").fetchone()
            duplicates=conn.execute("""SELECT count(*) AS duplicate_hash_groups,COALESCE(sum(n-1),0)::bigint AS duplicate_records
                FROM (SELECT count(*) AS n FROM bank_media GROUP BY sha256 HAVING count(*)>1) d""").fetchone()
    return {"counts":counts,"groups":rows,"duplicates":duplicates,"basis":"normalized_payload_sha256","provenance_note":"Unclassified media are not certified original; grouped unique hashes are not additive."}

@router.get("/{mid}/content")
def download(mid:int,user=Depends(manager)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT mime_type,payload FROM bank_media WHERE id=%s",(mid,)).fetchone()
    if not row:raise HTTPException(404,"Recurso no disponible")
    return Response(content=bytes(row[1]),media_type=row[0],headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":"inline"})

@router.get("/{mid}/mp3")
def download_mp3(mid:int,user=Depends(manager)):
    from audio_codec import mp3_attachment
    with psycopg.connect() as conn:
        row=conn.execute("SELECT mime_type,payload FROM bank_media WHERE id=%s AND mime_type IN ('audio/wav','audio/mpeg','audio/ogg')",(mid,)).fetchone()
        if not row:raise HTTPException(404,"Audio no disponible")
        response=mp3_attachment(mid,row[0],bytes(row[1]))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"media_mp3_export:{mid}:teacher:{user['id']}",))
    return response

from typing import Literal
from psycopg.types.json import Jsonb
MEDIA_COMMON={"rights":"Procedencia y autorización","level":"Adecuación educativa","accessibility":"Descripción y accesibilidad","accuracy":"Exactitud del contenido"}
AUDIO_CHECKS={"naturalness":"Naturalidad de las voces","pronunciation":"Pronunciación y entonación","pace":"Velocidad y pausas","transcript":"Fidelidad de la transcripción","sound":"Inteligibilidad y calidad sonora","language":"Corrección lingüística","effects":"Efectos y música no dificultan la escucha"}
IMAGE_CHECKS={"legibility":"Legibilidad y contraste","composition":"Composición sin elementos distractores"}
def media_criteria(mime):
    return {**MEDIA_COMMON,**(AUDIO_CHECKS if mime.startswith("audio/") else IMAGE_CHECKS)}
class MediaReview(BaseModel):
    decision:Literal["validated","needs_changes"]
    checklist:dict[str,Literal["pass","fail"]]=Field(max_length=11)
    note:str=Field(min_length=1,max_length=4000)
    expected_review_id:int|None=Field(default=None,gt=0)
@router.get("/{mid}/review")
def media_review_history(mid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT id,owner_id,mime_type FROM bank_media WHERE id=%s",(mid,)).fetchone()
        if not row:raise HTTPException(404,"Recurso no disponible")
        events=conn.execute("SELECT id,reviewer_id,decision,checklist,note,created_at FROM media_reviews WHERE media_id=%s ORDER BY id DESC LIMIT 100",(mid,)).fetchall()
    return {"criteria":media_criteria(row["mime_type"]),"events":events,"can_review":row["owner_id"]!=user["id"]}
@router.post("/{mid}/review",status_code=201)
def review_media(mid:int,body:MediaReview,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT owner_id,mime_type FROM bank_media WHERE id=%s FOR UPDATE",(mid,)).fetchone()
        if not row:raise HTTPException(404,"Recurso no disponible")
        if row[0]==user["id"]:raise HTTPException(403,"La revisión requiere otro gestor")
        latest=conn.execute("SELECT id FROM media_reviews WHERE media_id=%s ORDER BY id DESC LIMIT 1",(mid,)).fetchone()
        if (latest[0] if latest else None)!=body.expected_review_id:raise HTTPException(409,"La revisión ha cambiado")
        keys=set(media_criteria(row[1]))
        if set(body.checklist)-keys or not body.note.strip():raise HTTPException(422,"Comprobaciones o justificación no válidas")
        if body.decision=="validated" and (set(body.checklist)!=keys or "fail" in body.checklist.values()):raise HTTPException(422,"Complete favorablemente todas las comprobaciones")
        rid=conn.execute("INSERT INTO media_reviews(media_id,reviewer_id,decision,checklist,note) VALUES (%s,%s,%s,%s,%s) RETURNING id",(mid,user["id"],body.decision,Jsonb(body.checklist),body.note.strip())).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"media_review:{mid}:{rid}:{body.decision}:teacher:{user['id']}",))
    return {"id":rid,"decision":body.decision}
