"""Atomic preparation of common exam versions for groups in the active year."""
from datetime import datetime,timedelta
from typing import Literal
from zoneinfo import ZoneInfo
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field,field_validator,model_validator
from teachers import require_roles, recheck_teacher_write
router=APIRouter(prefix="/api/teacher/campaigns")
manager=require_roles("manager")

def check_purpose(conn,vid,content,purpose):
    if purpose!='simulation':return
    from exams import publication_blockers
    status=conn.execute('SELECT status FROM exam_publication_events WHERE version_id=%s ORDER BY id DESC LIMIT 1',(vid,)).fetchone()
    if not status or status[0]!='published':raise HTTPException(409,'El simulacro educativo requiere modelos publicados')
    blockers=publication_blockers(conn,content)
    if blockers:raise HTTPException(409,{'message':'Modelo sin validación vigente','blockers':blockers})

class GroupSchedule(BaseModel):
    group_id:int=Field(gt=0)
    scheduled_at:datetime
    @field_validator("scheduled_at")
    @classmethod
    def timezone_required(cls,v):
        if v.utcoffset() is None:raise ValueError("Fecha con zona horaria obligatoria")
        return v
class Campaign(BaseModel):
    purpose:Literal["technical","simulation"]="technical"
    title:str=Field(min_length=1,max_length=160)
    exam_version_id:int=Field(gt=0)
    groups:list[GroupSchedule]=Field(min_length=1,max_length=100)
    @model_validator(mode="after")
    def unique_groups(self):
        if not self.title.strip() or len({g.group_id for g in self.groups})!=len(self.groups):raise ValueError("Título y grupos únicos obligatorios")
        return self
@router.get("")
def library(response:Response,limit:int=Query(default=25,ge=1,le=100),offset:int=Query(default=0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"campaigns":conn.execute("""SELECT c.*,m.title AS model_title,s.name AS subject_name,
        (SELECT count(*) FROM convocations v WHERE v.campaign_id=c.id) AS group_count
        FROM evaluation_campaigns c JOIN exam_versions e ON e.id=c.exam_version_id JOIN exam_models m ON m.id=e.model_id JOIN subjects s ON s.id=c.subject_id
        WHERE c.owner_id=%s ORDER BY c.id DESC LIMIT %s OFFSET %s""",(user["id"],limit,offset)).fetchall()}
class DiagnosticPart(BaseModel):
    day_number:int=Field(ge=1,le=3)
    part_number:int=Field(ge=1,le=2)
    exam_version_id:int=Field(gt=0)
    groups:list[GroupSchedule]=Field(min_length=1,max_length=100)

class ClassLanguages(BaseModel):
    group_id:int=Field(gt=0)
    total:int=Field(strict=True,ge=1,le=1000)
    counts:dict[int,int]=Field(min_length=1,max_length=20)

    @field_validator("counts",mode="before")
    @classmethod
    def validate_counts(cls,counts):
        if not isinstance(counts,dict) or any(type(n) is not int or n<0 or n>1000 for n in counts.values()):
            raise ValueError("Indique cantidades enteras por idioma")
        return counts

class DiagnosticSeries(BaseModel):
    purpose:Literal["technical","simulation"]="technical"
    title:str=Field(min_length=1,max_length=160)
    minimum_break_minutes:int=Field(ge=0,le=240)
    day_count:int=Field(default=3,ge=1,le=3)
    parts:list[DiagnosticPart]=Field(min_length=2,max_length=44)
    distribution:list[ClassLanguages]=Field(default_factory=list,max_length=100)
    @model_validator(mode="after")
    def validate_slots(self):
        if not self.title.strip() or {(p.day_number,p.part_number) for p in self.parts}!={(d,n) for d in range(1,self.day_count+1) for n in (1,2)}:
            raise ValueError("Cada jornada seleccionada requiere la parte 1 y la parte 2")
        sets=[{g.group_id for g in p.groups} for p in self.parts]
        if any(len(g)!=len(p.groups) or g!=sets[0] for g,p in zip(sets,self.parts)):
            raise ValueError("Todas las partes deben incluir los mismos grupos, sin duplicados")
        if len({p.exam_version_id for p in self.parts})!=len(self.parts):
            raise ValueError("Seleccione un modelo versionado distinto para cada parte")
        return self

@router.post("/diagnostic-series",status_code=201)
def create_diagnostic_series(body:DiagnosticSeries,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        conn.execute("SELECT pg_advisory_xact_lock(27002027)")
        year=conn.execute("SELECT id FROM academic_years WHERE active").fetchone()
        if not year:raise HTTPException(422,"Curso activo obligatorio")
        parts=sorted(body.parts,key=lambda p:(p.day_number,p.part_number))
        ids=[g.group_id for g in parts[0].groups]
        if conn.execute("SELECT count(*) FROM training_groups WHERE year_id=%s AND id=ANY(%s)",(year[0],ids)).fetchone()[0]!=len(ids):
            raise HTTPException(422,"Todos los grupos deben pertenecer al curso activo")
        validated=[]
        for p in parts:
            row=conn.execute("""SELECT m.subject_id,s.code,v.content,s.language FROM exam_versions v
                JOIN exam_models m ON m.id=v.model_id JOIN subjects s ON s.id=m.subject_id
                WHERE v.id=%s AND s.active FOR UPDATE OF v""",(p.exam_version_id,)).fetchone()
            if not row:raise HTTPException(422,"Modelo no disponible")
            check_purpose(conn,p.exam_version_id,row[2],body.purpose)
            grade=row[2].get("grade_code")
            if grade is not None and conn.execute("SELECT count(*) FROM training_groups WHERE id=ANY(%s) AND grade_code=%s",(ids,grade)).fetchone()[0]!=len(ids):
                raise HTTPException(422,"Una parte de la serie es incompatible con el nivel educativo de los grupos")
            policy=row[2].get("evaluation") or {}
            duration=policy.get("duration_minutes")
            if policy.get("mode")!="faithful" or type(duration) is not int or not 5<=duration<=240:
                raise HTTPException(422,"Cada parte requiere un modelo con política de simulación fiel y duración válida")
            if row[1] not in ("LEN","MAT") and not row[3]:
                raise HTTPException(422,"La materia debe estar registrada como idioma")
            validated.append((p,row[0],row[1],duration))
        # A slot can have multiple language versions, always at the same time.
        slots={}
        subjects={}
        for p,sub,code,duration in validated:
            key=(p.day_number,p.part_number)
            options=slots.setdefault(key,{})
            if sub in options:raise HTTPException(422,"Idioma o materia duplicados en una parte")
            if options and {g.group_id:g.scheduled_at for g in p.groups}!={g.group_id:g.scheduled_at for g in next(iter(options.values())).groups}:
                raise HTTPException(422,"Los idiomas deben compartir horario por grupo")
            options[sub]=p
            subjects[sub]=code
        days=range(1,body.day_count+1)
        languages={sub for sub,code in subjects.items() if code not in ("LEN","MAT")}
        seen=set()
        parallel=False
        for day in days:
            current=set(slots[day,1])
            if current!=set(slots[day,2]) or seen & current:
                raise HTTPException(422,"Las dos partes deben tener las mismas materias, sin repetirlas en otras jornadas")
            seen.update(current)
            if len(current)>1:
                if current!=languages:
                    raise HTTPException(422,"Solo se pueden agrupar idiomas y deben coincidir en la misma jornada")
                parallel=True
        distribution={r.group_id:r for r in body.distribution}
        if distribution or parallel:
            if not languages or (len(languages)>1 and not parallel):
                raise HTTPException(422,"El reparto requiere una jornada común de idiomas")
            from timing import authorize_capacity
            if len(distribution)!=len(body.distribution) or set(distribution)!=set(ids):
                raise HTTPException(422,"Indique el reparto de idiomas de cada clase")
            for gid,r in distribution.items():
                if set(r.counts)!=languages or sum(r.counts.values())!=r.total:
                    raise HTTPException(422,"El reparto por idioma debe coincidir con el total de la clase y los modelos seleccionados")
                capacity,ordinary,admin,exception=conn.execute("""SELECT g.capacity,i.ordinary_capacity,i.administrative_capacity,g.exceptional_authorized
                    FROM training_groups g CROSS JOIN institution i WHERE g.id=%s AND i.id=1 FOR SHARE OF g,i""",(gid,)).fetchone()
                try:authorize_capacity(r.total,capacity,ordinary=ordinary,administrative=admin,exceptional_authorized=exception)
                except ValueError as exc:raise HTTPException(422,str(exc)) from exc
            if any(not any(r.counts[sub] for r in distribution.values()) for sub in languages):
                raise HTTPException(422,"Retire los idiomas sin alumnado de la planificación")
        zone=ZoneInfo("Europe/Madrid")
        for gid in ids:
            dates=[]
            for day in days:
                first=next(iter(slots[day,1].values()))
                second=next(iter(slots[day,2].values()))
                a=next(g.scheduled_at for g in first.groups if g.group_id==gid)
                b=next(g.scheduled_at for g in second.groups if g.group_id==gid)
                if a.astimezone(zone).date()!=b.astimezone(zone).date() or b<a:
                    raise HTTPException(422,"La segunda parte no puede programarse antes de la primera ni en otra fecha")
                dates.append(a.astimezone(zone).date())
            if any(a>=b for a,b in zip(dates,dates[1:])):
                raise HTTPException(422,"Las jornadas deben tener fechas distintas y ordenadas")
        sid=conn.execute("INSERT INTO diagnostic_series(year_id,owner_id,title,minimum_break_minutes) VALUES (%s,%s,%s,%s) RETURNING id",(year[0],user["id"],body.title.strip(),body.minimum_break_minutes)).fetchone()[0]
        import secrets
        for gid,r in distribution.items():
            pos=0
            for sub,n in sorted(r.counts.items()):
                for _ in range(n):
                    pos+=1
                    token=secrets.token_hex(16)
                    conn.execute("INSERT INTO diagnostic_roster(series_id,group_id,position,pseudonym) VALUES (%s,%s,%s,%s)",(sid,gid,pos,token))
                    conn.execute("INSERT INTO diagnostic_languages(pseudonym,subject_id) VALUES (%s,%s)",(token,sub))
        created=[]
        for p,subject_id,code,duration in validated:
            title=f"{body.title.strip()[:120]} - {code} - Parte {p.part_number}"
            campaign=conn.execute("""INSERT INTO evaluation_campaigns(year_id,subject_id,exam_version_id,owner_id,title,duration_minutes,mode,series_id,day_number,part_number)
                VALUES (%s,%s,%s,%s,%s,%s,'faithful',%s,%s,%s) RETURNING id""",(year[0],subject_id,p.exam_version_id,user["id"],title,duration,sid,p.day_number,p.part_number)).fetchone()[0]
            convocation_ids=[]
            for g in p.groups:
                if distribution and subject_id in languages and not distribution[g.group_id].counts[subject_id]:continue
                cid=conn.execute("""INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,duration_minutes,exam_version_id,campaign_id,purpose)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(g.group_id,subject_id,user["id"],title,f"Parte {p.part_number}",g.scheduled_at,duration,p.exam_version_id,campaign,body.purpose)).fetchone()[0]
                convocation_ids.append(cid)
            created.append({"day_number":p.day_number,"part_number":p.part_number,"campaign_id":campaign,"convocation_ids":convocation_ids})
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"diagnostic_series_created:{sid}:teacher:{user['id']}",))
    return {"id":sid,"parts":created}

@router.get("/diagnostic-series")
def diagnostic_series_list(response:Response,limit:int=Query(default=25,ge=1,le=100),offset:int=Query(default=0,ge=0),user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"series":conn.execute("""SELECT d.id,d.title,d.year_id,d.minimum_break_minutes,
            (SELECT count(*) FROM evaluation_campaigns e WHERE e.series_id=d.id) AS part_count,
            (SELECT count(*) FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id WHERE e.series_id=d.id) AS convocation_count
            FROM diagnostic_series d WHERE d.owner_id=%s ORDER BY d.id DESC LIMIT %s OFFSET %s""",(user["id"],limit,offset)).fetchall()}

@router.get("/diagnostic-series/{series_id}")
def diagnostic_series_detail(series_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        series=conn.execute("SELECT id,title,year_id,minimum_break_minutes FROM diagnostic_series WHERE id=%s AND owner_id=%s",(series_id,user["id"])).fetchone()
        if not series:raise HTTPException(404,"Serie no disponible")
        parts=conn.execute("""SELECT e.id AS campaign_id,e.day_number,e.part_number,e.duration_minutes,e.exam_version_id,s.code AS subject_code,s.name AS subject_name,m.title AS model_title
            FROM evaluation_campaigns e JOIN subjects s ON s.id=e.subject_id JOIN exam_versions v ON v.id=e.exam_version_id JOIN exam_models m ON m.id=v.model_id
            WHERE e.series_id=%s ORDER BY e.day_number,e.part_number""",(series_id,)).fetchall()
        convocations=conn.execute("""SELECT c.id,c.campaign_id,c.group_id,g.name AS group_name,c.scheduled_at,c.status,c.purpose,
            (SELECT count(*) FROM diagnostic_seats ds WHERE ds.convocation_id=c.id) AS roster_count,
            (SELECT count(*) FROM participants p WHERE p.convocation_id=c.id) AS participant_count,
            (SELECT count(*) FROM participants p WHERE p.convocation_id=c.id AND p.submitted_at IS NOT NULL) AS submitted_count
            FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id JOIN training_groups g ON g.id=c.group_id
            WHERE e.series_id=%s ORDER BY g.name,c.id""",(series_id,)).fetchall()
        for part in parts:
            part["convocations"]=[c for c in convocations if c["campaign_id"]==part["campaign_id"]]
        return {"series":series,"parts":parts}

class RosterInput(BaseModel):
    count:int=Field(ge=1,le=1000)

@router.put("/diagnostic-series/{series_id}/groups/{group_id}/roster")
def prepare_roster(series_id:int,group_id:int,body:RosterInput,user=Depends(manager)):
    import secrets
    from timing import authorize_capacity
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        group=conn.execute("""SELECT g.capacity,i.ordinary_capacity,i.administrative_capacity,g.exceptional_authorized
            FROM training_groups g CROSS JOIN institution i
            WHERE g.id=%s AND i.id=1 FOR SHARE OF g,i""",(group_id,)).fetchone()
        series=conn.execute("SELECT id FROM diagnostic_series WHERE id=%s AND owner_id=%s FOR UPDATE",(series_id,user["id"])).fetchone()
        if not series or not group or not conn.execute("""SELECT 1 FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id
            WHERE e.series_id=%s AND c.group_id=%s""",(series_id,group_id)).fetchone():
            raise HTTPException(404,"Grupo de la serie no disponible")
        try:authorize_capacity(body.count,group[0],ordinary=group[1],administrative=group[2],exceptional_authorized=group[3])
        except ValueError as exc:raise HTTPException(422,str(exc)) from exc
        existing=conn.execute("SELECT count(*) FROM diagnostic_roster WHERE series_id=%s AND group_id=%s",(series_id,group_id)).fetchone()[0]
        if existing:
            if existing!=body.count:raise HTTPException(409,"Censo establecido; no renumere participantes")
            return {"count":existing,"created":False}
        if conn.execute("""SELECT 1 FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id
            WHERE e.series_id=%s AND c.group_id=%s AND (c.status<>'draft' OR EXISTS(SELECT 1 FROM participants p WHERE p.convocation_id=c.id))""",(series_id,group_id)).fetchone():
            raise HTTPException(409,"El censo debe prepararse antes de distribuir credenciales")
        for pos in range(1,body.count+1):
            conn.execute("INSERT INTO diagnostic_roster(series_id,group_id,position,pseudonym) VALUES (%s,%s,%s,%s)",(series_id,group_id,pos,secrets.token_hex(16)))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"roster_created:{series_id}:{group_id}:teacher:{user['id']}",))
    return {"count":body.count,"created":True}

@router.get("/diagnostic-series/{series_id}/groups/{group_id}/roster")
def roster_matrix(series_id:int,group_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        if not conn.execute("""SELECT 1 FROM diagnostic_series d JOIN evaluation_campaigns e ON e.series_id=d.id
            JOIN convocations c ON c.campaign_id=e.id WHERE d.id=%s AND d.owner_id=%s AND c.group_id=%s""",(series_id,user["id"],group_id)).fetchone():
            raise HTTPException(404,"Grupo de la serie no disponible")
        parts=conn.execute("""SELECT c.id,e.day_number,e.part_number,s.code AS subject_code,c.status
            FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id JOIN subjects s ON s.id=e.subject_id
            WHERE e.series_id=%s AND c.group_id=%s ORDER BY e.day_number,e.part_number""",(series_id,group_id)).fetchall()
        rows=conn.execute("""SELECT r.position,c.id AS convocation_id,
            CASE WHEN ds.position IS NULL THEN 'not_applicable' WHEN p.position IS NULL THEN 'not_prepared'
                 WHEN p.absent THEN 'absent'
                 WHEN p.submitted_at IS NOT NULL THEN COALESCE(p.finish_reason,'submitted')
                 WHEN p.paused_at IS NOT NULL THEN 'paused'
                 WHEN p.resume_remaining_seconds IS NOT NULL THEN 'awaiting_reconnection'
                 WHEN p.started_at IS NOT NULL THEN 'started'
                 WHEN c.status='closed' THEN 'not_started_closed'
                 ELSE 'not_started' END AS attendance
            FROM diagnostic_roster r JOIN evaluation_campaigns e ON e.series_id=r.series_id
            JOIN convocations c ON c.campaign_id=e.id AND c.group_id=r.group_id
            LEFT JOIN diagnostic_seats ds ON ds.convocation_id=c.id AND ds.position=r.position
            LEFT JOIN participants p ON p.convocation_id=c.id AND p.roster_pseudonym=r.pseudonym
            WHERE r.series_id=%s AND r.group_id=%s ORDER BY r.position,e.day_number,e.part_number""",(series_id,group_id)).fetchall()
        return {"parts":parts,"attendance":rows}

@router.get("/{campaign_id}")
def detail(campaign_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT * FROM evaluation_campaigns WHERE id=%s AND owner_id=%s",(campaign_id,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Campaña no disponible")
        groups=conn.execute("SELECT c.id,c.group_id,g.name AS group_name,c.scheduled_at,c.status,c.duration_minutes,c.exam_version_id,c.purpose FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE c.campaign_id=%s ORDER BY g.name",(campaign_id,)).fetchall()
        return {"campaign":row,"convocations":groups}
@router.post("",status_code=201)
def create(body:Campaign,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        conn.execute("SELECT pg_advisory_xact_lock(27002027)")
        year=conn.execute("SELECT id FROM academic_years WHERE active").fetchone()
        if not year:raise HTTPException(422,"Curso activo obligatorio")
        model=conn.execute("SELECT m.subject_id,v.content FROM exam_versions v JOIN exam_models m ON m.id=v.model_id JOIN subjects s ON s.id=m.subject_id WHERE v.id=%s AND s.active FOR UPDATE OF v",(body.exam_version_id,)).fetchone()
        if not model:raise HTTPException(422,"Modelo no disponible")
        check_purpose(conn,body.exam_version_id,model[1],body.purpose)
        policy=model[1].get("evaluation")
        if not policy or policy.get("mode") not in ("faithful","training"):raise HTTPException(422,"Modelo con política de evaluación versionada obligatorio")
        duration=policy["duration_minutes"]
        ids=[g.group_id for g in body.groups]
        if conn.execute("SELECT count(*) FROM training_groups WHERE year_id=%s AND id=ANY(%s)",(year[0],ids)).fetchone()[0]!=len(ids):raise HTTPException(422,"Todos los grupos deben pertenecer al curso activo")
        grade=model[1].get("grade_code")
        if grade is not None and conn.execute("SELECT count(*) FROM training_groups WHERE id=ANY(%s) AND grade_code=%s",(ids,grade)).fetchone()[0]!=len(ids):
            raise HTTPException(422,"El modelo es incompatible con el nivel educativo de uno o más grupos")
        campaign=conn.execute("INSERT INTO evaluation_campaigns(year_id,subject_id,exam_version_id,owner_id,title,duration_minutes,mode) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id",(year[0],model[0],body.exam_version_id,user["id"],body.title.strip(),duration,policy["mode"])).fetchone()[0]
        created=[]
        for g in body.groups:
            cid=conn.execute("INSERT INTO convocations(group_id,subject_id,created_by,title,part,scheduled_at,duration_minutes,exam_version_id,campaign_id,purpose) VALUES (%s,%s,%s,%s,'Prueba completa',%s,%s,%s,%s,%s) RETURNING id",(g.group_id,model[0],user["id"],body.title.strip(),g.scheduled_at,duration,body.exam_version_id,campaign,body.purpose)).fetchone()[0]
            created.append(cid)
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"campaign_created:{campaign}:teacher:{user['id']}",))
    return {"id":campaign,"convocation_ids":created,"duration_minutes":duration,"mode":policy["mode"]}
