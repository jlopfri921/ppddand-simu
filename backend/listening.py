"""Server-authorized playback starts. Caller holds the convocation lock."""
from audio_codec import duration_seconds
from datetime import timedelta
from fastapi import HTTPException,Response

def scope_state(conn,cid,pos,policy,unit_id=""):
    opened,now=conn.execute("SELECT opened_at,clock_timestamp() FROM convocations WHERE id=%s",(cid,)).fetchone()
    initial=opened+timedelta(seconds=policy["reading_seconds"])
    result=[]
    for mid in policy["media_ids"]:
        count,last=conn.execute("SELECT count(*) FILTER (WHERE r.play_id IS NULL),max(p.next_allowed_at) FROM listening_plays p LEFT JOIN listening_recoveries r ON r.play_id=p.id WHERE p.convocation_id=%s AND p.position=%s AND p.media_id=%s AND p.unit_id=%s",(cid,pos,mid,unit_id)).fetchone()
        result.append({"media_id":mid,"used":count,"remaining":max(0,policy["repetitions"]-count),"wait_seconds":max(0,__import__("math").ceil((max(initial,last or initial)-now).total_seconds()))})
    return {"items":result}

def authorize_play(conn,cid,pos,mid,policy,teacher_id=None,unit_id=""):
    if mid not in policy.get("media_ids",[]):raise HTTPException(404,"Audio no disponible")
    state=next(x for x in scope_state(conn,cid,pos,policy,unit_id)["items"] if x["media_id"]==mid)
    if state["remaining"]<=0:raise HTTPException(409,"Reproducciones agotadas")
    if state["wait_seconds"]>0:raise HTTPException(409,"Espere el tiempo de lectura o pausa")
    row=conn.execute("SELECT payload,mime_type FROM bank_media WHERE id=%s AND mime_type IN ('audio/wav','audio/mpeg','audio/ogg')",(mid,)).fetchone()
    if not row:raise HTTPException(404,"Audio no disponible")
    payload=bytes(row[0])
    duration=duration_seconds(row[1],payload)
    now,deadline=conn.execute("SELECT clock_timestamp(),opened_at+duration_minutes*interval '1 minute' FROM convocations WHERE id=%s",(cid,)).fetchone()
    if now+timedelta(seconds=duration)>deadline:raise HTTPException(409,"Tiempo insuficiente para escuchar el audio")
    conn.execute("INSERT INTO listening_plays(convocation_id,position,media_id,started_at,next_allowed_at,teacher_id,unit_id) VALUES (%s,%s,%s,%s,%s,%s,%s)",(cid,pos,mid,now,now+timedelta(seconds=duration+policy["pause_seconds"]),teacher_id,unit_id))
    return Response(content=payload,media_type=row[1],headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":"inline"})
