"""Bounded local audio conversion; never accepts URLs or arbitrary command arguments."""
import subprocess
import io
import wave
from fastapi import HTTPException

def run(args,data):
    try:
        p=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=25,check=True)
        return p.stdout
    except (subprocess.SubprocessError,OSError):
        raise HTTPException(422,"Audio comprimido no válido")

def normalize_compressed(raw):
    ogg=raw.startswith(b"OggS")
    fmt="ogg" if ogg else "mp3"
    # Decode at most 301 seconds to bounded mono PCM. Explicit demuxer and pipe-only protocols.
    pcm=run(["ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","pipe","-f",fmt,"-i","pipe:0","-map","0:a:0","-vn","-sn","-dn","-t","301","-ac","1","-ar","24000","-f","s16le","pipe:1"],raw)
    if not pcm or len(pcm)>300*24000*2 or len(pcm)%2:raise HTTPException(422,"Duración de audio no permitida")
    codec=["-c:a","libvorbis","-q:a","4"] if ogg else ["-c:a","libmp3lame","-b:a","96k","-write_xing","0","-id3v2_version","0"]
    payload=run(["ffmpeg","-nostdin","-v","error","-f","s16le","-ar","24000","-ac","1","-i","pipe:0","-map_metadata","-1",*codec,"-f",fmt,"pipe:1"],pcm)
    return ("audio/ogg" if ogg else "audio/mpeg"),payload

def duration_seconds(mime,payload):
    if mime=="audio/wav":
        with wave.open(io.BytesIO(payload),"rb") as w:return w.getnframes()/w.getframerate()
    fmt="ogg" if mime=="audio/ogg" else "mp3"
    pcm=run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","pipe","-f",fmt,"-i","pipe:0","-map","0:a:0","-t","302","-ac","1","-ar","24000","-f","s16le","pipe:1"],payload)
    return len(pcm)/48000

def export_mp3(mime,payload):
    if mime=="audio/mpeg":return payload
    fmt={"audio/wav":"wav","audio/ogg":"ogg"}.get(mime)
    if not fmt:raise HTTPException(404,"Audio no disponible")
    return run(["ffmpeg","-nostdin","-v","error","-xerror","-protocol_whitelist","pipe","-f",fmt,"-i","pipe:0","-map","0:a:0","-t","300","-ac","1","-ar","44100","-map_metadata","-1","-c:a","libmp3lame","-b:a","128k","-f","mp3","pipe:1"],payload)

def mp3_attachment(mid,mime,payload):
    from fastapi import Response
    return Response(content=export_mp3(mime,payload),media_type="audio/mpeg",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":f'attachment; filename="audio-{mid}.mp3"'})
