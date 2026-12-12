"""Create a private page-level review index from a verified local resource manifest.
Requires pypdf. No question answers or publication decisions are inferred.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

MAX_PAGES=500
MAX_TEXT=100000
SHA=re.compile(r"^[0-9a-f]{64}$")
ITEM=re.compile(r"(?<![A-Z0-9])RE[ \t_\-–]+2[ \t]*S[ \t_\-–]+([A-Z]{2,5})[ \t_\-–]+([0-9]{1,3})[ \t_\-–]+([0-9]{1,3})(?![A-Z0-9])",re.IGNORECASE)
PRINTED_NUMBER=re.compile(r"(?im)^[ \t]*(?:pregunta|actividad|item|ítem)[ \t]+([0-9]{1,3})(?=[ \t.:)\-]|$)")

def candidate_ids(text):
    return sorted({"RE_2S_"+ "_".join(m.groups()).upper() for m in ITEM.finditer(text)})

def printed_numbers(text):
    # Evidence only; printed numbers are not globally unique question identifiers.
    return sorted({int(m.group(1)) for m in PRINTED_NUMBER.finditer(text) if int(m.group(1))>0})

def extract(manifest):
    from pypdf import PdfReader
    root=manifest.resolve().parent
    data=json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("schema_version")!=1 or data.get("storage")!="private_local" or data.get("publication_allowed") is not False:
        raise ValueError("Expected private unpublished manifest")
    source=data.get("source_sha256","")
    if not SHA.fullmatch(source):raise ValueError("Invalid source hash")
    results=[]
    for entry in data["entries"]:
        if entry.get("status")!="inventoried" or Path(entry["path"]).suffix.lower()!=".pdf":
            continue
        digest=entry.get("object_id","")
        row={"archive":entry["archive"],"path":entry["path"],"sha256":digest,"pages":[],"status":"needs_review","publishable":False,"rights":"unverified"}
        results.append(row)
        try:
            if not SHA.fullmatch(digest) or digest!=entry.get("sha256"):
                raise ValueError("Invalid object identity")
            obj=root/"objects"/digest
            if obj.is_symlink() or obj.parent.is_symlink():raise ValueError("Unexpected symbolic link")
            with obj.open("rb") as stream:
                if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:raise ValueError("Object integrity mismatch")
                stream.seek(0)
                reader=PdfReader(stream,strict=False)
                if reader.is_encrypted:raise ValueError("Encrypted PDF")
                if len(reader.pages)>MAX_PAGES:raise ValueError("Page limit")
                for number,page in enumerate(reader.pages,1):
                    text=page.extract_text() or ""
                    truncated=len(text)>MAX_TEXT
                    text=text[:MAX_TEXT]
                    row["pages"].append({"page":number,"text":text,"candidate_item_ids":candidate_ids(text),"candidate_printed_numbers":printed_numbers(text),"review_required":True,"text_truncated":truncated,"status":"text_candidate" if text.strip() else "visual_review_required"})
        except Exception as exc:
            row["status"]="quarantined"
            row["error_type"]=type(exc).__name__
    return {"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,"documents":results}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    result=extract(args.manifest)
    output=args.manifest.resolve().parent/("pages-"+result["source_sha256"]+".json")
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2)
    print(f"{len(result['documents'])} PDF documents indexed; publication disabled")

if __name__=="__main__":
    main()
