"""Private scoring evidence index; codes are not scores and never imply a correct answer."""
import argparse
import json
import os
from pathlib import Path
import re
from link_released import normalized

CODE=re.compile(r"\b(?:codigo|codificacion)\s*[:.]?\s*([0-9])\b")
RUBRIC=re.compile(r"\b(?:rubrica|nivel de desempeno|criterios de correccion|ponderacion)\b")

def review(pages,links):
    if any(d.get("schema_version")!=1 or d.get("publication_allowed") is not False for d in (pages,links)):
        raise ValueError("Expected private review indexes")
    source=pages["source_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}",source) or links["source_sha256"]!=source:
        raise ValueError("Source mismatch")
    lookup={}
    for doc in pages["documents"]:
        if doc.get("status")!="needs_review":continue
        for p in doc["pages"]:
            lookup[(doc["archive"],doc["path"],doc["sha256"],p["page"])]=p
    records=[]
    for item in links["records"]:
        evidence=[]
        for ref in item["references"]:
            if ref["kind"]!="guide":continue
            page=lookup.get((ref["archive"],ref["path"],ref["sha256"],ref["page"]))
            if page is None:raise ValueError("Missing evidence page")
            text=normalized(page["text"])
            evidence.append({"reference":ref,"candidate_codes":sorted(set(CODE.findall(text))),"rubric_marker":bool(RUBRIC.search(text)),"page_has_multiple_items":len(page["candidate_item_ids"])>1,"text_truncated":page["text_truncated"]})
        records.append({"id":item["id"],"source_item_id":item["source_item_id"],"variant":item["variant"],"link_status":item["status"],"evidence":evidence,"approved_code_mapping":None,"approved_rubric":None,"approved_weight":None,"review_required":True,"publishable":False,"rights":"unverified"})
    return {"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,"records":records}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pages",type=Path)
    parser.add_argument("links",type=Path)
    args=parser.parse_args()
    result=review(json.loads(args.pages.read_text(encoding="utf-8")),json.loads(args.links.read_text(encoding="utf-8")))
    output=args.pages.resolve().parent/("scoring-"+result["source_sha256"]+".json")
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as handle:json.dump(result,handle,ensure_ascii=False,indent=2)
    print(f"{len(result['records'])} scoring candidates; manual approval required")

if __name__=="__main__":
    main()
