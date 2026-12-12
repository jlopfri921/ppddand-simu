"""Build a private candidate linkage index. Never infer answers or authorize publication."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import unicodedata

def normalized(value):
    return "".join(c for c in unicodedata.normalize("NFKD",value.casefold()) if not unicodedata.combining(c))

def classify(path):
    name=normalized(Path(path).stem)
    if "guia" in name and ("codificacion" in name or "correccion" in name):
        return "guide"
    if "cuadernillo" in name or "cuaderno" in name:
        return "booklet"
    return "unknown"

def variant(path):
    name=normalized(path)
    if re.search(r"\b(adaptad[oa]s?|adaptacion|acs)\b",name):
        return "adapted"
    # Ordinary status is not inferred merely from the absence of an adaptation label.
    if re.search(r"\bordinari[oa]s?\b",name):
        return "ordinary"
    return "unknown"

def link(data):
    if data.get("schema_version")!=1 or data.get("publication_allowed") is not False:
        raise ValueError("Expected private page index")
    source=data.get("source_sha256","")
    if not re.fullmatch(r"[0-9a-f]{64}",source):
        raise ValueError("Invalid source fingerprint")
    groups=defaultdict(list)
    unclassified=[]
    for doc in data["documents"]:
        if doc.get("status")!="needs_review":continue
        digest=doc["sha256"]
        if not re.fullmatch(r"[0-9a-f]{64}",digest):raise ValueError("Invalid document fingerprint")
        kind=classify(doc["path"])
        v=variant(doc["archive"]+"/"+doc["path"])
        for page in doc["pages"]:
            ref={"archive":doc["archive"],"path":doc["path"],"sha256":digest,"page":page["page"],"kind":kind,"variant":v}
            if not page["candidate_item_ids"]:
                unclassified.append(ref)
            for item in set(page["candidate_item_ids"]):
                groups[(doc["archive"],item)].append(ref)
    records=[]
    for (archive,item),refs in sorted(groups.items()):
        known={r["variant"] for r in refs if r["variant"]!="unknown"}
        # Separate explicitly identified variants. Unknown references are not
        # silently assigned to either variant when both are present.
        partitions=[]
        if len(known)>1:
            for v in sorted(known):
                partitions.append((v,[r for r in refs if r["variant"]==v]))
            unknown=[r for r in refs if r["variant"]=="unknown"]
            if unknown:partitions.append(("unknown",unknown))
        else:
            partitions.append((next(iter(known)) if known else "unknown",refs))
        for v,subset in partitions:
            guides=[r for r in subset if r["kind"]=="guide"]
            booklets=[r for r in subset if r["kind"]=="booklet"]
            status="candidate_pair" if len(guides)==len(booklets)==1 and len(subset)==2 else "ambiguous" if guides and booklets else "missing_counterpart"
            # Preserve the legacy identifier for unsplit groups.
            identity=[source,archive,item] if len(known)<=1 else [source,archive,item,v]
            key=hashlib.sha256(json.dumps(identity,ensure_ascii=False).encode()).hexdigest()
            records.append({"id":key,"source_item_id":item,"archive":archive,"variant":v,"status":status,"references":subset,"review_required":True,"publishable":False,"rights":"unverified"})
    return {"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,"records":records,"unclassified_pages":unclassified}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages",type=Path)
    args=parser.parse_args()
    result=link(json.loads(args.pages.read_text(encoding="utf-8")))
    output=args.pages.resolve().parent/("links-"+result["source_sha256"]+".json")
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2)
    print(f"{len(result['records'])} candidate records; publication disabled")

if __name__=="__main__":
    main()
