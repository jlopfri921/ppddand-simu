"""Store inventoried resources locally, outside the application and repository."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from inventory_released import inventory

def import_archive(source, root):
    root=root.resolve()
    repo=Path(__file__).resolve().parents[1]
    if root==repo or repo in root.parents:
        raise ValueError("Choose a private directory outside the repository")
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    objects=root/"objects"
    objects.mkdir(mode=0o700,exist_ok=True)
    if objects.is_symlink():
        raise ValueError("Object directory must not be a symlink")
    def store(data,digest):
        target=objects/digest
        if target.is_symlink():
            raise ValueError("Unexpected symbolic link")
        if not target.exists():
            fd,tmp=tempfile.mkstemp(dir=objects)
            try:
                with os.fdopen(fd,"wb") as stream:
                    stream.write(data)
                os.replace(tmp,target)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
        with target.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:
                raise ValueError("Stored object integrity mismatch")
        return digest
    result=inventory(source,store=store)
    result["storage"]="private_local"
    manifest=root/("manifest-"+result["source_sha256"]+".json")
    # Exclusive creation: never overwrite existing provenance records.
    fd=os.open(manifest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
    return manifest

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("private_directory",type=Path)
    args=parser.parse_args()
    print(import_archive(args.archive,args.private_directory))
