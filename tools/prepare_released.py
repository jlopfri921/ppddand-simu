"""Prepare a fresh private resource directory; never publish or load database records."""
import argparse
import json
import os
from pathlib import Path
from collections import Counter
from store_released import import_archive
from extract_released import extract
from link_released import link
from reconcile_released import reconcile
from extract_released_images import extract_images
from index_released_audio import index_audio
from review_released_scoring import review

def prepare(archive,root,previous=None):
    if root.exists():raise ValueError("Use a new private directory")
    manifest=import_archive(archive,root)
    inventory=json.loads(manifest.read_text(encoding="utf-8"))
    source=inventory["source_sha256"]
    def write(prefix,data):
        path=root/(prefix+"-"+source+".json")
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2)
    pages=extract(manifest)
    write("pages",pages)
    if previous is None:
        links=link(pages)
    else:
        links,audit=reconcile(pages,json.loads(previous.read_text(encoding="utf-8")))
        write("reconciliation",audit)
    write("links",links)
    images=extract_images(manifest)
    write("images",images)
    audio=index_audio(manifest)
    write("audio",audio)
    scoring=review(pages,links)
    write("scoring",scoring)
    report={"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,
            "inventory":dict(Counter(r["status"] for r in inventory["entries"])),
            "documents":dict(Counter(r["status"] for r in pages["documents"])),
            "candidates":len(links["records"]),
            "variants":dict(Counter(r["variant"] for r in links["records"])),
            "link_status":dict(Counter(r["status"] for r in links["records"])),
            "audio":dict(Counter(r["status"] for r in audio["audio"])),
            "image_documents":dict(Counter(r["status"] for r in images["documents"])),
            "database_imported":False,"pedagogical_review_required":True}
    write("preparation",report)
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("private_directory",type=Path)
    parser.add_argument("--previous",type=Path)
    args=parser.parse_args()
    print(json.dumps(prepare(args.archive,args.private_directory,args.previous),ensure_ascii=False,indent=2))
