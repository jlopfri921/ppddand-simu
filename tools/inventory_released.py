"""Read-only inventory of locally supplied released resources; never publishes or extracts files."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

MAX_ENTRY = 128 * 1024**2
MAX_TOTAL = 1024**3
MAX_ENTRIES = 10000
MAX_DEPTH = 2

def inventory(source, store=None):
    entries = []
    remaining = MAX_TOTAL
    seen = 0
    def scan(stream, parent, depth):
        nonlocal remaining, seen
        with zipfile.ZipFile(stream) as archive:
            names = set()
            for item in archive.infolist():
                seen += 1
                if seen > MAX_ENTRIES:
                    raise ValueError("Too many archive entries")
                name = item.filename
                path = PurePosixPath(name.replace(chr(92), "/"))
                if item.is_dir():
                    continue
                row = {"archive":parent,"path":name,"bytes":item.file_size,"status":"quarantined","publishable":False}
                entries.append(row)
                if path.is_absolute() or ".." in path.parts or ":" in name or str(path) in names or stat.S_ISLNK(item.external_attr >> 16):
                    row["reason"]="unsafe_or_duplicate_path"
                    continue
                names.add(str(path))
                if item.file_size > MAX_ENTRY or item.file_size > remaining:
                    row["reason"]="size_limit"
                    continue
                try:
                    with archive.open(item) as handle:
                        data=handle.read(min(MAX_ENTRY,remaining)+1)
                    if len(data)!=item.file_size or len(data)>remaining:
                        raise ValueError("Invalid size")
                    remaining-=len(data)
                    row["sha256"]=hashlib.sha256(data).hexdigest()
                    row["status"]="inventoried"
                    row["rights"]="unverified"
                    if store is not None and path.suffix.lower()!=".zip":
                        row["object_id"]=store(data,row["sha256"])
                    if path.suffix.lower()==".zip":
                        if depth>=MAX_DEPTH:
                            row["status"]="quarantined"
                            row["reason"]="nesting_limit"
                        else:
                            scan(io.BytesIO(data),parent+"!/"+name,depth+1)
                except (zipfile.BadZipFile,RuntimeError,NotImplementedError,OSError,ValueError) as exc:
                    row["status"]="quarantined"
                    row["reason"]=type(exc).__name__
    with source.open("rb") as handle:
        digest=hashlib.file_digest(handle,"sha256").hexdigest()
        handle.seek(0)
        scan(handle,source.name,0)
    return {"schema_version":1,"source_sha256":digest,"official_assessment":False,"publication_allowed":False,"entries":entries}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.archive.resolve()==args.output.resolve():
        parser.error("Output must differ from archive")
    result=inventory(args.archive)
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2)
    print(f"Inventoried {len(result['entries'])} entries; publication disabled")

if __name__=="__main__":
    main()
