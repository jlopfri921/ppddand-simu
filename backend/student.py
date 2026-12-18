import json
from numeric_answers import parse_number
import secrets
import hmac
from datetime import datetime,timezone
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,HTTPException,Response,Request
from pydantic import BaseModel,Field
from security import digest
from auth_limits import reject_unknown
from datetime import timedelta

router=APIRouter(prefix="/api/student")
COOKIE="ppdd_student"
class Login(BaseModel):
    convocation:str=Field(pattern=r"^SIM-[1-9][0-9]{0,8}$")
    username:str=Field(pattern=r"^SIM[1-9][0-9]{0,8}-[0-9]{2,10}$")
    password:str=Field(min_length=16,max_length=64)

@router.post("/login")
def login(body:Login,response:Response):
    cid=int(body.convocation[4:])
    pos=int(body.username.rsplit("-",1)[1])
    token=secrets.token_urlsafe(32)
    with psycopg.connect() as conn:
        c=conn.execute("SELECT individual_start,admission_closed_at,opened_at,duration_minutes,status FROM convocations WHERE id=%s FOR UPDATE",(cid,)).fetchone()
        if not c:
            reject_unknown(conn,"student",401,"La convocatoria no existe. Comprueba el código SIM de la tarjeta.")
        if c[4]!="open":
            reasons={
                "draft":"La convocatoria aún no está abierta. Espera a que el profesorado abra la prueba.",
                "closed":"La convocatoria está cerrada. Consulta al profesorado.",
                "cancelled":"La convocatoria está cancelada. Solicita la tarjeta de la nueva convocatoria."
            }
            reject_unknown(conn,"student",401,reasons.get(c[4],"La convocatoria no admite accesos. Consulta al profesorado."))
        if body.username.split("-")[0]!=f"SIM{cid}":
            reject_unknown(conn,"student",401,"El usuario no corresponde a esta convocatoria. Usa los datos de una misma tarjeta.")
        if body.username!=f"SIM{cid}-{pos:02d}" or not 1<=pos<=2147483647:
            reject_unknown(conn,"student",401,"El usuario no existe en esta convocatoria. Revisa el número de plaza.")
        p=conn.execute("""SELECT password_hash,locked,effective_deadline,submitted_at,started_at,
            custom_duration_minutes,extra_time_seconds,paused_at,resume_remaining_seconds,absent,login_failures,login_blocked_until FROM participants
            WHERE convocation_id=%s AND position=%s FOR UPDATE""",(cid,pos)).fetchone()
        if not p:
            reject_unknown(conn,"student",401,"El usuario no existe en esta convocatoria. Revisa el número de plaza.")
        guard_now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
        if p[11] and p[11]>guard_now:
            raise HTTPException(429,"Demasiados intentos")
        if not hmac.compare_digest(p[0],digest(body.password)):
            count=1 if p[11] else p[10]+1
            conn.execute("UPDATE participants SET login_failures=%s,login_blocked_until=%s WHERE convocation_id=%s AND position=%s",
                         (count,guard_now+timedelta(minutes=1) if count>=10 else None,cid,pos))
            conn.commit()
            raise HTTPException(401,"La contraseña de la tarjeta es incorrecta. Revisa las mayúsculas y usa la última tarjeta entregada.")
        if p[3] is not None:
            raise HTTPException(401,"Ya has entregado esta prueba. No se puede iniciar de nuevo.")
        if p[1]:
            raise HTTPException(401,"Tu acceso está bloqueado. Avisa al profesorado.")
        if p[9]:
            raise HTTPException(409,"Ausencia registrada; consulte al aplicador")
        if p[7] is not None:
            raise HTTPException(409,"Intento suspendido por el aplicador")
        now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
        # The second part of a diagnostic day cannot overlap the first.
        # Lock both convocations in a consistent order through the series' first-part row.
        if p[4] is None:
            previous=conn.execute("""SELECT prior.id,d.minimum_break_minutes
                FROM convocations current_c JOIN evaluation_campaigns e ON e.id=current_c.campaign_id
                JOIN diagnostic_series d ON d.id=e.series_id
                JOIN evaluation_campaigns first_e ON first_e.series_id=e.series_id AND first_e.subject_id=e.subject_id
                    AND first_e.day_number=e.day_number AND first_e.part_number=1
                JOIN convocations prior ON prior.campaign_id=first_e.id AND prior.group_id=current_c.group_id
                WHERE current_c.id=%s AND e.part_number=2 FOR UPDATE OF prior""",(cid,)).fetchone()
            if previous:
                prior=conn.execute("""SELECT p.started_at,p.submitted_at,p.absent,c.status
                    FROM participants current_p JOIN participants p ON p.roster_pseudonym=current_p.roster_pseudonym
                    JOIN convocations c ON c.id=p.convocation_id
                    WHERE current_p.convocation_id=%s AND current_p.position=%s AND p.convocation_id=%s""",(cid,pos,previous[0])).fetchone()
                if not prior:
                    raise HTTPException(409,"La primera parte no está preparada para este participante")
                if prior[0] is not None and prior[1] is None:
                    raise HTTPException(409,"Finalice la primera parte antes de iniciar la segunda")
                if prior[0] is None and prior[3]!="closed":
                    raise HTTPException(409,"La primera parte debe cerrarse para participantes sin acceso")
                # Break duration is informational only; it never delays authentication.
        if p[4] is None and c[1] is not None:
            permission=conn.execute("""SELECT id FROM late_admissions WHERE convocation_id=%s AND position=%s
                AND consumed_at IS NULL AND revoked_at IS NULL FOR UPDATE""",(cid,pos)).fetchone()
            if not c[0] or not permission:
                raise HTTPException(401,"La admisión está cerrada. Solicita al profesorado que revise tu acceso.")
            conn.execute("UPDATE late_admissions SET consumed_at=%s WHERE id=%s",(now,permission[0]))
        from timing import effective_duration_seconds
        if p[8] is not None:
            due=now+timedelta(seconds=p[8])
            conn.execute("UPDATE attempt_interruptions SET reconnected_at=%s,new_deadline=%s WHERE id=(SELECT id FROM attempt_interruptions WHERE convocation_id=%s AND position=%s AND resumed_at IS NOT NULL AND reconnected_at IS NULL ORDER BY id DESC LIMIT 1)",(now,due,cid,pos))
        elif c[0] and p[4] is None:
            due=now+timedelta(seconds=effective_duration_seconds(c[3],p[5],p[6]))
        else:
            due=p[2] or c[2]+timedelta(minutes=c[3])
        if due<=now:
            raise HTTPException(401,"Se ha agotado el tiempo de tu prueba. Consulta al profesorado.")
        conn.execute("UPDATE participants SET started_at=COALESCE(started_at,%s),last_seen=%s,effective_deadline=%s,resume_remaining_seconds=NULL,login_failures=0,login_blocked_until=NULL WHERE convocation_id=%s AND position=%s",(now,now,due,cid,pos))
        conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s AND position=%s",(cid,pos))
        conn.execute("INSERT INTO student_sessions(token_hash,convocation_id,position,expires_at) VALUES (%s,%s,%s,%s)",(digest(token),cid,pos,due))
    response.set_cookie(COOKIE,token,httponly=True,secure=True,samesite="strict",path="/api/student",expires=due.astimezone(timezone.utc))
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":True}

@router.get("/me")
def me(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if not token or len(token)>128: raise HTTPException(401,"Sesión requerida")
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT s.convocation_id,s.position,s.expires_at,c.title,c.part,c.purpose,c.individual_start,c.visual_template,(SELECT name FROM institution WHERE id=1) AS center_name,COALESCE(p.custom_duration_minutes,c.duration_minutes)+p.extra_time_seconds/60.0 AS duration_minutes FROM student_sessions s JOIN convocations c ON c.id=s.convocation_id JOIN participants p ON p.convocation_id=s.convocation_id AND p.position=s.position WHERE s.token_hash=%s AND s.expires_at>now() AND c.status='open' AND p.paused_at IS NULL AND NOT p.locked",(digest(token),)).fetchone()
    if not row: raise HTTPException(401,"Sesión no disponible")
    response.headers["Cache-Control"]="no-store"
    return row

@router.post("/logout")
def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if token and len(token)<=128:
        with psycopg.connect() as conn:
            conn.execute("DELETE FROM student_sessions WHERE token_hash=%s",(digest(token),))
    response.delete_cookie(COOKIE,path="/api/student",secure=True,httponly=True,samesite="strict")
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":False}


def active_attempt(conn,request):
    token=request.cookies.get(COOKIE)
    if not token or len(token)>128: raise HTTPException(401,"Sesión requerida")
    # Lock the convocation first, matching login and close operations.
    session=conn.execute("SELECT convocation_id,position FROM student_sessions WHERE token_hash=%s",(digest(token),)).fetchone()
    if not session: raise HTTPException(401,"Sesión no disponible")
    cid,pos=session
    c=conn.execute("SELECT exam_version_id FROM convocations WHERE id=%s AND status='open' FOR UPDATE",(cid,)).fetchone()
    if not c: raise HTTPException(401,"Prueba no disponible")
    if not conn.execute("SELECT 1 FROM student_sessions WHERE token_hash=%s AND expires_at>clock_timestamp()",(digest(token),)).fetchone():
        raise HTTPException(401,"Sesión no disponible")
    p=conn.execute("SELECT p.submitted_at,(p.locked OR p.paused_at IS NOT NULL),COALESCE(p.effective_deadline,c.opened_at+c.duration_minutes*interval '1 minute')>clock_timestamp() FROM participants p JOIN convocations c ON c.id=p.convocation_id WHERE p.convocation_id=%s AND p.position=%s FOR UPDATE OF p",(cid,pos)).fetchone()
    if not p or p[1] or not p[2]: raise HTTPException(401,"Participante no disponible")
    conn.execute("UPDATE participants SET last_seen=now() WHERE convocation_id=%s AND position=%s",(cid,pos))
    content=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(c[0],)).fetchone()[0]
    return cid,pos,p[0],content

class Answer(BaseModel):
    gaps:list[str]|None=Field(default=None,max_length=8)
    choices:list[int]|None=Field(default=None,max_length=8)
    choice:int|None=Field(default=None,ge=0)
    review:bool=False
    text:str|None=Field(default=None,max_length=8000)

def public_stimulus(stimulus):
    # Apply the same explicit projection to general and unit stimuli.
    return {"type":"text","text":stimulus["text"],"geometries":[{k:g[k] for k in ("title","kind","a","b","c","unit","show_dimensions","alt")} for g in stimulus.get("geometries",[])],"expressions":[{k:e[k] for k in ("kind","a","b")} for e in stimulus.get("expressions",[])],"charts":[{k:c[k] for k in ("title","kind","unit","labels","values")} for c in stimulus.get("charts",[])],"tables":[{"caption":t["caption"],"headers":t["headers"],"rows":t["rows"]} for t in stimulus.get("tables",[])],"images":[{"id":i["id"],"alt":i["alt"]} for i in stimulus.get("images",[])]}

@router.get("/exam")
def exam(request:Request,response:Response):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        answers=conn.execute("SELECT question_id,choice,review,answer_text,choices FROM student_answers WHERE convocation_id=%s AND position=%s",(cid,pos)).fetchall()
        # Explicit allowlist: never send answer keys, scores or teacher metadata.
        questions=[{"id":q["id"],"type":q["type"],"prompt":q["prompt"],"options":q.get("options",[])} for q in content["questions"]]
        for public,source in zip(questions,content["questions"]):
            if source["type"] in ("single_choice","multiple_choice") and source.get("option_images"):
                public["option_images"]=[{"id":i["id"],"alt":i["alt"]} if i is not None else None for i in source["option_images"]]
            if source["type"]=="hotspot":
                public["image_id"]=source["image_id"]
                public["image_alt"]=source["image_alt"]
                public["zones"]=[{k:z[k] for k in ("label","x","y","width","height")} for z in source["zones"]]
            if source["type"]=="table_fill":
                public["table_headers"]=source["table_headers"]
                public["table_rows"]=[[{"text":c["text"],"editable":bool(c["answers"]) or c["numeric_value"] is not None,"numeric":c["numeric_value"] is not None} for c in r] for r in source["table_rows"]]
                public["gap_count"]=sum(c["editable"] for r in public["table_rows"] for c in r)
            if source["type"]=="cloze":public["gap_count"]=len(source["gaps"])
            if source["type"]=="matching":public["left_items"]=source["left_items"]
        if content.get("schema_version")==2:
            for public,source in zip(questions,content["questions"]):
                public["unit_id"]=source["unit_id"]
                public["stimulus_text"]=source.get("stimulus_text","")
        units=[{"id":u["id"],"title":u["title"],"stimulus":public_stimulus(u["stimulus"]),"question_ids":u["question_ids"]} for u in content.get("units",[])]

        for public,source in zip(units,content.get("units",[])):
            lp=source.get("listening")
            if lp:
                public["listening"]={k:lp[k] for k in ("mode","repetitions","reading_seconds","pause_seconds")}
                if lp["mode"]=="individual":public["listening"]["media_ids"]=lp["media_ids"]
        policy=content.get("evaluation",{})
        stored_presentation=policy.get("profile_snapshot",{}).get("presentation",{})
        presentation={key:stored_presentation.get(key,default) if stored_presentation.get(key,default) in allowed else default
            for key,default,allowed in (("layout","columns",("columns","stacked")),("density","comfortable",("comfortable","compact")),("palette","neutral",("neutral","blue","high_contrast")))}

        timer={"show_timer":policy.get("show_timer",True),"show_progress":policy.get("show_progress",True),"warning_minutes":policy.get("warning_minutes",[10,5,1])}
        listening=content.get("listening")
        public_listening=None
        if listening:
            public_listening={k:listening[k] for k in ("mode","repetitions","reading_seconds","pause_seconds")}
            if listening["mode"]=="individual":public_listening["media_ids"]=listening["media_ids"]
        cloze_ids={q["id"] for q in content["questions"] if q["type"] in ("cloze","table_fill")}
        public_answers={q:{"choice":a,"review":r,**({"gaps":json.loads(t)} if q in cloze_ids and t is not None else {"text":t} if t is not None else {}),**({"choices":cs} if cs is not None else {})} for q,a,r,t,cs in answers}
        return {"units":units,"listening":public_listening,"timer":timer,"presentation":presentation,"stimulus":public_stimulus(content["stimulus"]),"questions":questions,"answers":public_answers,"submitted":submitted is not None,"server_now":datetime.now(timezone.utc)}

@router.put("/answers/{question_id}")
def save_answer(question_id:str,body:Answer,request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        if submitted: raise HTTPException(409,"Prueba entregada")
        q=next((q for q in content["questions"] if q["id"]==question_id),None)
        if not q: raise HTTPException(422,"Pregunta no válida")
        if q["type"] not in ("cloze","table_fill") and body.gaps is not None:raise HTTPException(422,"Huecos incompatibles")
        if q["type"] not in ("multiple_choice","matching","ordering") and body.choices is not None:raise HTTPException(422,"Selección múltiple incompatible")
        if q["type"]=="numeric":
            if body.choice is not None:raise HTTPException(422,"Respuesta numérica requerida")
            if body.text is not None and body.text.strip():
                try:parse_number(body.text)
                except ValueError as exc:raise HTTPException(422,str(exc)) from exc
            else:body.text=None
        elif q["type"]=="table_fill":
            cells=[c for r in q["table_rows"] for c in r if c["answers"] or c["numeric_value"] is not None]
            if body.choice is not None or body.text is not None or body.choices is not None or (body.gaps is not None and (len(body.gaps)!=len(cells) or any(len(v)>200 for v in body.gaps))):raise HTTPException(422,"Respuesta de tabla no válida")
            if body.gaps:
                for v,c in zip(body.gaps,cells):
                    if v.strip() and c["numeric_value"] is not None:
                        try:parse_number(v)
                        except ValueError as exc:raise HTTPException(422,str(exc)) from exc
            body.text=json.dumps(body.gaps,ensure_ascii=False) if body.gaps and any(v.strip() for v in body.gaps) else None
        elif q["type"]=="cloze":
            if body.choice is not None or body.text is not None or body.choices is not None or (body.gaps is not None and (len(body.gaps)!=len(q["gaps"]) or any(len(v)>200 for v in body.gaps))):raise HTTPException(422,"Respuesta de huecos no válida")
            body.text=json.dumps(body.gaps,ensure_ascii=False) if body.gaps and any(v.strip() for v in body.gaps) else None
        elif q["type"]=="ordering":
            if body.choice is not None or body.text is not None:raise HTTPException(422,"Ordenación no válida")
            if body.choices is not None:
                n=len(q["options"])
                assigned=[v for v in body.choices if v!=-1]
                if len(body.choices)!=n or any(v< -1 or v>=n for v in body.choices) or len(set(assigned))!=len(assigned):raise HTTPException(422,"Secuencia no válida")
        elif q["type"]=="matching":
            if body.choice is not None or body.text is not None:raise HTTPException(422,"Emparejamiento no válido")
            if body.choices is not None:
                n=len(q["left_items"])
                assigned=[v for v in body.choices if v!=-1]
                if len(body.choices)!=n or any(v< -1 or v>=len(q["options"]) for v in body.choices) or len(set(assigned))!=len(assigned):raise HTTPException(422,"Correspondencias no válidas")
        elif q["type"]=="multiple_choice":
            if body.choice is not None or body.text is not None or (body.choices is not None and (len(set(body.choices))!=len(body.choices) or any(i<0 or i>=len(q["options"]) for i in body.choices))):raise HTTPException(422,"Selección múltiple no válida")
        elif q["type"] in ("single_choice","true_false","hotspot"):
            if body.text is not None or (body.choice is not None and body.choice>=len(q["options"])): raise HTTPException(422,"Respuesta no válida")
        elif q["type"] in ("open_text","short_text"):
            if body.choice is not None: raise HTTPException(422,"Respuesta textual requerida")
        else: raise HTTPException(422,"Tipo de pregunta no disponible")
        conn.execute("INSERT INTO student_answers(convocation_id,position,question_id,choice,review,answer_text,choices) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(convocation_id,position,question_id) DO UPDATE SET choice=excluded.choice,review=excluded.review,answer_text=excluded.answer_text,choices=excluded.choices,updated_at=now()",(cid,pos,question_id,body.choice,body.review,body.text,(body.choices if any(v>=0 for v in body.choices) else None) if q["type"] in ("matching","ordering") and body.choices else sorted(body.choices) if body.choices else None))
    return {"saved":True}

@router.post("/submit")
def submit(request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,_=active_attempt(conn,request)
        if not submitted:
            conn.execute("UPDATE participants SET submitted_at=now(),finish_reason='voluntary' WHERE convocation_id=%s AND position=%s",(cid,pos))
    return {"submitted":True}


@router.post("/heartbeat")
def heartbeat(request:Request,response:Response):
    with psycopg.connect() as conn:
        cid,pos,submitted,_=active_attempt(conn,request)
        if submitted is not None:raise HTTPException(409,"Prueba entregada")
        expires,duration,now=conn.execute("""SELECT s.expires_at,
            COALESCE(p.custom_duration_minutes,c.duration_minutes)+p.extra_time_seconds/60.0,
            clock_timestamp() FROM student_sessions s JOIN participants p
            ON p.convocation_id=s.convocation_id AND p.position=s.position
            JOIN convocations c ON c.id=s.convocation_id
            WHERE s.token_hash=%s AND s.convocation_id=%s AND s.position=%s""",
            (digest(request.cookies[COOKIE]),cid,pos)).fetchone()
    response.set_cookie(COOKIE,request.cookies[COOKIE],httponly=True,secure=True,samesite="strict",path="/api/student",expires=expires.astimezone(timezone.utc))
    response.headers["Cache-Control"]="no-store"
    return {"ok":True,"server_now":now,"expires_at":expires,"duration_minutes":float(duration)}

from listening import scope_state,authorize_play

@router.get("/listening/status")
def listening_status(request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        policy=content.get("listening") or {}
        if submitted or policy.get("mode")!="individual":raise HTTPException(404,"Audio no disponible")
        return scope_state(conn,cid,pos,policy)

@router.post("/listening/{mid}/content")
def listening_audio(mid:int,request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        policy=content.get("listening") or {}
        if submitted or policy.get("mode")!="individual":raise HTTPException(404,"Audio no disponible")
        return authorize_play(conn,cid,pos,mid,policy)

@router.get("/images/{mid}/content")
def stimulus_image(mid:int,request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        allowed={i["id"] for i in content["stimulus"].get("images",[])}|{q["image_id"] for q in content["questions"] if q["type"]=="hotspot"}
        allowed.update(i["id"] for u in content.get("units",[]) for i in u["stimulus"].get("images",[]))
        allowed.update(i["id"] for q in content["questions"] if q["type"] in ("single_choice","multiple_choice") for i in q.get("option_images",[]) if i is not None)
        if submitted or mid not in allowed:
            raise HTTPException(404,"Imagen no disponible")
        row=conn.execute("SELECT mime_type,payload FROM bank_media WHERE id=%s AND mime_type IN ('image/png','image/jpeg')",(mid,)).fetchone()
        if not row:raise HTTPException(404,"Imagen no disponible")
    return Response(content=bytes(row[1]),media_type=row[0],headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":"inline"})

def unit_listening_policy(content,uid,mode):
    policy=next((u.get("listening") for u in content.get("units",[]) if u["id"]==uid),None)
    if not policy or policy["mode"]!=mode:raise HTTPException(404,"Audio de unidad no disponible")
    return policy

@router.get("/units/{uid}/listening/status")
def unit_audio_status(uid:str,request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        if submitted:raise HTTPException(404,"Audio no disponible")
        return scope_state(conn,cid,pos,unit_listening_policy(content,uid,"individual"),uid)

@router.post("/units/{uid}/listening/{mid}/content")
def unit_audio_content(uid:str,mid:int,request:Request):
    with psycopg.connect() as conn:
        cid,pos,submitted,content=active_attempt(conn,request)
        if submitted:raise HTTPException(404,"Audio no disponible")
        return authorize_play(conn,cid,pos,mid,unit_listening_policy(content,uid,"individual"),unit_id=uid)
