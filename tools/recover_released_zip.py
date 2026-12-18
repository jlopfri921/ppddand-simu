"""Recover complete local ZIP entries from a damaged archive, without extracting paths.
Only stored/deflated entries with explicit sizes and matching CRC are accepted.
"""
import hashlib
import struct
import zlib
from pathlib import PurePosixPath
from inventory_released import MAX_ENTRY, MAX_TOTAL, MAX_ENTRIES

def recover(raw,max_total=MAX_TOTAL,max_entries=MAX_ENTRIES):
    if not 0<=max_total<=MAX_TOTAL or not 0<=max_entries<=MAX_ENTRIES:raise ValueError("Invalid recovery limits")
    if len(raw)>MAX_ENTRY:raise ValueError("Archive size limit")
    pos=0
    total=0
    seen=set()
    recovered=[]
    issues=[]
    count=0
    while pos+30<=len(raw):
        if raw[pos:pos+4]!=b"PK\x03\x04":
            issues.append({"offset":pos,"reason":"local_header_missing"})
            break
        if count>=max_entries:raise ValueError("Entry count limit")
        count+=1
        _,version,flags,method,mtime,mdate,crc,packed,size,nlen,xlen=struct.unpack_from("<4s5H3I2H",raw,pos)
        start=pos+30+nlen+xlen
        end=start+packed
        if flags & (1|8|64|8192) or packed==0xffffffff or size==0xffffffff or start>len(raw) or end>len(raw):
            issues.append({"offset":pos,"reason":"unsupported_or_truncated_entry"})
            break
        try:
            name=raw[pos+30:pos+30+nlen].decode("utf-8" if flags&2048 else "cp437")
            path=PurePosixPath(name.replace(chr(92),"/"))
            if not name or path.is_absolute() or ".." in path.parts or ":" in name or "\x00" in name or str(path) in seen:raise ValueError("unsafe_or_duplicate_path")
            seen.add(str(path))
            if size>MAX_ENTRY or total+size>max_total:raise ValueError("size_limit")
            payload=raw[start:end]
            if method==0:data=payload
            elif method==8:
                decoder=zlib.decompressobj(-15)
                data=decoder.decompress(payload,size+1)
                if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:raise ValueError("incomplete_deflate")
            else:raise ValueError("unsupported_compression")
            if len(data)!=size or zlib.crc32(data)&0xffffffff!=crc:raise ValueError("size_or_crc_mismatch")
            total+=size
            if not name.endswith("/"):
                recovered.append({"path":name,"sha256":hashlib.sha256(data).hexdigest(),"crc32":f"{crc:08x}","bytes":size,"offset":pos,"data":data,"rights":"unverified","publishable":False,"review_required":True})
        except (ValueError,UnicodeError,zlib.error) as exc:
            issues.append({"offset":pos,"reason":str(exc)})
        pos=end
    return recovered,issues
