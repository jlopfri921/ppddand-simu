"""Exercise production decoders with synthetic, deliberately invalid archives."""
import io
import zipfile
import warnings
from fastapi import HTTPException
from exams import decode_exam_docx,decode_exam_xlsx,decode_portable_zip

def archive(entries):
    buf=io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",UserWarning)
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
            for name,data in entries:z.writestr(name,data)
    return buf.getvalue()

def rejects(fn,raw):
    try:fn(raw)
    except HTTPException as e:assert e.status_code==422,e.status_code
    else:raise AssertionError("Invalid archive accepted")

for decoder in (decode_exam_docx,decode_exam_xlsx):
    for entries in (
        [("../outside.xml","<x/>")],
        [("part.xml","<x/>"),("PART.XML","<x/>")],
        [("part.XML","<!DOCTYPE x><x/>")],
        [("part.RELS",'<Relationships><Relationship TargetMode="External"/></Relationships>')],
        [("part.bin","<x/>")],
        [("part.xml",b"\x00<x/>")],
        [("part.xml",b"x"*(8*1024*1024+1))],
    ):
        rejects(decoder,archive(entries))
for entries in (
    [("exam.json",'{"package":{},"package":{}}')],
    [("exam.json",'{"package":{},"score":NaN}')],
    [("exam.json",'{"package":{}}'),("../outside.png",b"x")],
    [("exam.json",'{"package":{}}'),("exam.json",'{}')],
    [("exam.json",'{"package":{}}'),("media/unused.png",b"x")],
):
    rejects(decode_portable_zip,archive(entries))
print("Hostile import package rejection checks passed")
