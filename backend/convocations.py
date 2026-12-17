from datetime import datetime,timedelta
from typing import Literal
from timing import effective_duration_seconds,can_extend
import secrets
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from security import digest
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field,field_validator
from teachers import require_roles, owned_draft, recheck_teacher_write

router=APIRouter(prefix="/api/teacher/convocations")
manager=require_roles("manager")
reader=require_roles("manager","applicator")

class ConvocationInput(BaseModel):
    group_id:int=Field(gt=0)
    subject_id:int=Field(gt=0)
    title:str=Field(min_length=1,max_length=160)
    part:str=Field(min_length=1,max_length=80)
    scheduled_at:datetime
    duration_minutes:int=Field(default=60,ge=5,le=240)
    purpose:Literal["technical","simulation"]="technical"
    @field_validator("scheduled_at")
    @classmethod
    def timezone_required(cls,v):
        if v.utcoffset() is None: raise ValueError("Fecha con zona horaria obligatoria")
        return v
    @field_validator("title","part")
    @classmethod
    def nonempty(cls,v):
        if not v.strip(): raise ValueError("Campo obligatorio")
        return v.strip()

def check_catalog(conn,body):
    if not conn.execute("SELECT 1 FROM training_groups g JOIN academic_years y ON y.id=g.year_id WHERE g.id=%s AND y.active",(body.group_id,)).fetchone():
        raise HTTPException(422,"Grupo del curso activo obligatorio")
    if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():
        raise HTTPException(422,"Materia activa obligatoria")

@router.get("/catalog")
def catalog(response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"groups":conn.execute("SELECT g.id,g.name,g.capacity,g.grade_code,y.start_year FROM training_groups g JOIN academic_years y ON y.id=g.year_id WHERE y.active ORDER BY g.name").fetchall(),"subjects":conn.execute("SELECT id,code,name,language FROM subjects WHERE active ORDER BY id").fetchall(),"defaults":conn.execute("SELECT default_duration_minutes,default_visual_template FROM institution WHERE id=1").fetchone()}

@router.get("")
def list_convocations(response:Response,assigned_only:bool=False,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        # Managers see their own drafts; applicators see assigned convocations.
        return {"convocations":conn.execute("SELECT c.*,e.series_id,e.day_number,e.part_number,(SELECT count(*) FROM participants pa WHERE pa.convocation_id=c.id) AS card_count,(SELECT count(*) FROM diagnostic_seats ds WHERE ds.convocation_id=c.id) AS seat_count,g.name AS group_name,s.name AS subject_name,y.start_year AS academic_start_year,g.grade_code FROM convocations c LEFT JOIN evaluation_campaigns e ON e.id=c.campaign_id JOIN training_groups g ON g.id=c.group_id JOIN academic_years y ON y.id=g.year_id JOIN subjects s ON s.id=c.subject_id WHERE (%s AND c.created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s)) ORDER BY c.scheduled_at DESC,c.id DESC",("manager" in user["roles"] and not assigned_only,user["id"],"applicator" in user["roles"],user["id"])).fetchall()}

@router.post("",status_code=201)
def create(body:ConvocationInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        check_catalog(conn,body)
        row=conn.execute("INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,duration_minutes,purpose,visual_template) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,(SELECT default_visual_template FROM institution WHERE id=1)) RETURNING id",(body.group_id,body.subject_id,user["id"],body.title,body.part,body.scheduled_at,body.duration_minutes,body.purpose)).fetchone()
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_created:{row[0]}:teacher:{user['id']}",))
    return {"id":row[0],"status":"draft"}

@router.put("/{convocation_id}")
def edit(convocation_id:int,body:ConvocationInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        owned_draft(conn,convocation_id,user)
        if conn.execute("SELECT campaign_id FROM convocations WHERE id=%s",(convocation_id,)).fetchone()[0] is not None:
            raise HTTPException(409,"La convocatoria pertenece a una campaña con condiciones comunes")
        check_catalog(conn,body)
        row=conn.execute("UPDATE convocations SET exam_version_id=NULL,group_id=%s,subject_id=%s,title=%s,part=%s,scheduled_at=%s,duration_minutes=%s,purpose=%s WHERE id=%s AND created_by=%s AND status='draft' AND NOT EXISTS (SELECT 1 FROM participants p WHERE p.convocation_id=convocations.id) RETURNING id",(body.group_id,body.subject_id,body.title,body.part,body.scheduled_at,body.duration_minutes,body.purpose,convocation_id,user["id"])).fetchone()
        if not row: raise HTTPException(404,"Borrador no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_updated:{convocation_id}:teacher:{user['id']}",))
    return {"ok":True}

@router.post("/{convocation_id}/cancel")
def cancel(convocation_id:int,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("UPDATE convocations SET status='cancelled' WHERE id=%s AND created_by=%s AND status='draft' RETURNING id",(convocation_id,user["id"])).fetchone()
        if not row: raise HTTPException(404,"Borrador no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_cancelled:{convocation_id}:teacher:{user['id']}",))
    return {"ok":True}


class VisualTemplateInput(BaseModel):
    visual_template:Literal["classic","modern"]

@router.put("/{cid}/visual-template")
def set_visual_template(cid:int,body:VisualTemplateInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        owned_draft(conn,cid,user)
        conn.execute("UPDATE convocations SET visual_template=%s WHERE id=%s",(body.visual_template,cid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_visual_template:{cid}:{body.visual_template}:teacher:{user['id']}",))
    return {"ok":True,"visual_template":body.visual_template}


class Assignment(BaseModel):
    teacher_ids:list[int]=Field(max_length=20)
class Generate(BaseModel):
    mode:Literal["single","pair","standalone"]="single"
    count:int=Field(ge=1,le=2147483647)
class Distributed(BaseModel):
    distributed:bool


def accessible(conn,cid,user):
    row=conn.execute("SELECT id FROM convocations c WHERE id=%s AND status='draft' AND ((%s AND created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE",(cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
    if not row: raise HTTPException(404,"Convocatoria no disponible")

@router.get("/applicators")
def applicators(user=Depends(manager)):
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"teachers":conn.execute("SELECT id,idea_id FROM teachers WHERE enabled AND password_hash IS NOT NULL AND 'applicator'=ANY(roles) ORDER BY idea_id").fetchall()}

@router.put("/{cid}/applicators")
def assign(cid:int,body:Assignment,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        owned_draft(conn,cid,user)
        ids=sorted(set(body.teacher_ids))
        for tid in ids:
            if not conn.execute("SELECT 1 FROM teachers WHERE id=%s AND enabled AND password_hash IS NOT NULL AND 'applicator'=ANY(roles)",(tid,)).fetchone():
                raise HTTPException(422,"Aplicador no disponible")
        conn.execute("DELETE FROM convocation_applicators WHERE convocation_id=%s",(cid,))
        for tid in ids:
            conn.execute("INSERT INTO convocation_applicators VALUES (%s,%s)",(cid,tid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"applicators_assigned:{cid}:teacher:{user['id']}",))
    return {"ok":True}

@router.get("/{cid}/participants")
def participants(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        accessible(conn,cid,user)
        rows=conn.execute("SELECT p.position,p.distributed,p.custom_duration_minutes,COALESCE(p.custom_duration_minutes,c.duration_minutes) FROM participants p JOIN convocations c ON c.id=p.convocation_id WHERE p.convocation_id=%s ORDER BY p.position",(cid,)).fetchall()
        assigned=conn.execute("SELECT teacher_id FROM convocation_applicators WHERE convocation_id=%s ORDER BY teacher_id",(cid,)).fetchall()
        base=conn.execute("SELECT duration_minutes FROM convocations WHERE id=%s",(cid,)).fetchone()[0]
    return {"base_duration_minutes":base,"participants":[{"position":p,"username":f"SIM{cid}-{p:02d}","distributed":d,"custom_duration_minutes":custom,"assigned_minutes":assigned_minutes} for p,d,custom,assigned_minutes in rows],"applicator_ids":[x[0] for x in assigned]}

def _day_pair(conn,cid):
    return conn.execute("""SELECT other.id, oe.part_number, other.status, other.created_by, other.purpose
        FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id
        JOIN evaluation_campaigns oe ON oe.series_id=e.series_id AND oe.day_number=e.day_number
            AND oe.subject_id=e.subject_id
        JOIN convocations other ON other.campaign_id=oe.id AND other.group_id=c.group_id
        WHERE c.id=%s ORDER BY oe.part_number""",(cid,)).fetchall()

def _check_second(conn,cid):
    pair=_day_pair(conn,cid)
    if not any(row[0]==cid and row[1]==2 for row in pair):return
    if len(pair)!=2 or pair[0][1]!=1:
        raise HTTPException(409,"Falta la primera parte de esta jornada. Consulta al gestor.")
    first=pair[0][0]
    state=conn.execute("SELECT status FROM convocations WHERE id=%s FOR SHARE",(first,)).fetchone()[0]
    if state=="cancelled":
        raise HTTPException(409,f"La parte 1 (SIM-{first}) está cancelada. Revisa la serie.")
    if conn.execute("""SELECT 1 FROM participants p WHERE p.convocation_id=%s AND NOT EXISTS
        (SELECT 1 FROM participants prior WHERE prior.convocation_id=%s
         AND prior.roster_pseudonym=p.roster_pseudonym) LIMIT 1""",(cid,first)).fetchone():
        raise HTTPException(409,f"Faltan tarjetas de la parte 1 (SIM-{first}). Prepara las plazas pendientes antes de abrir la parte 2.")
    if state=="draft":
        raise HTTPException(409,f"Abre primero la parte 1 (SIM-{first}). La parte 2 sigue en borrador.")

def _write_cards(conn,cid,body,user,pdf):
    capacity,ordinary,administrative,exceptional=conn.execute("""SELECT g.capacity,i.ordinary_capacity,i.administrative_capacity,g.exceptional_authorized
        FROM convocations c JOIN training_groups g ON g.id=c.group_id CROSS JOIN institution i
        WHERE c.id=%s AND i.id=1 FOR SHARE OF g,i""",(cid,)).fetchone()
    from timing import authorize_capacity
    try:authorize_capacity(body.count,capacity,exceptional_authorized=exceptional,ordinary=ordinary,administrative=administrative)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    if body.count>1000:raise HTTPException(422,"Máximo técnico de 1000 tarjetas por generación")
    series=conn.execute("""SELECT e.series_id,c.group_id FROM convocations c
        JOIN evaluation_campaigns e ON e.id=c.campaign_id WHERE c.id=%s AND e.series_id IS NOT NULL""",(cid,)).fetchone()
    roster={}
    if series:
        sid,gid=series
        conn.execute("SELECT id FROM diagnostic_series WHERE id=%s FOR UPDATE",(sid,))
        roster=dict(conn.execute("SELECT position,pseudonym FROM diagnostic_seats WHERE convocation_id=%s ORDER BY position",(cid,)).fetchall())
        if roster and len(roster)!=body.count:
            raise HTTPException(409,"El número de tarjetas debe coincidir con las plazas asignadas a esta convocatoria")
        if not roster:
            for pos in range(1,body.count+1):
                pseudonym=secrets.token_hex(16)
                conn.execute("INSERT INTO diagnostic_roster(series_id,group_id,position,pseudonym) VALUES (%s,%s,%s,%s)",(sid,gid,pos,pseudonym))
                roster[pos]=pseudonym
    existing=conn.execute("SELECT position,distributed,custom_duration_minutes FROM participants WHERE convocation_id=%s ORDER BY position",(cid,)).fetchall()
    if any(p[1] for p in existing):
        raise HTTPException(409,"No se pueden regenerar credenciales repartidas")
    if existing and len(existing)!=body.count:
        if any(p[2] is not None for p in existing) or conn.execute("SELECT 1 FROM participant_time_changes WHERE convocation_id=%s",(cid,)).fetchone():
            raise HTTPException(409,"No cambie el número de participantes con adaptaciones o historial")
        conn.execute("DELETE FROM participants WHERE convocation_id=%s",(cid,))
        existing=[]
    center,subject,group,part,base=conn.execute("""SELECT i.name,s.name,g.name,c.part,c.duration_minutes
        FROM convocations c JOIN subjects s ON s.id=c.subject_id
        JOIN training_groups g ON g.id=c.group_id CROSS JOIN institution i
        WHERE c.id=%s AND i.id=1""",(cid,)).fetchone()
    durations={p[0]:p[2] for p in existing}
    from reportlab.pdfbase.pdfmetrics import stringWidth
    def fitted(x,y,value,size=10,font="Helvetica"):
        value=str(value).replace("\n"," ").replace("\r"," ")
        while stringWidth(value,font,size)>230 and len(value)>1:
            value=value[:-1]
        pdf.setFont(font,size)
        pdf.drawString(x,y,value)
    for index,p in enumerate(roster or range(1,body.count+1)):
        password=secrets.token_urlsafe(16)
        conn.execute("""INSERT INTO participants(convocation_id,position,password_hash,roster_pseudonym) VALUES (%s,%s,%s,%s)
            ON CONFLICT(convocation_id,position) DO UPDATE SET password_hash=excluded.password_hash,roster_pseudonym=excluded.roster_pseudonym""",(cid,p,digest(password),roster.get(p)))
        k=index%8
        x=35+(k%2)*265
        y=640-(k//2)*180
        pdf.rect(x,y,250,155)
        fitted(x+10,y+137,center or "Centro pendiente de configurar",11,"Helvetica-Bold")
        fitted(x+10,y+122,"PPDDAND-SIMU | Simulador no oficial",10,"Helvetica-Bold")
        fitted(x+10,y+107,f"{subject} | {part}")
        fitted(x+10,y+92,f"Grupo: {group} | Convocatoria: SIM-{cid}")
        fitted(x+10,y+77,f"Usuario: SIM{cid}-{p:02d}",11)
        fitted(x+10,y+61,f"Clave: {password}",11)
        fitted(x+10,y+44,f"Duración asignada: {durations.get(p) or base} minutos",10,"Helvetica-Bold")
        fitted(x+10,y+28,"Válida solo para esta convocatoria.",9)
        fitted(x+10,y+14,"No usar credenciales reales de Séneca.",9)
        if k==7: pdf.showPage()
    if body.count%8:pdf.showPage()
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"credentials_generated:{cid}:teacher:{user['id']}",))

def _practice_copy(conn,cid,user):
    owned_draft(conn,cid,user)
    row=conn.execute("""INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,
        duration_minutes,purpose,visual_template,exam_version_id,individual_start)
        SELECT c.group_id,c.subject_id,c.created_by,left('Ensayo independiente · '||c.title,160),
        c.part,c.scheduled_at,c.duration_minutes,'technical',c.visual_template,c.exam_version_id,c.individual_start
        FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id
        JOIN training_groups g ON g.id=c.group_id JOIN academic_years y ON y.id=g.year_id
        WHERE c.id=%s AND c.purpose='technical' AND e.series_id IS NOT NULL AND y.active
        AND c.exam_version_id IS NOT NULL RETURNING id""",(cid,)).fetchone()
    if not row:raise HTTPException(409,"Solo puedes copiar una parte de un ensayo técnico del curso activo.")
    target=row[0]
    conn.execute("""INSERT INTO convocation_applicators(convocation_id,teacher_id)
        SELECT %s,a.teacher_id FROM convocation_applicators a JOIN teachers t ON t.id=a.teacher_id
        WHERE a.convocation_id=%s AND t.enabled AND t.password_hash IS NOT NULL AND 'applicator'=ANY(t.roles)""",(target,cid))
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"practice_copy:{cid}:{target}:teacher:{user['id']}",))
    return target

@router.post("/{cid}/credentials")
def credentials(cid:int,body:Generate,user=Depends(manager)):
    buffer=BytesIO()
    pdf=canvas.Canvas(buffer,pagesize=A4)
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if body.mode=="pair":
            pair=_day_pair(conn,cid)
            if [r[1] for r in pair]!=[1,2] or any(r[3]!=user["id"] for r in pair):
                raise HTTPException(409,"No hay dos partes de la misma jornada, grupo y materia disponibles.")
            targets=[]
            for target,_,_,_,_ in pair:
                state=conn.execute("SELECT status FROM convocations WHERE id=%s FOR UPDATE",(target,)).fetchone()[0]
                if state=="cancelled":raise HTTPException(409,"Hay una parte cancelada. Revisa la serie.")
                if conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s LIMIT 1",(target,)).fetchone():continue
                if state!="draft":raise HTTPException(409,"Solo se pueden preparar tarjetas en borrador.")
                targets.append(target)
            if not targets:raise HTTPException(409,"Ambas partes ya tienen tarjetas. Se conservan las claves anteriores.")
        elif body.mode=="standalone":
            targets=[_practice_copy(conn,cid,user)]
        else:
            targets=[cid]
        for target in targets:
            owned_draft(conn,target,user)
            _write_cards(conn,target,body,user,pdf)
        pdf.save()
    codes="-".join(str(n) for n in targets)
    return Response(buffer.getvalue(),media_type="application/pdf",headers={"Cache-Control":"no-store",
        "Content-Disposition":f'attachment; filename="SIM-{codes}-tarjetas.pdf"',
        "X-Card-Ids":",".join(map(str,targets))})

@router.get("/{cid}/distribution-sheet")
def distribution_sheet(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        accessible(conn,cid,user)
        center,subject,group,part,base=conn.execute("""SELECT i.name,s.name,g.name,c.part,c.duration_minutes
            FROM convocations c JOIN subjects s ON s.id=c.subject_id
            JOIN training_groups g ON g.id=c.group_id CROSS JOIN institution i
            WHERE c.id=%s AND i.id=1""",(cid,)).fetchone()
        rows=conn.execute("SELECT position,distributed,COALESCE(custom_duration_minutes,%s) FROM participants WHERE convocation_id=%s ORDER BY position",(base,cid)).fetchall()
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"distribution_sheet_downloaded:{cid}:teacher:{user['id']}",))
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from xml.sax.saxutils import escape
    buffer=BytesIO()
    styles=getSampleStyleSheet()
    story=[Paragraph(escape(center or "Centro pendiente de configurar"),styles["Heading1"]),
           Paragraph("PPDDAND-SIMU — Simulador no oficial",styles["Heading2"]),
           Paragraph(escape(f"{subject} | {part} | {group} | SIM-{cid}"),styles["Normal"]),
           Paragraph("Listado privado del aplicador. No contiene contraseñas ni diagnósticos.",styles["Normal"]),Spacer(1,12)]
    data=[["Participante","Tiempo","Condición","Repartida"]]+[[f"SIM{cid}-{p:02d}",f"{m} min","Personalizado" if m!=base else "Ordinario","Sí" if d else "Pendiente"] for p,d,m in rows]
    table=Table(data,repeatRows=1,colWidths=[155,75,115,90])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eeeeee")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold")]))
    story.append(table)
    SimpleDocTemplate(buffer,pagesize=A4).build(story)
    return Response(buffer.getvalue(),media_type="application/pdf",headers={"Cache-Control":"no-store","Content-Disposition":f'attachment; filename="SIM-{cid}-reparto.pdf"'})

class PlannedTime(BaseModel):
    positions:list[int]=Field(min_length=1,max_length=1000)
    custom_minutes:int|None=Field(default=None,ge=5,le=240)

class ExtendTime(BaseModel):
    positions:list[int]=Field(min_length=1,max_length=1000)
    extra_minutes:int=Field(ge=1,le=240)
    reason:str=Field(pattern="^(incident|authorized_adjustment)$")

def timing_audit(conn,cid,pos,user,previous,new,reason):
    conn.execute("INSERT INTO participant_time_changes(convocation_id,position,teacher_id,previous_seconds,new_seconds,reason) VALUES (%s,%s,%s,%s,%s,%s)",(cid,pos,user["id"],previous,new,reason))

@router.put("/{cid}/timing")
def plan_time(cid:int,body:PlannedTime,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        accessible(conn,cid,user)
        base=conn.execute("SELECT duration_minutes FROM convocations WHERE id=%s",(cid,)).fetchone()[0]
        try:new=effective_duration_seconds(base,body.custom_minutes)
        except ValueError as exc:raise HTTPException(422,str(exc)) from exc
        for pos in sorted(set(body.positions)):
            p=conn.execute("SELECT custom_duration_minutes,distributed FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE",(cid,pos)).fetchone()
            if not p:raise HTTPException(404,"Participante inexistente")
            previous=effective_duration_seconds(base,p[0])
            if p[0]==body.custom_minutes:continue
            if p[1]:raise HTTPException(409,"Retire la tarjeta repartida antes de cambiar el tiempo")
            conn.execute("UPDATE participants SET custom_duration_minutes=%s WHERE convocation_id=%s AND position=%s",(body.custom_minutes,cid,pos))
            timing_audit(conn,cid,pos,user,previous,new,"planned")
    return {"ok":True}

@router.post("/{cid}/timing/extend")
def extend_time(cid:int,body:ExtendTime,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        base,opened=conn.execute("SELECT duration_minutes,opened_at FROM convocations WHERE id=%s",(cid,)).fetchone()
        for pos in sorted(set(body.positions)):
            p=conn.execute("SELECT custom_duration_minutes,extra_time_seconds,effective_deadline,submitted_at,started_at,paused_at FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE",(cid,pos)).fetchone()
            if not p:raise HTTPException(404,"Participante inexistente")
            previous=effective_duration_seconds(base,p[0],p[1])
            current=p[2] or opened+timedelta(seconds=previous)
            now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
            if p[4] is None or p[5] is not None or not can_extend(now,current,p[3] is not None):raise HTTPException(409,"Intento no activo")
            extra=p[1]+body.extra_minutes*60
            try:new=effective_duration_seconds(base,p[0],extra)
            except ValueError as exc:raise HTTPException(422,str(exc)) from exc
            due=current+timedelta(seconds=body.extra_minutes*60)
            conn.execute("UPDATE participants SET extra_time_seconds=%s,effective_deadline=%s WHERE convocation_id=%s AND position=%s",(extra,due,cid,pos))
            conn.execute("UPDATE student_sessions SET expires_at=%s WHERE convocation_id=%s AND position=%s",(due,cid,pos))
            timing_audit(conn,cid,pos,user,previous,new,body.reason)
    return {"ok":True}

class DistributionBatch(Distributed):
    positions:list[int]=Field(min_length=1,max_length=1000)

@router.put("/{cid}/participants/distribution-batch")
def distribute_batch(cid:int,body:DistributionBatch,user=Depends(reader)):
    positions=sorted(set(body.positions))
    if len(positions)!=len(body.positions) or any(p<=0 for p in positions):
        raise HTTPException(422,"Posiciones duplicadas o no válidas")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        accessible(conn,cid,user)
        found=conn.execute("SELECT position FROM participants WHERE convocation_id=%s AND position=ANY(%s) FOR UPDATE",(cid,positions)).fetchall()
        if len(found)!=len(positions):
            raise HTTPException(404,"Uno o más participantes no existen en la convocatoria")
        changed=conn.execute("UPDATE participants SET distributed=%s WHERE convocation_id=%s AND position=ANY(%s) AND distributed IS DISTINCT FROM %s RETURNING position",(body.distributed,cid,positions,body.distributed)).fetchall()
        for (position,) in changed:
            conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"distribution_updated:{cid}:{position}:teacher:{user['id']}",))
    return {"ok":True,"requested":len(positions),"changed":len(changed)}

@router.put("/{cid}/participants/{position}/distributed")
def distribute(cid:int,position:int,body:Distributed,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        accessible(conn,cid,user)
        row=conn.execute("UPDATE participants SET distributed=%s WHERE convocation_id=%s AND position=%s RETURNING position",(body.distributed,cid,position)).fetchone()
        if not row: raise HTTPException(404,"Participante inexistente")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"distribution_updated:{cid}:{position}:teacher:{user['id']}",))
    return {"ok":True}


@router.post("/{cid}/open")
def open_convocation(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        accessible(conn,cid,user)
        row=conn.execute("SELECT exam_version_id,purpose FROM convocations WHERE id=%s",(cid,)).fetchone()
        if not row[0]: raise HTTPException(409,"Vincule un modelo de prueba")
        if row[1]=="simulation":
            from exams import publication_blockers
            model=conn.execute("SELECT content FROM exam_versions WHERE id=%s FOR UPDATE",(row[0],)).fetchone()
            status=conn.execute("SELECT status FROM exam_publication_events WHERE version_id=%s ORDER BY id DESC LIMIT 1",(row[0],)).fetchone()
            if not model or not status or status[0]!="published":
                raise HTTPException(409,"El simulacro educativo requiere un modelo publicado")
            blockers=publication_blockers(conn,model[0])
            if blockers:
                raise HTTPException(409,{"message":"El modelo ya no cumple los requisitos de publicación","blockers":blockers})
        if not conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s",(cid,)).fetchone():
            raise HTTPException(409,"Genere las credenciales")
        _check_second(conn,cid)
        if not conn.execute("SELECT 1 FROM convocation_applicators a JOIN teachers t ON t.id=a.teacher_id WHERE a.convocation_id=%s AND t.enabled AND t.password_hash IS NOT NULL AND 'applicator'=ANY(t.roles)",(cid,)).fetchone():
            raise HTTPException(409,"Asigne un aplicador activo")
        conn.execute("UPDATE convocations SET status='open',opened_at=now() WHERE id=%s",(cid,))
        conn.execute("""UPDATE participants p SET effective_deadline=CASE WHEN c.individual_start THEN NULL ELSE c.opened_at+ (COALESCE(p.custom_duration_minutes,c.duration_minutes)*60+p.extra_time_seconds)*interval '1 second' END FROM convocations c WHERE c.id=p.convocation_id AND c.id=%s""",(cid,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_opened:{cid}:teacher:{user['id']}",))
    return {"status":"open"}

@router.post("/{cid}/close")
def close_convocation(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT id,opened_at+duration_minutes*interval '1 minute' FROM convocations c WHERE id=%s AND status='open' AND ((%s AND created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE",(cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
        if not row: raise HTTPException(404,"Convocatoria abierta no disponible")
        closed_at=conn.execute("SELECT clock_timestamp()").fetchone()[0]
        if conn.execute("SELECT 1 FROM late_admissions WHERE convocation_id=%s AND consumed_at IS NULL AND revoked_at IS NULL",(cid,)).fetchone():raise HTTPException(409,"Resuelva las autorizaciones tardías pendientes antes del cierre")
        if conn.execute("""SELECT 1 FROM participants p JOIN convocations c ON c.id=p.convocation_id
            WHERE c.id=%s AND c.individual_start AND p.started_at IS NOT NULL AND p.submitted_at IS NULL
            AND p.effective_deadline>%s""",(cid,closed_at)).fetchone():raise HTTPException(409,"Hay intentos individuales con tiempo vigente")
        if conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s AND resume_remaining_seconds IS NOT NULL",(cid,)).fetchone():raise HTTPException(409,"Hay participantes pendientes de reconexión autorizada")
        if conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s AND paused_at IS NOT NULL AND submitted_at IS NULL",(cid,)).fetchone():raise HTTPException(409,"Resuelva las suspensiones antes del cierre")
        if conn.execute("""SELECT 1 FROM participants WHERE convocation_id=%s AND submitted_at IS NULL
            AND COALESCE(effective_deadline,%s)>%s AND (custom_duration_minutes IS NOT NULL OR extra_time_seconds>0)
            AND COALESCE(effective_deadline,%s)>%s""",(cid,row[1],closed_at,row[1],row[1])).fetchone():
            raise HTTPException(409,"Hay participantes con tiempo ampliado vigente; espere a su entrega o vencimiento")
        conn.execute("""UPDATE participants SET submitted_at=LEAST(%s,COALESCE(effective_deadline,%s)),
            finish_reason=CASE WHEN COALESCE(effective_deadline,%s)<=%s THEN 'timeout' ELSE 'teacher_close' END
            WHERE convocation_id=%s AND started_at IS NOT NULL AND submitted_at IS NULL""",
            (closed_at,row[1],row[1],closed_at,cid))
        conn.execute("UPDATE convocations SET status='closed',closed_at=%s,admission_closed_at=COALESCE(admission_closed_at,%s) WHERE id=%s",(closed_at,closed_at,cid))
        conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s",(cid,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_closed:{cid}:teacher:{user['id']}",))
    return {"status":"closed"}


def supervision_access(conn,cid,user):
    row=conn.execute("SELECT id,status FROM convocations c WHERE id=%s AND status IN ('open','closed') AND ((%s AND created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE",(cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
    if not row: raise HTTPException(404,"Convocatoria no disponible")
    return row[1]

@router.get("/{cid}/application-summary.pdf")
def application_summary(cid:int,user=Depends(reader)):
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from xml.sax.saxutils import escape
    from zoneinfo import ZoneInfo
    with psycopg.connect() as conn:
        if supervision_access(conn,cid,user)!="closed":
            raise HTTPException(409,"El acta final requiere una convocatoria cerrada")
        meta=conn.execute("""SELECT c.title,c.part,g.name,s.name,y.start_year,g.grade_code,
            c.opened_at,c.closed_at,c.duration_minutes,(SELECT name FROM institution WHERE id=1)
            FROM convocations c JOIN training_groups g ON g.id=c.group_id
            JOIN academic_years y ON y.id=g.year_id JOIN subjects s ON s.id=c.subject_id
            WHERE c.id=%s""",(cid,)).fetchone()
        counts=conn.execute("""SELECT count(*),count(*) FILTER(WHERE distributed),
            count(*) FILTER(WHERE started_at IS NOT NULL),count(*) FILTER(WHERE absent),
            count(*) FILTER(WHERE submitted_at IS NOT NULL),
            count(*) FILTER(WHERE submitted_at IS NOT NULL AND finish_reason='timeout'),
            count(*) FILTER(WHERE submitted_at IS NOT NULL AND finish_reason='teacher_close'),
            count(*) FILTER(WHERE submitted_at IS NOT NULL AND finish_reason IS DISTINCT FROM 'timeout' AND finish_reason IS DISTINCT FROM 'teacher_close'),
            count(*) FILTER(WHERE NOT absent AND started_at IS NULL),
            count(*) FILTER(WHERE custom_duration_minutes IS NOT NULL)
            FROM participants WHERE convocation_id=%s""",(cid,)).fetchone()
        incidents=conn.execute("""SELECT category,count(*),count(*) FILTER(WHERE resolved_at IS NOT NULL)
            FROM application_incidents WHERE convocation_id=%s GROUP BY category ORDER BY category""",(cid,)).fetchall()
        interruptions=conn.execute("SELECT count(*),COALESCE(sum(compensated_seconds),0) FROM attempt_interruptions WHERE convocation_id=%s",(cid,)).fetchone()
        adjustments=conn.execute("SELECT count(*) FROM participant_time_changes WHERE convocation_id=%s",(cid,)).fetchone()[0]
    styles=getSampleStyleSheet()
    def p(value,style="BodyText"):
        return Paragraph(escape(str(value)),styles[style])
    def date(value):
        return value.astimezone(ZoneInfo("Europe/Madrid")).strftime("%d/%m/%Y %H:%M:%S") if value else "No consta"
    def table(rows):
        t=Table(rows,colWidths=[310,140],repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e4ece7")),("GRID",(0,0),(-1,-1),0.4,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
        return t
    story=[p("Acta final de aplicación","Title"),p("Simulador de pruebas de diagnóstico · Documento interno no oficial"),
        p(meta[9] or "Centro sin configurar","Heading2"),p(f"SIM-{cid} · {meta[0]} · {meta[1]}"),
        p(f"Grupo: {meta[2]} · Materia: {meta[3]} · Curso: {meta[4]}-{meta[4]+1}"),
        p(f"Apertura: {date(meta[6])} · Cierre: {date(meta[7])}"),p(f"Duración ordinaria: {meta[8]} minutos"),Spacer(1,12),p("Participación y finalización","Heading2")]
    labels=["Plazas","Tarjetas repartidas","Intentos iniciados","Ausencias","Finalizados","Por vencimiento","Por cierre docente","Otras entregas registradas","Sin iniciar (no ausentes)","Duración personalizada"]
    story.append(table([[p("Indicador"),p("Total")]]+[[p(label),p(n)] for label,n in zip(labels,counts)]))
    story.extend([Spacer(1,12),p("Incidencias y ajustes temporales","Heading2"),
        p(f"Interrupciones registradas: {interruptions[0]}; compensación acumulada: {interruptions[1]} segundos."),
        p(f"Modificaciones temporales registradas: {adjustments}.")])
    for category,total,resolved in incidents:
        story.append(p(f"{category}: {total} registradas, {resolved} resueltas"))
    if not incidents:story.append(p("Sin incidencias registradas."))
    story.extend([Spacer(1,12),p("Los recuentos describen la aplicación, no las calificaciones. No contiene credenciales ni datos identificativos del alumnado."),p("Documento generado a partir del estado registrado en el servidor; no sustituye un acta oficial.")])
    output=BytesIO()
    SimpleDocTemplate(output,pagesize=A4).build(story)
    return Response(output.getvalue(),media_type="application/pdf",headers={"Cache-Control":"no-store","Content-Disposition":f'attachment; filename="SIM-{cid}-acta-aplicacion.pdf"'})

@router.get("/{cid}/application-history")
def application_history(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        supervision_access(conn,cid,user)
        rows=conn.execute("""SELECT id,position,teacher_id,previous_seconds,new_seconds,reason,created_at
            FROM participant_time_changes WHERE convocation_id=%s ORDER BY created_at DESC,id DESC LIMIT 1001""",(cid,)).fetchall()
    return {"time_changes":[{"id":i,"position":p,"teacher_id":t,"previous_seconds":old,"new_seconds":new,"reason":reason,"created_at":at}
        for i,p,t,old,new,reason,at in rows[:1000]],"truncated":len(rows)>1000}

@router.post("/{cid}/admission/close")
def close_admission(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        conn.execute("UPDATE convocations SET admission_closed_at=COALESCE(admission_closed_at,clock_timestamp()) WHERE id=%s",(cid,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"admission_closed:{cid}:teacher:{user['id']}",))
    return {"ok":True}

class LateAdmissionInput(BaseModel):
    justification:str=Field(min_length=12,max_length=500)

@router.post("/{cid}/participants/{position}/late-admission",status_code=201)
def grant_late_admission(cid:int,position:int,body:LateAdmissionInput,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Convocatoria cerrada")
        mode,closed=conn.execute("SELECT individual_start,admission_closed_at FROM convocations WHERE id=%s",(cid,)).fetchone()
        if not mode or closed is None:raise HTTPException(409,"Requiere inicio individual y admisión cerrada")
        p=conn.execute("SELECT started_at,submitted_at,absent,locked FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE",(cid,position)).fetchone()
        if not p:raise HTTPException(404,"Participante inexistente")
        if p[0] or p[1] or p[2] or p[3]:raise HTTPException(409,"Rectifique ausencia o bloqueo antes de autorizar; el intento no debe estar iniciado")
        if len(body.justification.strip())<12:raise HTTPException(422,"Justificación obligatoria")
        if conn.execute("SELECT 1 FROM late_admissions WHERE convocation_id=%s AND position=%s AND consumed_at IS NULL AND revoked_at IS NULL",(cid,position)).fetchone():raise HTTPException(409,"Ya existe autorización pendiente")
        aid=conn.execute("INSERT INTO late_admissions(convocation_id,position,teacher_id,justification) VALUES (%s,%s,%s,%s) RETURNING id",(cid,position,user["id"],body.justification.strip())).fetchone()[0]
    return {"id":aid,"position":position}

@router.delete("/{cid}/participants/{position}/late-admission")
def revoke_late_admission(cid:int,position:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Convocatoria cerrada")
        row=conn.execute("UPDATE late_admissions SET revoked_at=clock_timestamp(),revoked_by=%s WHERE convocation_id=%s AND position=%s AND consumed_at IS NULL AND revoked_at IS NULL RETURNING id",(user["id"],cid,position)).fetchone()
        if not row:raise HTTPException(409,"No existe autorización pendiente")
    return {"id":row[0],"revoked":True}

class AttendanceInput(BaseModel):
    absent:bool

@router.put("/{cid}/participants/{position}/attendance")
def set_attendance(cid:int,position:int,body:AttendanceInput,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"La convocatoria debe estar abierta")
        row=conn.execute("SELECT absent,started_at,submitted_at FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE",(cid,position)).fetchone()
        if not row:raise HTTPException(404,"Participante inexistente")
        if row[1] is not None or row[2] is not None:
            raise HTTPException(409,"No se puede modificar la asistencia de un intento iniciado")
        if row[0]==body.absent:return {"absent":body.absent,"changed":False}
        conn.execute("UPDATE participants SET absent=%s WHERE convocation_id=%s AND position=%s",(body.absent,cid,position))
        conn.execute("INSERT INTO attendance_events(convocation_id,position,teacher_id,absent) VALUES (%s,%s,%s,%s)",(cid,position,user["id"],body.absent))
    return {"absent":body.absent,"changed":True}

class PauseAttempt(BaseModel):
    reason:str=Field(pattern="^(connection|computer|browser|audio|peripherals|power|other)$")

class ResumeAttempt(BaseModel):
    interruption_id:int=Field(gt=0)
    compensation_seconds:int=Field(default=0,ge=0,le=14400)

def pause_one(conn,cid,position,body,user,now):
    p=conn.execute("""SELECT started_at,submitted_at,paused_at,effective_deadline,last_seen
        FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE""",(cid,position)).fetchone()
    if not p:raise HTTPException(404,"Participante inexistente")
    if not p[0] or p[1] or p[2] or not p[3] or p[3]<=now:
        raise HTTPException(409,"El intento no se puede suspender")
    import math
    remaining=math.ceil((p[3]-now).total_seconds())
    last_answer=conn.execute("SELECT max(updated_at) FROM student_answers WHERE convocation_id=%s AND position=%s",(cid,position)).fetchone()[0]
    iid=conn.execute("""INSERT INTO attempt_interruptions
        (convocation_id,position,paused_by,reason,last_seen_at,last_answer_at,previous_deadline,paused_at,remaining_seconds)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(cid,position,user["id"],body.reason,p[4],last_answer,p[3],now,remaining)).fetchone()[0]
    conn.execute("UPDATE participants SET paused_at=%s,paused_remaining_seconds=%s WHERE convocation_id=%s AND position=%s",(now,remaining,cid,position))
    conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s AND position=%s",(cid,position))
    return {"interruption_id":iid,"remaining_seconds":remaining,"last_seen_at":p[4],"last_answer_at":last_answer,"paused_at":now,"previous_deadline":p[3]}

def resume_one(conn,cid,position,body,user,now):
    p=conn.execute("SELECT paused_at,paused_remaining_seconds,submitted_at FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE",(cid,position)).fetchone()
    if not p or not p[0] or p[2]:raise HTTPException(409,"No hay intento suspendido")
    i=conn.execute("""SELECT last_seen_at,last_answer_at,previous_deadline,paused_at FROM attempt_interruptions
        WHERE id=%s AND convocation_id=%s AND position=%s AND resumed_at IS NULL FOR UPDATE""",(body.interruption_id,cid,position)).fetchone()
    if not i:raise HTTPException(409,"Interrupción inexistente o resuelta")
    evidence=max([v for v in (i[0],i[1]) if v is not None],default=i[3])
    max_compensation=0 if i[2]<=i[3] else max(0,int((i[3]-evidence).total_seconds()))
    if body.compensation_seconds>max_compensation:raise HTTPException(422,"Compensación superior al intervalo sin actividad registrada")
    conn.execute("""UPDATE participants SET paused_at=NULL,paused_remaining_seconds=NULL,effective_deadline=NULL,resume_remaining_seconds=%s
        WHERE convocation_id=%s AND position=%s""",(p[1]+body.compensation_seconds,cid,position))
    conn.execute("""UPDATE attempt_interruptions SET resumed_by=%s,resumed_at=%s,compensated_seconds=%s,new_deadline=NULL WHERE id=%s""",
        (user["id"],now,body.compensation_seconds,body.interruption_id))
    return {"ok":True,"expires_at":None,"remaining_seconds":p[1]+body.compensation_seconds,"awaiting_reconnection":True}

class RecoverExpired(PauseAttempt):
    justification:str=Field(min_length=12,max_length=500)
    recovery_seconds:int=Field(gt=0,le=14400)

@router.post("/{cid}/participants/{position}/recover-expired")
def recover_expired(cid:int,position:int,body:RecoverExpired,user=Depends(reader)):
    """Recover only a timed-out attempt while its convocation remains open."""
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"La convocatoria debe permanecer abierta")
        p=conn.execute("""SELECT started_at,submitted_at,finish_reason,effective_deadline,last_seen,paused_at
            FROM participants WHERE convocation_id=%s AND position=%s FOR UPDATE""",(cid,position)).fetchone()
        if not p:raise HTTPException(404,"Participante inexistente")
        now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
        if not p[0] or not p[3] or p[3]>now or p[5] or (p[1] and p[2]!="timeout"):
            raise HTTPException(409,"Solo se recuperan intentos agotados, nunca entregas voluntarias")
        # A first-part recovery must not reopen an attempt after the same pupil starts part two.
        # Part-two login locks this first convocation before reading its completion state.
        if conn.execute("""SELECT 1 FROM convocations first_c JOIN evaluation_campaigns e ON e.id=first_c.campaign_id
            JOIN evaluation_campaigns next_e ON next_e.series_id=e.series_id AND next_e.subject_id=e.subject_id AND next_e.day_number=e.day_number AND next_e.part_number=2
            JOIN convocations next_c ON next_c.campaign_id=next_e.id AND next_c.group_id=first_c.group_id
            JOIN participants first_p ON first_p.convocation_id=first_c.id AND first_p.position=%s
            JOIN participants next_p ON next_p.convocation_id=next_c.id AND next_p.roster_pseudonym=first_p.roster_pseudonym
            WHERE first_c.id=%s AND e.part_number=1 AND next_p.started_at IS NOT NULL""",(position,cid)).fetchone():
            raise HTTPException(409,"No se puede recuperar la primera parte después de iniciar la segunda")
        last_answer=conn.execute("SELECT max(updated_at) FROM student_answers WHERE convocation_id=%s AND position=%s",(cid,position)).fetchone()[0]
        evidence=max([v for v in (p[4],last_answer,p[0]) if v is not None])
        maximum=max(0,int((p[3]-evidence).total_seconds()))
        if body.recovery_seconds>maximum:raise HTTPException(422,"La recuperación supera el tiempo restante en la última actividad registrada")
        if len(body.justification.strip())<12:raise HTTPException(422,"Justificación obligatoria")
        iid=conn.execute("""INSERT INTO attempt_interruptions
            (convocation_id,position,paused_by,reason,last_seen_at,last_answer_at,previous_deadline,paused_at,remaining_seconds)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (cid,position,user["id"],body.reason,p[4],last_answer,p[3],now,body.recovery_seconds)).fetchone()[0]
        conn.execute("""UPDATE participants SET submitted_at=NULL,finish_reason=NULL,paused_at=%s,
            paused_remaining_seconds=%s WHERE convocation_id=%s AND position=%s""",(now,body.recovery_seconds,cid,position))
        conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s AND position=%s",(cid,position))
        conn.execute("UPDATE attempt_interruptions SET justification=%s WHERE id=%s",(body.justification.strip(),iid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"expired_recovered:{iid}:teacher:{user['id']}",))
    return {"interruption_id":iid,"remaining_seconds":body.recovery_seconds,"maximum_seconds":maximum,"status":"paused"}

class BatchPause(PauseAttempt):
    positions:list[int]=Field(min_length=1,max_length=1000)

class BatchResumeEntry(ResumeAttempt):
    position:int=Field(gt=0)

class BatchResume(BaseModel):
    entries:list[BatchResumeEntry]=Field(min_length=1,max_length=1000)

@router.post("/{cid}/participants/pause-batch")
def pause_batch(cid:int,body:BatchPause,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        if len(set(body.positions))!=len(body.positions) or any(p<=0 for p in body.positions):
            raise HTTPException(422,"Seleccione plazas positivas sin duplicados")
        now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
        results=[{"position":p,**pause_one(conn,cid,p,body,user,now)} for p in sorted(body.positions)]
    return {"participants":results}

@router.post("/{cid}/participants/resume-batch")
def resume_batch(cid:int,body:BatchResume,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        if len({e.position for e in body.entries})!=len(body.entries):
            raise HTTPException(422,"No duplique participantes")
        now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
        results=[{"position":e.position,**resume_one(conn,cid,e.position,e,user,now)} for e in sorted(body.entries,key=lambda e:e.position)]
    return {"participants":results}

@router.post("/{cid}/participants/{position}/pause")
def pause_attempt(cid:int,position:int,body:PauseAttempt,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        return pause_one(conn,cid,position,body,user,conn.execute("SELECT clock_timestamp()").fetchone()[0])

@router.post("/{cid}/participants/{position}/resume")
def resume_attempt(cid:int,position:int,body:ResumeAttempt,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        return resume_one(conn,cid,position,body,user,conn.execute("SELECT clock_timestamp()").fetchone()[0])

@router.get("/{cid}/supervision")
def supervision(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        status=supervision_access(conn,cid,user)
        clock=conn.execute("SELECT title,duration_minutes,opened_at+duration_minutes*interval '1 minute',clock_timestamp(),closed_at,individual_start,admission_closed_at FROM convocations WHERE id=%s",(cid,)).fetchone()
        rows=conn.execute("""SELECT p.position,p.distributed,p.locked,p.started_at,p.submitted_at,p.finish_reason,
            (p.last_seen>now()-interval '30 seconds' AND EXISTS (SELECT 1 FROM student_sessions s WHERE s.convocation_id=p.convocation_id AND s.position=p.position AND s.expires_at>now())) IS TRUE,
            (SELECT count(*) FROM student_answers a WHERE a.convocation_id=p.convocation_id AND a.position=p.position AND (a.choice IS NOT NULL OR cardinality(a.choices)>0 OR NULLIF(btrim(a.answer_text),\'\') IS NOT NULL))
            ,COALESCE(p.custom_duration_minutes,(SELECT duration_minutes FROM convocations WHERE id=p.convocation_id))*60+p.extra_time_seconds,
            p.effective_deadline,p.custom_duration_minutes,p.last_seen,p.paused_at,p.paused_remaining_seconds,p.resume_remaining_seconds,p.absent,
            (SELECT max(updated_at) FROM student_answers a WHERE a.convocation_id=p.convocation_id AND a.position=p.position)
            FROM participants p WHERE p.convocation_id=%s ORDER BY p.position""",(cid,)).fetchall()
        rest_rows=conn.execute("""SELECT current_p.position,
            CASE WHEN prior_p.position IS NULL THEN 'not_prepared'
                 WHEN prior_p.started_at IS NOT NULL AND prior_p.submitted_at IS NULL THEN 'first_in_progress'
                 WHEN prior_p.started_at IS NULL AND prior.status<>'closed' THEN 'first_not_closed'
                 WHEN prior_p.submitted_at IS NOT NULL AND prior_p.submitted_at+d.minimum_break_minutes*interval '1 minute'>clock_timestamp() THEN 'resting'
                 ELSE 'ready' END,
            prior_p.submitted_at+d.minimum_break_minutes*interval '1 minute',
            prior_p.submitted_at,current_p.started_at,d.minimum_break_minutes,
            CASE WHEN prior_p.submitted_at IS NOT NULL THEN GREATEST(0,FLOOR(EXTRACT(EPOCH FROM (COALESCE(current_p.started_at,clock_timestamp())-prior_p.submitted_at))))::integer END
            FROM convocations current_c JOIN evaluation_campaigns e ON e.id=current_c.campaign_id
            JOIN diagnostic_series d ON d.id=e.series_id
            JOIN evaluation_campaigns first_e ON first_e.series_id=e.series_id AND first_e.subject_id=e.subject_id AND first_e.day_number=e.day_number AND first_e.part_number=1
            JOIN convocations prior ON prior.campaign_id=first_e.id AND prior.group_id=current_c.group_id
            JOIN participants current_p ON current_p.convocation_id=current_c.id
            LEFT JOIN participants prior_p ON prior_p.convocation_id=prior.id AND prior_p.roster_pseudonym=current_p.roster_pseudonym
            WHERE current_c.id=%s AND e.part_number=2 ORDER BY current_p.position""",(cid,)).fetchall()
        total=conn.execute("SELECT jsonb_array_length(v.content->'questions') FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id WHERE c.id=%s",(cid,)).fetchone()[0]
        exam_content=conn.execute("SELECT v.content FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id WHERE c.id=%s",(cid,)).fetchone()[0]
        listening=exam_content.get("listening")
        listening_units=[{"id":u["id"],"title":u["title"],"listening":{k:u["listening"][k] for k in ("mode","repetitions","reading_seconds","pause_seconds","media_ids")}} for u in exam_content.get("units",[]) if u.get("listening")]
        incidents=conn.execute("SELECT id,position,category,created_at,resolved_at FROM application_incidents WHERE convocation_id=%s ORDER BY id DESC",(cid,)).fetchall()
        interruptions=conn.execute("""SELECT id,position,reason,last_seen_at,last_answer_at,previous_deadline,paused_at,remaining_seconds,resumed_at,compensated_seconds,new_deadline,paused_by,resumed_by,justification FROM attempt_interruptions WHERE convocation_id=%s ORDER BY id DESC""",(cid,)).fetchall()
        late_admissions=conn.execute("SELECT id,position,teacher_id,justification,created_at,consumed_at,revoked_at,revoked_by FROM late_admissions WHERE convocation_id=%s ORDER BY id DESC",(cid,)).fetchall()
        outages=conn.execute("""SELECT o.id,o.last_tick_at,o.detected_at,p.position,p.previous_deadline,p.last_seen_at
            FROM server_outage_candidates p JOIN server_outages o ON o.id=p.outage_id
            WHERE p.convocation_id=%s ORDER BY o.id DESC,p.position LIMIT 1000""",(cid,)).fetchall()
    return {"rest_status":[{"position":p,"state":st,"suggested_at":at,"first_finished_at":finished,"second_started_at":started,"reference_minutes":minutes,"elapsed_seconds":elapsed} for p,st,at,finished,started,minutes,elapsed in rest_rows],"late_admissions":[{"id":i,"position":p,"teacher_id":t,"justification":j,"created_at":c,"consumed_at":u,"revoked_at":r,"revoked_by":rb} for i,p,t,j,c,u,r,rb in late_admissions],"outage_candidates":[{"outage_id":i,"last_tick_at":last,"detected_at":detected,"position":p,"previous_deadline":due,"last_seen_at":seen} for i,last,detected,p,due,seen in outages],"interruptions":[{"id":i,"position":p,"reason":r,"last_seen_at":ls,"last_answer_at":la,"previous_deadline":old,"paused_at":pa,"remaining_seconds":rem,"resumed_at":ra,"compensated_seconds":comp,"new_deadline":new,"paused_by":pb,"resumed_by":rb,"justification":justification} for i,p,r,ls,la,old,pa,rem,ra,comp,new,pb,rb,justification in interruptions],"individual_start":clock[5],"admission_closed_at":clock[6],"listening":listening,"listening_units":listening_units,"clock":{"title":clock[0],"duration_minutes":clock[1],"deadline":clock[2],"server_now":clock[3],"closed_at":clock[4]},"status":status,"total_questions":total,"participants":[{"position":p,"distributed":d,"locked":l,"started":s is not None,"submitted":t is not None,"submitted_at":t,"finish_reason":r,"recent_activity":a,"answered":n,"assigned_seconds":assigned_seconds,"effective_deadline":due,"custom_duration_minutes":custom,"started_at":s,"last_seen_at":seen,"last_answer_at":answer,"paused_at":paused,"paused_remaining_seconds":remaining,"resume_remaining_seconds":reserved,"absent":absent} for p,d,l,s,t,r,a,n,assigned_seconds,due,custom,seen,paused,remaining,reserved,absent,answer in rows],"incidents":[{"id":i,"position":p,"category":c,"created_at":t,"resolved_at":r} for i,p,c,t,r in incidents]}

class LockInput(BaseModel):
    locked:bool

@router.put("/{cid}/participants/{position}/lock")
def lock_participant(cid:int,position:int,body:LockInput,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        row=conn.execute("UPDATE participants SET locked=%s WHERE convocation_id=%s AND position=%s AND submitted_at IS NULL RETURNING position",(body.locked,cid,position)).fetchone()
        if not row:raise HTTPException(404,"Participante no disponible")
        if body.locked:conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s AND position=%s",(cid,position))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"participant_lock:{cid}:{position}:{body.locked}:teacher:{user['id']}",))
    return {"ok":True}

from typing import Literal
class IncidentInput(BaseModel):
    position:int|None=Field(default=None,ge=1,le=2147483647)
    category:Literal["connection","audio","keyboard","display","credentials","other"]

@router.post("/{cid}/incidents",status_code=201)
def incident(cid:int,body:IncidentInput,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        if body.position is not None and not conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s AND position=%s",(cid,body.position)).fetchone():raise HTTPException(404,"Participante no disponible")
        row=conn.execute("INSERT INTO application_incidents(convocation_id,position,teacher_id,category) VALUES (%s,%s,%s,%s) RETURNING id",(cid,body.position,user["id"],body.category)).fetchone()
    return {"id":row[0]}

@router.post("/{cid}/incidents/{incident_id}/resolve")
def resolve_incident(cid:int,incident_id:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        supervision_access(conn,cid,user)
        row=conn.execute("UPDATE application_incidents SET resolved_at=COALESCE(resolved_at,now()) WHERE id=%s AND convocation_id=%s RETURNING id",(incident_id,cid)).fetchone()
        if not row:raise HTTPException(404,"Incidencia inexistente")
    return {"ok":True}

from listening import scope_state,authorize_play

def collective_policy(conn,cid,user):
    if supervision_access(conn,cid,user)!="open":raise HTTPException(404,"Audio no disponible")
    row=conn.execute("SELECT v.content->'listening' FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id WHERE c.id=%s AND c.opened_at+c.duration_minutes*interval '1 minute'>clock_timestamp()",(cid,)).fetchone()
    policy=(row[0] if row else None) or {}
    if policy.get("mode")!="collective":raise HTTPException(404,"Audio no disponible")
    return policy

@router.get("/{cid}/listening/status")
def collective_status(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        return scope_state(conn,cid,0,collective_policy(conn,cid,user))

@router.post("/{cid}/listening/{mid}/content")
def collective_audio(cid:int,mid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        return authorize_play(conn,cid,0,mid,collective_policy(conn,cid,user),user["id"])

class ListeningRecovery(BaseModel):
    incident_id:int=Field(gt=0)
    play_id:int=Field(gt=0)

@router.get("/{cid}/listening/recoverable")
def recoverable_listening(cid:int,user=Depends(reader)):
    with psycopg.connect(row_factory=dict_row) as conn:
        # Use a tuple connection for the existing access helper.
        with conn.cursor(row_factory=psycopg.rows.tuple_row) as cur:
            row=cur.execute("SELECT id FROM convocations c WHERE id=%s AND status='open' AND opened_at+duration_minutes*interval '1 minute'>clock_timestamp() AND ((%s AND created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE",(cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
        if not row:raise HTTPException(404,"Convocatoria no disponible")
        return {"plays":conn.execute("""SELECT p.id,p.position,p.media_id,p.started_at,m.title,p.unit_id,p.external,p.finished_at
            FROM listening_plays p JOIN bank_media m ON m.id=p.media_id LEFT JOIN listening_recoveries r ON r.play_id=p.id
            WHERE p.convocation_id=%s AND r.play_id IS NULL AND (p.position=0 OR EXISTS (SELECT 1 FROM participants t WHERE t.convocation_id=p.convocation_id AND t.position=p.position AND t.submitted_at IS NULL))
            ORDER BY p.id DESC LIMIT 200""",(cid,)).fetchall()}

@router.post("/{cid}/listening/recover",status_code=201)
def recover_listening(cid:int,body:ListeningRecovery,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
        if not conn.execute("SELECT 1 FROM convocations WHERE id=%s AND opened_at+duration_minutes*interval '1 minute'>clock_timestamp()",(cid,)).fetchone():raise HTTPException(409,"Tiempo agotado")
        p=conn.execute("SELECT position,started_at,external,finished_at FROM listening_plays WHERE id=%s AND convocation_id=%s",(body.play_id,cid)).fetchone()
        if not p:raise HTTPException(404,"Reproducción no disponible")
        if p[2] and p[3] is None:raise HTTPException(409,"Finalice primero la escucha externa")
        if p[0] and not conn.execute("SELECT 1 FROM participants WHERE convocation_id=%s AND position=%s AND submitted_at IS NULL",(cid,p[0])).fetchone():raise HTTPException(409,"Participante no disponible")
        incident=conn.execute("SELECT position,created_at FROM application_incidents WHERE id=%s AND convocation_id=%s AND category='audio' AND resolved_at IS NULL",(body.incident_id,cid)).fetchone()
        if not incident or incident[0]!=(p[0] or None) or incident[1]<p[1]:raise HTTPException(422,"Se requiere incidencia de audio posterior a la reproducción y del mismo ámbito")
        row=conn.execute("INSERT INTO listening_recoveries(play_id,incident_id,teacher_id) VALUES (%s,%s,%s) ON CONFLICT DO NOTHING RETURNING play_id",(body.play_id,body.incident_id,user["id"])).fetchone()
        if not row:raise HTTPException(409,"Reproducción o incidencia ya utilizada")
        conn.execute("UPDATE application_incidents SET resolved_at=clock_timestamp() WHERE id=%s",(body.incident_id,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"listening_recovered:{cid}:play:{body.play_id}:incident:{body.incident_id}:teacher:{user['id']}",))
    return {"ok":True}

def collective_unit_policy(conn,cid,uid,user):
    if supervision_access(conn,cid,user)!="open":raise HTTPException(409,"Prueba cerrada")
    row=conn.execute("SELECT v.content FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id WHERE c.id=%s AND c.opened_at+c.duration_minutes*interval '1 minute'>clock_timestamp()",(cid,)).fetchone()
    policy=next((u.get("listening") for u in row[0].get("units",[]) if u["id"]==uid),None) if row else None
    if not policy or policy["mode"]!="collective":raise HTTPException(404,"Audio de unidad no disponible")
    return policy

@router.get("/{cid}/units/{uid}/listening/status")
def collective_unit_status(cid:int,uid:str,user=Depends(reader)):
    with psycopg.connect() as conn:
        return scope_state(conn,cid,0,collective_unit_policy(conn,cid,uid,user),uid)

@router.post("/{cid}/units/{uid}/listening/{mid}/content")
def collective_unit_audio(cid:int,uid:str,mid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        return authorize_play(conn,cid,0,mid,collective_unit_policy(conn,cid,uid,user),user["id"],uid)

def export_audio_policy(conn,cid,user):
    row=conn.execute("""SELECT v.content FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id
        WHERE c.id=%s AND c.status IN ('draft','open','closed') AND
        ((%s AND c.created_by=%s) OR (%s AND EXISTS (SELECT 1 FROM convocation_applicators a WHERE a.convocation_id=c.id AND a.teacher_id=%s)))""",
        (cid,"manager" in user["roles"],user["id"],"applicator" in user["roles"],user["id"])).fetchone()
    if not row:raise HTTPException(404,"Convocatoria no disponible")
    return row[0]

@router.get("/{cid}/audio-downloads")
def list_audio_downloads(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        content=export_audio_policy(conn,cid,user)
        scopes=[{"id":"general","title":"Audio general","listening":content.get("listening")}]+content.get("units",[])
        items=[]
        for scope in scopes:
            policy=scope.get("listening")
            if not policy or policy["mode"]!="collective":continue
            for index,mid in enumerate(policy["media_ids"],1):
                row=conn.execute("SELECT title FROM bank_media WHERE id=%s",(mid,)).fetchone()
                if row:items.append({"unit_id":scope["id"],"unit_title":scope["title"],"media_id":mid,"title":row[0],"order":index,"repetitions":policy["repetitions"]})
    return {"items":items}

@router.get("/{cid}/audio-downloads/{uid}/{mid}/mp3")
def download_convocation_audio(cid:int,uid:str,mid:int,user=Depends(reader)):
    from audio_codec import mp3_attachment
    with psycopg.connect() as conn:
        content=export_audio_policy(conn,cid,user)
        policy=content.get("listening") if uid=="general" else next((u.get("listening") for u in content.get("units",[]) if u["id"]==uid),None)
        if not policy or policy["mode"]!="collective" or mid not in policy["media_ids"]:raise HTTPException(404,"Audio no disponible")
        row=conn.execute("SELECT mime_type,payload FROM bank_media WHERE id=%s AND mime_type IN ('audio/wav','audio/mpeg','audio/ogg')",(mid,)).fetchone()
        if not row:raise HTTPException(404,"Audio no disponible")
        response=mp3_attachment(mid,row[0],bytes(row[1]))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_mp3_export:{cid}:{uid}:{mid}:teacher:{user['id']}",))
    return response

@router.get("/{cid}/audio-downloads/zip")
def download_audio_zip(cid:int,unit_id:str|None=None,application:bool=False,user=Depends(reader)):
    import re
    import unicodedata
    from zipfile import ZipFile,ZIP_STORED
    from audio_codec import export_mp3
    with psycopg.connect() as conn:
        content=export_audio_policy(conn,cid,user)
        scopes=[{"id":"general","title":"Audio general","listening":content.get("listening")}]+content.get("units",[])
        tracks=[]
        policies={}
        for scope in scopes:
            policy=scope.get("listening")
            if not policy or policy["mode"]!="collective" or (unit_id is not None and unit_id!=scope["id"]):continue
            for index,mid in enumerate(policy["media_ids"],1):
                tracks.append((scope["id"],index,mid))
                policies[scope["id"]]=policy
        if not tracks:raise HTTPException(404,"No hay audios colectivos disponibles")
        if len(tracks)>100:raise HTTPException(422,"Descargue las unidades por separado (máximo 100 audios por paquete)")
        ids=list({mid for _,_,mid in tracks})
        size=conn.execute("SELECT COALESCE(sum(octet_length(payload)),0) FROM bank_media WHERE id=ANY(%s)",(ids,)).fetchone()[0]
        if size>100*1024*1024:raise HTTPException(422,"Paquete demasiado grande; descargue por unidad")
        out=BytesIO()
        manifest=[]
        with ZipFile(out,"w",compression=ZIP_STORED) as z:
            for uid,index,mid in tracks:
                row=conn.execute("SELECT title,mime_type,payload FROM bank_media WHERE id=%s AND mime_type IN ('audio/wav','audio/mpeg','audio/ogg')",(mid,)).fetchone()
                if not row:raise HTTPException(404,"Audio no disponible")
                name=unicodedata.normalize("NFKD",row[0]).encode("ascii","ignore").decode()
                name=re.sub(r"[^A-Za-z0-9_-]+","_",name).strip("_")[:80] or "audio"
                folder="00_general" if uid=="general" else f"{int(uid[1:]):02d}_unidad"
                data=export_mp3(row[1],bytes(row[2]))
                if out.tell()+len(data)>100*1024*1024:raise HTTPException(422,"Paquete demasiado grande; descargue por unidad")
                filename=f"{folder}/{index:02d}_{name}_{mid}.mp3"
                z.writestr(filename,data)
                manifest.append((uid,filename))
            if application:
                pdf=BytesIO()
                c=canvas.Canvas(pdf,pagesize=A4)
                w,h=A4
                c.setTitle(f"SIM-{cid} - Control de escucha")
                def header():
                    c.setFont("Helvetica-Bold",15)
                    c.drawString(40,h-45,f"SIM-{cid} | Hoja de aplicación")
                    c.setFont("Helvetica",9)
                    c.drawString(40,h-62,"Simulador no oficial. Uso exclusivo del profesorado autorizado.")
                    return h-85
                y=header()
                for line in ("Compruebe el equipo de sonido antes de comenzar.",
                    "Respete el número de escuchas y los tiempos de la versión vinculada.",
                    "Marque cada escucha efectivamente realizada y anote incidencias.",
                    "El registro externo no se sincroniza automáticamente con el simulador.",
                    "No entregue ni difunda los audios al alumnado antes de la prueba."):
                    c.drawString(40,y,line)
                    y-=15
                y-=12
                for uid,filename in manifest:
                    if y<115:
                        c.showPage()
                        y=header()
                    p=policies[uid]
                    c.setFont("Helvetica-Bold",9)
                    c.drawString(40,y,filename)
                    y-=14
                    c.setFont("Helvetica",9)
                    c.drawString(40,y,f"Lectura: {p['reading_seconds']} s | Pausa: {p['pause_seconds']} s | Escuchas: {p['repetitions']}")
                    y-=16
                    for i in range(p["repetitions"]):
                        c.rect(40+i*90,y-2,10,10)
                        c.drawString(55+i*90,y,f"Escucha {i+1}")
                    y-=18
                    c.drawString(40,y,"Incidencias: ________________________________________________________")
                    y-=25
                if y<80:
                    c.showPage()
                    y=header()
                c.drawString(40,y,"Fecha: __________________   Aplicador/a: __________________________")
                c.save()
                z.writestr("00_Hoja_de_aplicacion.pdf",pdf.getvalue())
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_audio_zip:{cid}:{unit_id or 'all'}:{len(tracks)}:application:{application}:teacher:{user['id']}",))
    suffix="aplicacion" if application else "audios"
    return Response(content=out.getvalue(),media_type="application/zip",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":f'attachment; filename="SIM-{cid}-{suffix}.zip"'})

@router.post("/{cid}/listening/{mid}/external",status_code=201)
def start_external(cid:int,mid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        return authorize_play(conn,cid,0,mid,collective_policy(conn,cid,user),user["id"],external=True)

@router.post("/{cid}/units/{uid}/listening/{mid}/external",status_code=201)
def start_external_unit(cid:int,uid:str,mid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        return authorize_play(conn,cid,0,mid,collective_unit_policy(conn,cid,uid,user),user["id"],uid,external=True)

@router.post("/{cid}/listening/external/{play_id}/finish")
def finish_external(cid:int,play_id:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        supervision_access(conn,cid,user)
        pending=conn.execute("SELECT p.unit_id,v.content FROM listening_plays p JOIN convocations c ON c.id=p.convocation_id JOIN exam_versions v ON v.id=c.exam_version_id WHERE p.id=%s AND p.convocation_id=%s AND p.external AND p.finished_at IS NULL",(play_id,cid)).fetchone()
        if not pending:raise HTTPException(404,"Escucha externa pendiente no disponible")
        uid,content=pending
        policy=next((u.get("listening") for u in content.get("units",[]) if u["id"]==uid),None) if uid else content.get("listening")
        if not policy:raise HTTPException(409,"Política de escucha no disponible")
        row=conn.execute("UPDATE listening_plays SET finished_at=clock_timestamp(),next_allowed_at=GREATEST(next_allowed_at,clock_timestamp()+%s*interval '1 second') WHERE id=%s AND convocation_id=%s AND external AND finished_at IS NULL RETURNING id",(policy["pause_seconds"],play_id,cid)).fetchone()
        if not row:raise HTTPException(404,"Escucha externa pendiente no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"external_listening_finished:{cid}:{play_id}:teacher:{user['id']}",))
    return {"ok":True}

class SessionPlan(BaseModel):
    group_ids:list[int]=Field(min_length=1,max_length=30)
    version_id:int=Field(gt=0)
    scheduled_at:datetime
    visual_template:Literal["classic","modern"]
    applicator:int=Field(gt=0)
    corrector:int|None=Field(default=None,gt=0)
    title:str=Field(min_length=1,max_length=160)
    part:str=Field(min_length=1,max_length=80)

@router.post("/plan",status_code=201)
def plan_sessions(body:SessionPlan,user=Depends(manager)):
    from exams import publication_blockers
    if not body.title.strip() or not body.part.strip() or body.scheduled_at.utcoffset() is None:
        raise HTTPException(422,"Revise título, parte y fecha")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        model=conn.execute("""SELECT m.subject_id,v.content FROM exam_versions v JOIN exam_models m ON m.id=v.model_id
            JOIN subjects s ON s.id=m.subject_id AND s.active WHERE v.id=%s FOR SHARE OF v""",(body.version_id,)).fetchone()
        status=conn.execute("SELECT status FROM exam_publication_events WHERE version_id=%s ORDER BY id DESC LIMIT 1",(body.version_id,)).fetchone()
        if not model or not status or status[0]!="published":raise HTTPException(409,"Se requiere una versión publicada")
        blockers=publication_blockers(conn,model[1])
        if blockers:raise HTTPException(409,"Revise el modelo. "+str(blockers[0]))
        for role,tid in [("applicator",body.applicator),("corrector",body.corrector)]:
            if tid and not conn.execute("SELECT 1 FROM teachers WHERE id=%s AND enabled AND password_hash IS NOT NULL AND %s=ANY(roles) FOR SHARE",(tid,role)).fetchone():
                raise HTTPException(409,"El personal seleccionado ya no está disponible")
        ids=[]
        for gid in sorted(set(body.group_ids)):
            group=conn.execute("""SELECT grade_code FROM training_groups g JOIN academic_years y ON y.id=g.year_id
                WHERE g.id=%s AND y.active FOR SHARE OF g,y""",(gid,)).fetchone()
            if not group or model[1].get("grade_code") not in (None,group[0]):raise HTTPException(409,"Grupo o nivel incompatible con el modelo")
            cid=conn.execute("""INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,duration_minutes,purpose,visual_template,exam_version_id)
                VALUES(%s,%s,%s,%s,%s,%s,%s,'simulation',%s,%s) RETURNING id""",(gid,model[0],user["id"],body.title.strip(),body.part.strip(),body.scheduled_at,model[1].get("evaluation",{}).get("duration_minutes",60),body.visual_template,body.version_id)).fetchone()[0]
            conn.execute("INSERT INTO convocation_applicators VALUES (%s,%s)",(cid,body.applicator))
            if body.corrector:conn.execute("INSERT INTO convocation_correctors VALUES (%s,%s)",(cid,body.corrector))
            conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"planned_session:{cid}:teacher:{user['id']}",))
            ids.append(cid)
    return {"ids":ids}
