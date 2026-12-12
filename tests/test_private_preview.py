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
    user={"id":1}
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
        (objects/pd).write_bytes(b"tampered")
        reject(lambda:released.preview(1,1,0,user),404)
        (derived/im).write_bytes(b"tampered")
        reject(lambda:released.private_media_preview(1,1,"images",im,user),422)
        (objects/au).write_bytes(b"tampered")
        reject(lambda:released.private_media_preview(1,1,"audio",au,user),422)
print("Private PDF, image, audio and tamper checks passed")
