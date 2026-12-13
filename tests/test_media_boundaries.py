"""Synthetic media normalization tests; no persistent writes."""
import io
import wave
from unittest.mock import patch
from PIL import Image,PngImagePlugin
from fastapi import HTTPException
from media import normalize,MAX_BYTES

def reject(raw):
    try:normalize(raw)
    except HTTPException as e:assert e.status_code==422
    else:raise AssertionError("Invalid media accepted")

for raw in (b"",b"x"*(MAX_BYTES+1),b"<svg/>",b"RIFF"+b"\x00"*4+b"WAVE",b"\x89PNG\r\n\x1a\n"):
    reject(raw)
image=Image.new("RGB",(32,24),"blue")
out=io.BytesIO()
info=PngImagePlugin.PngInfo()
info.add_text("Comment","synthetic metadata")
image.save(out,format="PNG",pnginfo=info)
raw=out.getvalue()
mime,clean=normalize(raw)
assert mime=="image/png"
with Image.open(io.BytesIO(clean)) as im:
    assert im.size==(32,24) and "Comment" not in im.info
with patch("media.MAX_BYTES",len(clean)-1):
    # A compact input that grows during normalization must also be rejected.
    compact=io.BytesIO()
    image.save(compact,format="PNG",optimize=True)
    reject(compact.getvalue())
out=io.BytesIO()
with wave.open(out,"wb") as wav:
    wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(8000);wav.writeframes(b"\x00\x00"*800)
raw=out.getvalue()
mime,clean=normalize(raw)
assert mime=="audio/wav"
reject(raw[:-10])
out=io.BytesIO()
with wave.open(out,"wb") as wav:
    wav.setnchannels(3);wav.setsampwidth(2);wav.setframerate(8000);wav.writeframes(b"\x00"*600)
reject(out.getvalue())
print("Media normalization boundaries passed")
