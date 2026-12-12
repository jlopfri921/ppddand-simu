"""Reconcile previously curated candidate metadata with a private page index.
No content, rights decisions or approvals are imported from previous indexes.
"""
import argparse
import json
import os
import re
from pathlib import Path
from link_released import link

HASH=re.compile(r"^[0-9a-f]{64}$")
VARIANTS={"ordinary","adapted","unknown"}
KINDS={"guide","booklet","unknown"}

def reconcile(pages,previous):
    if any(d.get("schema_version")!=1 or d.get("official_assessment") is not False or d.get("publication_allowed") is not False for d in (pages,previous)):
        raise ValueError("Expected private unpublished indexes")
    source=pages.get("source_sha256","")
    if not HASH.fullmatch(source) or previous.get("source_sha256")!=source:
        raise ValueError("Source fingerprint mismatch")
    lookup={(d["archive"],d["path"],d["sha256"],p["page"])
            for d in pages["documents"] if d.get("status")=="needs_review" for p in d["pages"]}
    def refkey(r):return (r["archive"],r["path"],r["sha256"],r["page"])
    accepted=[]
    rejected=[]
    seen=set()
    covered=set()
    for r in previous["records"]:
        key=r.get("id","")
        if not HASH.fullmatch(key) or key in seen:raise ValueError("Invalid or duplicate candidate identity")
        seen.add(key)
        refs=r.get("references",[])
        variant=r.get("variant")
        item=r.get("source_item_id","")
        archive=r.get("archive","")
        if (not isinstance(item,str) or not item.strip() or len(item)>160 or
            not isinstance(archive,str) or not archive.strip() or len(archive)>2000 or
            variant not in VARIANTS or not 1<=len(refs)<=100 or
            any(set(ref)!={"archive","path","sha256","page","kind","variant"} or
                refkey(ref) not in lookup or ref["archive"]!=archive or
                ref["kind"] not in KINDS or ref["variant"] not in VARIANTS or
                (variant!="unknown" and ref["variant"] not in {variant,"unknown"}) for ref in refs)):
            rejected.append({"id":key,"reason":"unverified_or_conflicting_reference"})
            continue
        guides=sum(ref["kind"]=="guide" for ref in refs)
        booklets=sum(ref["kind"]=="booklet" for ref in refs)
        status="missing_counterpart" if not guides or not booklets else "ambiguous"
        # Curated links remain candidates; never upgrade uncertain associations.
        if guides==booklets==1 and len(refs)==2 and r.get("status")=="candidate_pair":
            status="candidate_pair"
        accepted.append({"id":key,"source_item_id":item,"archive":archive,"variant":variant,
                         "status":status,"references":refs,"review_required":True,
                         "publishable":False,"rights":"unverified"})
        covered.add((archive,item,variant))
    added=0
    overlaps=[]
    for r in link(pages)["records"]:
        identity=(r["archive"],r["source_item_id"],r["variant"])
        if r["id"] in seen or any(a==identity[0] and i==identity[1] and (v==identity[2] or "unknown" in {v,identity[2]}) for a,i,v in covered):
            overlaps.append(r["id"])
            continue
        accepted.append(r)
        seen.add(r["id"])
        added+=1
    if len(accepted)>2000:raise ValueError("Candidate limit exceeded; split source through a reviewed procedure")
    result={"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,"records":accepted}
    audit={"source_sha256":source,"previous_accepted":len(accepted)-added,"automatic_added":added,"rejected":rejected,"automatic_overlaps":overlaps,"publication_allowed":False}
    return result,audit

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages",type=Path)
    parser.add_argument("previous",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("audit",type=Path)
    args=parser.parse_args()
    paths=[p.resolve() for p in (args.pages,args.previous,args.output,args.audit)]
    if len(set(paths))!=4:parser.error("Use distinct paths")
    repo=Path(__file__).resolve().parents[1]
    if any(p==repo or repo in p.parents for p in paths[2:]):parser.error("Outputs must remain outside repository")
    if any(p.exists() for p in paths[2:]):parser.error("Outputs must not already exist")
    result,audit=reconcile(json.loads(args.pages.read_text(encoding="utf-8")),json.loads(args.previous.read_text(encoding="utf-8")))
    for path,data in ((args.output,result),(args.audit,audit)):
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as handle:json.dump(data,handle,ensure_ascii=False,indent=2)
    print(f"{len(result['records'])} private candidates; {len(audit['rejected'])} rejected; publication disabled")

if __name__=="__main__":
    main()
