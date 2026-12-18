"""Extract embedded PDF images as private review candidates, never as published assets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import re

MAX_IMAGE=32*1024**2
MAX_TOTAL=512*1024**2
MAX_IMAGES=5000
MAX_PAGES=500
SHA=re.compile(r"^[0-9a-f]{64}$")

def extract_images(manifest):
    from pypdf import PdfReader
    root=manifest.resolve().parent
    data=json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("schema_version")!=1 or data.get("storage")!="private_local" or data.get("publication_allowed") is not False:
        raise ValueError("Expected private unpublished manifest")
    source=data.get("source_sha256","")
    if not SHA.fullmatch(source):raise ValueError("Invalid source fingerprint")
    objects=root/"objects"
    if objects.is_symlink() or not objects.is_dir():raise ValueError("Invalid object directory")
    derived=root/"derived_images"
    derived.mkdir(mode=0o700,exist_ok=True)
    if derived.is_symlink() or not derived.is_dir():raise ValueError("Invalid derived directory")
    rows=[]
    total=0
    count=0
    def save(blob):
        digest=hashlib.sha256(blob).hexdigest()
        path=derived/digest
        if path.is_symlink():raise ValueError("Unexpected symbolic link")
        if not path.exists():
            fd,tmp=tempfile.mkstemp(dir=derived)
            try:
                with os.fdopen(fd,"wb") as stream:stream.write(blob)
                os.replace(tmp,path)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:raise ValueError("Image integrity mismatch")
        return digest
    for entry in data["entries"]:
        if entry.get("status")!="inventoried" or Path(entry["path"]).suffix.lower()!=".pdf":continue
        row={"archive":entry["archive"],"path":entry["path"],"document_sha256":entry.get("object_id"),"pages":[],"status":"needs_review","publishable":False}
        rows.append(row)
        try:
            digest=entry.get("object_id","")
            if not SHA.fullmatch(digest) or digest!=entry.get("sha256"):raise ValueError("Invalid object identity")
            obj=objects/digest
            if obj.is_symlink():raise ValueError("Unexpected symbolic link")
            with obj.open("rb") as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:raise ValueError("Object integrity mismatch")
                stream.seek(0)
                reader=PdfReader(stream,strict=False)
                if reader.is_encrypted or len(reader.pages)>MAX_PAGES:raise ValueError("Unsupported PDF")
                for number,page in enumerate(reader.pages,1):
                    result={"page":number,"images":[],"visual_review_required":True}
                    row["pages"].append(result)
                    for index,image in enumerate(page.images,1):
                        count+=1
                        if count>MAX_IMAGES:raise ValueError("Image count limit")
                        blob=image.data
                        if len(blob)>MAX_IMAGE or total+len(blob)>MAX_TOTAL:raise ValueError("Image size limit")
                        total+=len(blob)
                        result["images"].append({"index":index,"original_name":image.name,"object_id":save(blob),"bytes":len(blob),"width":image.image.width if image.image else None,"height":image.image.height if image.image else None,"rights":"unverified","alt_text":None,"review_required":True,"publishable":False})
        except Exception as exc:
            row["status"]="quarantined"
            row["error_type"]=type(exc).__name__
    return {"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,"documents":rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    result=extract_images(args.manifest)
    output=args.manifest.resolve().parent/("images-"+result["source_sha256"]+".json")
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as handle:json.dump(result,handle,ensure_ascii=False,indent=2)
    print("Private image candidates indexed; publication disabled")

if __name__=="__main__":
    main()
