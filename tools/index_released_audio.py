"""Validate local audio candidates with bounded ffmpeg decoding; preserve original bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

SHA=re.compile(r"^[0-9a-f]{64}$")
EXTENSIONS={".wav",".mp3",".ogg",".m4a",".flac",".aac"}
MAX_BYTES=128*1024**2
MAX_SECONDS=300
RATE=24000

def detect(raw):
    if raw.startswith(b"RIFF") and raw[8:12]==b"WAVE":return "wav"
    if raw.startswith(b"OggS"):return "ogg"
    if raw.startswith(b"fLaC"):return "flac"
    if raw.startswith(b"ID3") or (len(raw)>2 and raw[0]==255 and raw[1]&224==224 and raw[1]&6):return "mp3"
    return None

def index_audio(manifest):
    root=manifest.resolve().parent
    data=json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("schema_version")!=1 or data.get("storage")!="private_local" or data.get("publication_allowed") is not False:
        raise ValueError("Expected private unpublished manifest")
    source=data.get("source_sha256","")
    if not SHA.fullmatch(source):raise ValueError("Invalid source fingerprint")
    objects=root/"objects"
    if objects.is_symlink() or not objects.is_dir():raise ValueError("Invalid object directory")
    records=[]
    cache={}
    for entry in data["entries"]:
        suffix=Path(entry["path"]).suffix.lower()
        if entry.get("status")!="inventoried" or suffix not in EXTENSIONS:continue
        digest=entry.get("object_id","")
        row={"archive":entry["archive"],"path":entry["path"],"object_id":digest,"declared_extension":suffix,"publishable":False,"rights":"unverified","review_required":True,"status":"quarantined"}
        records.append(row)
        try:
            if not SHA.fullmatch(digest) or digest!=entry.get("sha256"):raise ValueError("Invalid object identity")
            obj=objects/digest
            if obj.is_symlink() or not obj.is_file() or obj.stat().st_size>MAX_BYTES:raise ValueError("Invalid audio object")
            if digest not in cache:
                raw=obj.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("Object integrity mismatch")
                fmt=detect(raw)
                if fmt is None:raise ValueError("Unsupported audio signature")
                pcm=subprocess.run(["ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","pipe","-f",fmt,"-i","pipe:0","-map","0:a:0","-vn","-sn","-dn","-t",str(MAX_SECONDS+1),"-ac","1","-ar",str(RATE),"-f","s16le","pipe:1"],input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=25,check=True).stdout
                if not pcm or len(pcm)%2:raise ValueError("Invalid decoded audio")
                duration=len(pcm)/(2*RATE)
                cache[digest]={"detected_format":fmt,"duration_seconds":duration,"status":"needs_review" if duration<=MAX_SECONDS and fmt in {"wav","mp3","ogg"} else "requires_conversion_or_policy_review","pcm_sha256":hashlib.sha256(pcm).hexdigest()}
            row.update(cache[digest])
            row["extension_mismatch"]=suffix!="."+row["detected_format"]
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            row["error_type"]=type(exc).__name__
    return {"schema_version":1,"source_sha256":source,"official_assessment":False,"publication_allowed":False,"audio":records}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    result=index_audio(args.manifest)
    output=args.manifest.resolve().parent/("audio-"+result["source_sha256"]+".json")
    fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8") as handle:json.dump(result,handle,ensure_ascii=False,indent=2)
    print(f"{len(result['audio'])} audio candidates indexed; publication disabled")

if __name__=="__main__":
    main()
