"""Run inside disposable backend container; synthetic materials only."""
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import wave
from unittest.mock import patch
from PIL import Image
from fastapi import HTTPException
import released

class FakeConnection:
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def execute(self,query,args):
        self.row={"id":1} if "SELECT id FROM released_imports" in query else {"evidence":{"references":[reference]},"source_sha256":source}
        return self
    def fetchone(self):return self.row

def sha(raw):return hashlib.sha256(raw).hexdigest()

def reject(fn,status):
    try:fn()
    except HTTPException as exc:assert exc.status_code==status,exc.status_code
    else:raise AssertionError("Unexpected successful preview")

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/"1"
    objects=root/"objects"
    derived=root/"derived_images"
    objects.mkdir(parents=True)
    derived.mkdir()
    source=sha(b"synthetic archive")
    image=Image.new("RGB",(32,24),"blue")
    buf=io.BytesIO();image.save(buf,format="PDF");pdf=buf.getvalue()
    buf=io.BytesIO();image.save(buf,format="PNG");png=buf.getvalue()
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(b"\0\0"*24000)
    audio=buf.getvalue()
    pd,im,au=map(sha,(pdf,png,audio))
    (objects/pd).write_bytes(pdf)
    (derived/im).write_bytes(png)
    (objects/au).write_bytes(audio)
    reference={"archive":"fixture.zip","path":"Cuadernillo.pdf","sha256":pd,"page":1,"kind":"booklet","variant":"ordinary"}
    common={"schema_version":1,"source_sha256":source,"publication_allowed":False}
    def write(prefix,data):
        (root/(prefix+"-"+source+".json")).write_text(json.dumps({**common,**data}))
    write("manifest",{"storage":"private_local","entries":[{"archive":"fixture.zip","path":"Cuadernillo.pdf","object_id":pd,"status":"inventoried"}]})
    write("images",{"documents":[{"archive":"fixture.zip","path":"Cuadernillo.pdf","document_sha256":pd,"status":"needs_review","pages":[{"page":1,"images":[{"object_id":im,"width":32,"height":24}]}]}]})
    write("audio",{"audio":[{"archive":"fixture.zip","path":"audio.wav","object_id":au,"duration_seconds":1,"detected_format":"wav","status":"needs_review"},{"archive":"different.zip","path":"other.wav","object_id":"b"*64,"duration_seconds":1,"detected_format":"wav","status":"needs_review"}]})
    from teachers import TeacherPrincipal
    user=TeacherPrincipal({"id":1,"roles":["manager"]},sha(b"synthetic session"))
    with patch.dict(os.environ,{"RELEASED_PRIVATE_ROOT":tmp}),patch.object(released.psycopg,"connect",return_value=FakeConnection()):
        page=released.preview(1,1,0,user)
        assert page.media_type=="image/png" and page.body.startswith(b"\x89PNG")
        assert page.headers["cache-control"]=="no-store"
        _,index=released.private_media_index(1,1,user)
        assert len(index["images"])==len(index["audio"])==1
        assert index["publication_allowed"] is False
        result=released.private_media_preview(1,1,"images",im,user)
        assert result.media_type=="image/png"
        with Image.open(io.BytesIO(result.body)) as out:assert out.size==(32,24)
        result=released.private_media_preview(1,1,"audio",au,user)
        assert result.media_type=="audio/mpeg" and len(result.body)>100
        assert result.headers["cache-control"]=="no-store"
        reject(lambda:released.private_media_preview(1,1,"audio","b"*64,user),404)
        # Exercise the actual transfer service and normalizer with synthetic files.
        # Database writes are captured here; real transaction/constraint coverage belongs to CI integration.
        from fastapi import Response
        transfers={}
        assets={}
        class TransferConnection:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def execute(self,query,args):
                self.row=None
                if "SELECT id FROM teachers" in query or "SELECT 1 FROM teacher_sessions" in query:self.row=(1,)
                elif "FROM released_imports" in query and "JOIN" not in query:self.row=(1,)
                elif "SELECT revision,review_status" in query:self.row=(2,"reviewed","permitted","ordinary")
                elif "SELECT 1 FROM released_media_transfers" in query:self.row=(1,) if tuple(args) in transfers else None
                elif "SELECT 1 FROM subjects" in query:self.row=(1,)
                elif "INSERT INTO bank_media" in query:
                    mid=len(assets)+1;assets[mid]=args;self.row=(mid,)
                elif "INSERT INTO released_media_transfers" in query:
                    transfers[(args[0],args[3],args[4])]=args
                elif "INSERT INTO security_audit" in query:pass
                else:raise AssertionError(query)
                return self
            def fetchone(self):return self.row
        with patch.object(released,"private_media_index",return_value=(root,index)),patch.object(released.psycopg,"connect",side_effect=lambda **kw:TransferConnection()),patch.object(released,"owned",return_value=None):
            request=released.MediaTransfer(expected_revision=2,subject_id=1,title="Fixture",description="Descripción accesible",justification="Autorización sintética para CI",association_confirmed=True,rights_confirmed=True)
            result=released.transfer_media(1,1,"images",im,request,Response(),user)
            assert result["mime_type"]=="image/png" and result["source_sha256"]==im
            assert result["review_required"] and result["publication_allowed"] is False
            assert sha(assets[result["id"]][5])==result["sha256"]
            reject(lambda:released.transfer_media(1,1,"images",im,request,Response(),user),409)
            reject(lambda:released.transfer_media(1,1,"audio",au,request,Response(),user),422)
            audio_request=request.model_copy(update={"transcript":"Silencio de prueba"})
            result=released.transfer_media(1,1,"audio",au,audio_request,Response(),user)
            assert result["mime_type"]=="audio/wav" and result["source_sha256"]==au
            assert assets[result["id"]][7]=="Silencio de prueba"
            assert len(transfers)==len(assets)==2
            reject(lambda:released.transfer_media(1,1,"audio",au,audio_request,Response(),user),409)
            reject(lambda:released.transfer_media(1,1,"audio","b"*64,audio_request,Response(),user),404)
            assert (derived/im).read_bytes()==png and (objects/au).read_bytes()==audio
        print("Private media transfer and normalization checks passed")
        (objects/pd).write_bytes(b"tampered")
        reject(lambda:released.preview(1,1,0,user),404)
        (derived/im).write_bytes(b"tampered")
        reject(lambda:released.private_media_preview(1,1,"images",im,user),422)
        (objects/au).write_bytes(b"tampered")
        reject(lambda:released.private_media_preview(1,1,"audio",au,user),422)
print("Private PDF, image, audio and tamper checks passed")
