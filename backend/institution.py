from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from psycopg.rows import dict_row
from psycopg.errors import UniqueViolation, ForeignKeyViolation
import psycopg
from typing import Literal
from timing import authorize_capacity
from security import require_admin

router=APIRouter(prefix="/api/admin/institution", dependencies=[Depends(require_admin)])

class InstitutionInput(BaseModel):
    name: str = Field(min_length=1,max_length=200)
    code: str = Field(max_length=30)
    locality: str = Field(max_length=120)
    province: str = Field(max_length=120)
    contact_email: str = Field(max_length=254)

class YearInput(BaseModel):
    start_year: int = Field(ge=2000,le=2200)

class SubjectInput(BaseModel):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]{1,23}$")
    name: str = Field(min_length=1,max_length=120)
    language: str | None = Field(default=None,max_length=35,pattern=r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")

GradeCode = Literal['primary_1','primary_2','primary_3','primary_4','primary_5','primary_6','eso_1','eso_2','eso_3','eso_4','bach_1','bach_2','other']

class GroupInput(BaseModel):
    grade_code: GradeCode | None = None
    year_id: int
    name: str = Field(min_length=1,max_length=100)
    capacity: int | None = Field(default=None,ge=1,le=2147483647)
    capacity_reason: Literal['administrative','force_majeure','singularity'] | None = None

class CapacityPolicy(BaseModel):
    ordinary_capacity: int = Field(ge=1,le=2147483647)
    administrative_capacity: int = Field(ge=1,le=2147483647)

class GroupCapacity(BaseModel):
    capacity: int = Field(ge=1,le=2147483647)
    capacity_reason: Literal['administrative','force_majeure','singularity'] | None = None

def capacity_values(conn,capacity,reason):
    ordinary,administrative=conn.execute('SELECT ordinary_capacity,administrative_capacity FROM institution WHERE id=1 FOR UPDATE').fetchone()
    count=ordinary if capacity is None else capacity
    exceptional=reason in ('force_majeure','singularity')
    try:category=authorize_capacity(count,count,exceptional_authorized=exceptional,ordinary=ordinary,administrative=administrative)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    return count,category=='exceptional',reason if category=='exceptional' else 'administrative' if category=='administrative' else None

def audit(conn,event):
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(event,))

@router.get("/maintenance")
def maintenance_status(response:Response):
    """Read-only operational indicators; never return connection details or user data."""
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(connect_timeout=3) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '3000ms'")
        revisions=[row[0] for row in conn.execute("SELECT version_num FROM alembic_version ORDER BY version_num").fetchall()]
        size=conn.execute("SELECT pg_database_size(current_database())").fetchone()[0]
        open_count=conn.execute("SELECT count(*) FROM convocations WHERE status='open'").fetchone()[0]
        active_years=conn.execute("SELECT count(*) FROM academic_years WHERE active").fetchone()[0]
    return {"database":"available","schema_revisions":revisions,"database_bytes":size,
            "open_convocations":open_count,"active_academic_years":active_years,
            "backup_status":"not_verified","restore_method":"server_console","read_only":True}

@router.get("/retention-inventory")
def retention_inventory(response:Response):
    """Aggregate inventory only; no policy, identifiers, payloads or deletion."""
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(connect_timeout=3,row_factory=dict_row) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '3000ms'")
        years=conn.execute("""SELECT y.start_year,y.active,
            count(DISTINCT c.id) FILTER (WHERE c.status='open') AS open_convocations,
            count(DISTINCT c.id) FILTER (WHERE c.status='closed') AS closed_convocations,
            count(DISTINCT c.id) FILTER (WHERE c.status='draft') AS draft_convocations,
            count(DISTINCT c.id) FILTER (WHERE c.status='cancelled') AS cancelled_convocations,
            count(p.position) AS participants
            FROM academic_years y LEFT JOIN training_groups g ON g.year_id=y.id
            LEFT JOIN convocations c ON c.group_id=g.id
            LEFT JOIN participants p ON p.convocation_id=c.id
            GROUP BY y.id,y.start_year,y.active ORDER BY y.start_year DESC""").fetchall()
        counts=conn.execute("""SELECT
            (SELECT count(*) FROM admin_sessions WHERE expires_at<=now()) AS expired_admin_sessions,
            (SELECT count(*) FROM teacher_sessions WHERE expires_at<=now()) AS expired_teacher_sessions,
            (SELECT count(*) FROM student_sessions WHERE expires_at<=now()) AS expired_student_sessions,
            (SELECT count(*) FROM teachers WHERE activation_hash IS NOT NULL AND activation_expires<=now()) AS expired_activations,
            (SELECT count(*) FROM student_answers) AS answers,
            (SELECT count(*) FROM correction_items) AS correction_items,
            (SELECT count(*) FROM grouped_correction_items) AS grouped_correction_items,
            (SELECT count(*) FROM ai_correction_proposals) AS ai_proposals,
            (SELECT count(*) FROM report_drafts) AS report_drafts,
            (SELECT count(*) FROM diagnostic_roster) AS roster_entries,
            (SELECT count(*) FROM security_audit) AS audit_events""").fetchone()
    return {"read_only":True,"policy_configured":False,"deletion_enabled":False,
            "years":years,"counts":counts}

@router.get("")
def get_config():
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"institution":conn.execute("SELECT name,code,locality,province,contact_email,ordinary_capacity,administrative_capacity,default_duration_minutes,default_visual_template FROM institution WHERE id=1").fetchone(),
                "years":conn.execute("""SELECT y.*,
                    (SELECT count(*) FROM training_groups g WHERE g.year_id=y.id) AS group_count,
                    (SELECT count(*) FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE g.year_id=y.id AND c.status='draft') AS draft_count,
                    (SELECT count(*) FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE g.year_id=y.id AND c.status='open') AS open_count,
                    (SELECT count(*) FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE g.year_id=y.id AND c.status='closed') AS closed_count
                    FROM academic_years y ORDER BY y.start_year DESC""").fetchall(),
                "subjects":conn.execute("SELECT * FROM subjects ORDER BY id").fetchall(),
                "groups":conn.execute("SELECT * FROM training_groups ORDER BY year_id,name").fetchall()}

@router.put("")
def update_config(body:InstitutionInput):
    if not body.name.strip():
        raise HTTPException(422,"Nombre obligatorio")
    with psycopg.connect() as conn:
        conn.execute("UPDATE institution SET name=%s,code=%s,locality=%s,province=%s,contact_email=%s WHERE id=1",
                     tuple(v.strip() for v in (body.name,body.code,body.locality,body.province,body.contact_email)))
        audit(conn,"institution_updated")
    return {"ok":True}

@router.post("/years",status_code=201)
def add_year(body:YearInput):
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO academic_years(start_year,active) VALUES (%s,false) RETURNING id",(body.start_year,)).fetchone()
            audit(conn,"academic_year_created")
        return {"id":row[0]}
    except UniqueViolation:
        raise HTTPException(409,"Curso existente")

@router.put("/years/{year_id}/activate")
def activate_year(year_id:int):
    with psycopg.connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(27002027)")
        if not conn.execute("SELECT 1 FROM academic_years WHERE id=%s",(year_id,)).fetchone():
            raise HTTPException(404,"Curso inexistente")
        previous=conn.execute("SELECT id FROM academic_years WHERE active").fetchone()
        if previous and previous[0]==year_id:return {"ok":True}
        if conn.execute("""SELECT 1 FROM convocations c JOIN training_groups g ON g.id=c.group_id
            WHERE g.year_id<>%s AND c.status='open' LIMIT 1""",(year_id,)).fetchone():
            raise HTTPException(409,"Cierre las convocatorias abiertas de otros cursos antes de activar este curso")
        conn.execute("UPDATE academic_years SET active=false WHERE active")
        conn.execute("UPDATE academic_years SET active=true WHERE id=%s",(year_id,))
        audit(conn,"academic_year_activated")
        audit(conn,f"academic_year_transition:{previous[0] if previous else 'none'}:{year_id}")
    return {"ok":True}

@router.post("/subjects",status_code=201)
def add_subject(body:SubjectInput):
    if not body.name.strip():
        raise HTTPException(422,"Nombre obligatorio")
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO subjects(code,name,language,active) VALUES (%s,%s,%s,true) RETURNING id",(body.code,body.name.strip(),body.language)).fetchone()
            audit(conn,"subject_created")
        return {"id":row[0]}
    except UniqueViolation:
        raise HTTPException(409,"Código existente")

class SubjectState(BaseModel):
    model_config={"extra":"forbid","strict":True}
    active:bool

@router.put("/subjects/{subject_id}/state")
def update_subject_state(subject_id:int,body:SubjectState):
    """Retire a catalogue entry without changing its historical identity."""
    with psycopg.connect() as conn:
        old=conn.execute("SELECT active FROM subjects WHERE id=%s FOR UPDATE",(subject_id,)).fetchone()
        if not old:raise HTTPException(404,"Materia inexistente")
        if old[0]==body.active:return {"ok":True}
        if not body.active and conn.execute("SELECT 1 FROM convocations WHERE subject_id=%s AND status IN ('draft','open') LIMIT 1",(subject_id,)).fetchone():
            raise HTTPException(409,"Finalice o retire las convocatorias pendientes antes de desactivar la materia")
        conn.execute("UPDATE subjects SET active=%s WHERE id=%s",(body.active,subject_id))
        audit(conn,f"subject_state_updated:{subject_id}:{'active' if body.active else 'inactive'}")
    return {"ok":True}

@router.post("/groups",status_code=201)
def add_group(body:GroupInput):
    if not body.name.strip():
        raise HTTPException(422,"Nombre obligatorio")
    try:
        with psycopg.connect() as conn:
            capacity,exceptional,reason=capacity_values(conn,body.capacity,body.capacity_reason)
            row=conn.execute("INSERT INTO training_groups(year_id,name,capacity,exceptional_authorized,capacity_reason,grade_code) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",(body.year_id,body.name.strip(),capacity,exceptional,reason,body.grade_code)).fetchone()
            audit(conn,f"training_group_created:{row[0]}:capacity:{capacity}:reason:{reason}")
        return {"id":row[0]}
    except UniqueViolation:
        raise HTTPException(409,"Grupo existente en ese curso")
    except ForeignKeyViolation:
        raise HTTPException(404,"Curso inexistente")

class GroupBatchInput(BaseModel):
    model_config={"extra":"forbid","str_strip_whitespace":True}
    year_id:int=Field(gt=0)
    grade_code:GradeCode
    names:list[str]=Field(min_length=1,max_length=26)
    capacity:int|None=Field(default=None,ge=1,le=2147483647)
    capacity_reason:Literal["administrative","force_majeure","singularity"]|None=None

@router.post("/groups/batch",status_code=201)
def add_groups_batch(body:GroupBatchInput):
    names=[name.strip() for name in body.names]
    if any(not name or len(name)>100 for name in names):
        raise HTTPException(422,"Cada nombre debe contener entre 1 y 100 caracteres")
    if len({name.casefold() for name in names})!=len(names):
        raise HTTPException(422,"Hay nombres repetidos en el lote")
    try:
        with psycopg.connect() as conn:
            capacity,exceptional,reason=capacity_values(conn,body.capacity,body.capacity_reason)
            if not conn.execute("SELECT id FROM academic_years WHERE id=%s FOR UPDATE",(body.year_id,)).fetchone():
                raise HTTPException(404,"Curso inexistente")
            existing={row[0].casefold() for row in conn.execute("SELECT name FROM training_groups WHERE year_id=%s",(body.year_id,)).fetchall()}
            if any(name.casefold() in existing for name in names):
                raise HTTPException(409,"Al menos un grupo ya existe en ese curso; no se ha creado el lote")
            ids=[]
            for name in names:
                row=conn.execute("""INSERT INTO training_groups(year_id,name,capacity,exceptional_authorized,capacity_reason,grade_code)
                    VALUES (%s,%s,%s,%s,%s,%s) RETURNING id""",(body.year_id,name,capacity,exceptional,reason,body.grade_code)).fetchone()
                ids.append(row[0])
                audit(conn,f"training_group_created:{row[0]}:capacity:{capacity}:reason:{reason}")
            audit(conn,f"training_group_batch_created:{body.year_id}:{body.grade_code}:{len(ids)}")
        return {"ids":ids,"created":len(ids)}
    except UniqueViolation:
        raise HTTPException(409,"Grupo existente en ese curso; no se ha creado el lote")
    except ForeignKeyViolation:
        raise HTTPException(404,"Curso inexistente")

@router.put("/capacity-policy")
def update_capacity_policy(body:CapacityPolicy):
    if body.administrative_capacity<body.ordinary_capacity:
        raise HTTPException(422,"La capacidad administrativa debe cubrir la ordinaria")
    with psycopg.connect() as conn:
        conn.execute("SELECT id FROM institution WHERE id=1 FOR UPDATE")
        if conn.execute("SELECT 1 FROM training_groups WHERE capacity>%s AND NOT exceptional_authorized LIMIT 1",(body.administrative_capacity,)).fetchone():
            raise HTTPException(409,"Existen grupos sin autorización excepcional por encima del nuevo umbral")
        conn.execute("UPDATE institution SET ordinary_capacity=%s,administrative_capacity=%s WHERE id=1",(body.ordinary_capacity,body.administrative_capacity))
        audit(conn,f"capacity_policy_updated:{body.ordinary_capacity}:{body.administrative_capacity}")
    return {"ok":True}

@router.put("/groups/{group_id}/capacity")
def update_group_capacity(group_id:int,body:GroupCapacity):
    with psycopg.connect() as conn:
        capacity,exceptional,reason=capacity_values(conn,body.capacity,body.capacity_reason)
        old=conn.execute("SELECT capacity FROM training_groups WHERE id=%s FOR UPDATE",(group_id,)).fetchone()
        if not old:raise HTTPException(404,"Grupo inexistente")
        if conn.execute("""SELECT 1 FROM convocations c JOIN participants p ON p.convocation_id=c.id
            WHERE c.group_id=%s AND c.status IN ('draft','open') AND p.position>%s LIMIT 1""",(group_id,capacity)).fetchone():
            raise HTTPException(409,"La capacidad no puede reducirse por debajo de las plazas existentes")
        conn.execute("UPDATE training_groups SET capacity=%s,exceptional_authorized=%s,capacity_reason=%s WHERE id=%s",(capacity,exceptional,reason,group_id))
        audit(conn,f"group_capacity_updated:{group_id}:{old[0]}:{capacity}:{reason}")
    return {"ok":True}


class GroupGrade(BaseModel):
    grade_code: GradeCode

@router.put("/groups/{group_id}/grade")
def update_group_grade(group_id:int,body:GroupGrade):
    with psycopg.connect() as conn:
        old=conn.execute("SELECT grade_code FROM training_groups WHERE id=%s FOR UPDATE",(group_id,)).fetchone()
        if not old:raise HTTPException(404,"Grupo inexistente")
        if old[0]==body.grade_code:return {"ok":True}
        if old[0] is not None and conn.execute("SELECT 1 FROM convocations WHERE group_id=%s LIMIT 1",(group_id,)).fetchone():
            raise HTTPException(409,"No se puede cambiar el nivel de un grupo ya clasificado con convocatorias")
        if conn.execute("""SELECT 1 FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id
            WHERE c.group_id=%s AND v.content->>'grade_code' IS NOT NULL AND v.content->>'grade_code'<>%s LIMIT 1""",(group_id,body.grade_code)).fetchone():
            raise HTTPException(409,"El nivel es incompatible con un examen vinculado")
        conn.execute("UPDATE training_groups SET grade_code=%s WHERE id=%s",(body.grade_code,group_id))
        audit(conn,f"group_grade_updated:{group_id}:{old[0]}:{body.grade_code}")
    return {"ok":True}

class InstitutionDefaults(BaseModel):
    model_config={"extra":"forbid","strict":True}
    default_duration_minutes:int=Field(ge=5,le=240)
    default_visual_template:Literal["classic","modern"]

@router.put("/defaults")
def update_defaults(body:InstitutionDefaults):
    with psycopg.connect() as conn:
        conn.execute("UPDATE institution SET default_duration_minutes=%s,default_visual_template=%s WHERE id=1",(body.default_duration_minutes,body.default_visual_template))
        audit(conn,f"institution_defaults_updated:{body.default_duration_minutes}:{body.default_visual_template}")
    return {"ok":True}


class GroupCsvInput(BaseModel):
    model_config={"extra":"forbid"}
    year_id:int=Field(gt=0)
    csv_text:str=Field(min_length=1,max_length=65536)

def parse_group_csv(body:GroupCsvInput):
    import csv,io,re
    from pydantic import ValidationError
    raw=body.csv_text.removeprefix("\ufeff")
    if len(raw.encode("utf-8"))>65536 or "\x00" in raw:
        raise HTTPException(422,"CSV superior a 64 KiB o con caracteres incompatibles")
    expected=["nombre","nivel","capacidad","motivo"]
    delimiter=";" if raw.splitlines()[0].count(";")==3 else ","
    rows=[]
    seen=set()
    try:
        reader=csv.reader(io.StringIO(raw,newline=""),delimiter=delimiter,strict=True)
        if [x.strip() for x in next(reader,[])]!=expected:
            raise HTTPException(422,"Cabecera obligatoria: nombre;nivel;capacidad;motivo")
        for cells in reader:
            number=reader.line_num
            if not any(x.strip() for x in cells):continue
            if len(rows)>=200:raise HTTPException(422,"Máximo 200 grupos por CSV")
            if len(cells)!=4:raise HTTPException(422,f"Línea {number}: se requieren cuatro columnas")
            name,grade,capacity,reason=(x.strip() for x in cells)
            if not name or len(name)>100 or any(ord(ch)<32 for ch in name) or name[0] in "=+-@":
                raise HTTPException(422,f"Línea {number}: nombre de grupo incompatible")
            if name.casefold() in seen:raise HTTPException(422,f"Línea {number}: grupo repetido en el archivo")
            if capacity and not re.fullmatch(r"[0-9]{1,10}",capacity):raise HTTPException(422,f"Línea {number}: capacidad entera positiva obligatoria")
            try:
                entry=GroupInput(year_id=body.year_id,name=name,grade_code=grade,capacity=int(capacity) if capacity else None,capacity_reason=reason or None)
            except ValidationError as exc:
                raise HTTPException(422,f"Línea {number}: revise nivel, capacidad y motivo") from exc
            seen.add(name.casefold())
            rows.append((number,entry))
    except csv.Error as exc:
        raise HTTPException(422,"CSV mal formado; revise las comillas y separadores") from exc
    if not rows:raise HTTPException(422,"El CSV no contiene grupos")
    return rows

@router.post("/groups/import-csv")
def import_group_csv(body:GroupCsvInput,response:Response,confirm:bool=False):
    rows=parse_group_csv(body)
    response.headers["Cache-Control"]="no-store"
    try:
        with psycopg.connect() as conn:
            if confirm:
                conn.execute("SELECT id FROM institution WHERE id=1 FOR UPDATE")
            else:
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            policy=conn.execute("SELECT ordinary_capacity,administrative_capacity FROM institution WHERE id=1").fetchone()
            if not conn.execute("SELECT id FROM academic_years WHERE id=%s"+(" FOR UPDATE" if confirm else ""),(body.year_id,)).fetchone():
                raise HTTPException(404,"Curso inexistente")
            existing={r[0].casefold() for r in conn.execute("SELECT name FROM training_groups WHERE year_id=%s",(body.year_id,)).fetchall()}
            preview=[]
            for line,g in rows:
                if g.name.casefold() in existing:raise HTTPException(409,f"Línea {line}: el grupo ya existe en este curso")
                count=policy[0] if g.capacity is None else g.capacity
                try:category=authorize_capacity(count,count,exceptional_authorized=g.capacity_reason in ("force_majeure","singularity"),ordinary=policy[0],administrative=policy[1])
                except ValueError as exc:raise HTTPException(422,f"Línea {line}: capacidad no autorizada") from exc
                reason=g.capacity_reason if category=="exceptional" else "administrative" if category=="administrative" else None
                preview.append({"line":line,"name":g.name,"grade_code":g.grade_code,"capacity":count,"capacity_reason":reason,"exceptional_authorized":category=="exceptional"})
            ids=[]
            if confirm:
                for g in preview:
                    ident=conn.execute("INSERT INTO training_groups(year_id,name,grade_code,capacity,capacity_reason,exceptional_authorized) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",(body.year_id,g["name"],g["grade_code"],g["capacity"],g["capacity_reason"],g["exceptional_authorized"])).fetchone()[0]
                    ids.append(ident)
                    audit(conn,f"training_group_created:{ident}:capacity:{g['capacity']}:reason:{g['capacity_reason']}")
                audit(conn,f"training_group_csv_imported:{body.year_id}:{len(ids)}")
        return {"persisted":confirm,"year_id":body.year_id,"groups":preview,"created":len(ids),"ids":ids}
    except UniqueViolation as exc:
        raise HTTPException(409,"Grupo duplicado; no se ha creado ningún grupo del lote") from exc


def group_structure_rows(conn,year_id:int|None):
    if year_id is None:
        return [("2.º ESO A","eso_2",None,None),("2.º ESO B","eso_2",None,None)]
    if not conn.execute("SELECT id FROM academic_years WHERE id=%s",(year_id,)).fetchone():
        raise HTTPException(404,"Curso inexistente")
    rows=conn.execute("SELECT name,grade_code,capacity,capacity_reason FROM training_groups WHERE year_id=%s ORDER BY grade_code,name",(year_id,)).fetchall()
    if any(not r[1] for r in rows):
        raise HTTPException(422,"Clasifique todos los grupos antes de exportar una estructura reutilizable")
    if len(rows)>200:
        raise HTTPException(422,"La estructura supera el límite de 200 grupos por archivo")
    if any(not r[0].strip() or r[0].strip()[0] in "=+-@" or any(ord(ch)<32 for ch in r[0]) for r in rows):
        raise HTTPException(422,"Revise los nombres incompatibles antes de exportar")
    return rows

@router.get("/groups/structure-template")
def download_group_structure(format:Literal["csv","xlsx"]="csv",year_id:int|None=None):
    import csv,io
    columns=("nombre","nivel","capacidad","motivo")
    with psycopg.connect() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        rows=group_structure_rows(conn,year_id)
    stem="plantilla-grupos" if year_id is None else f"grupos-curso-{year_id}"
    headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":f'attachment; filename="{stem}.{format}"'}
    if format=="csv":
        out=io.StringIO(newline="")
        writer=csv.writer(out,delimiter=";",lineterminator="\r\n")
        writer.writerow(columns)
        writer.writerows(rows)
        data=out.getvalue().encode("utf-8-sig")
        if len(data)>65536:raise HTTPException(422,"CSV superior a 64 KiB")
        return Response(content=data,media_type="text/csv; charset=utf-8",headers=headers)
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    from typing import get_args
    wb=Workbook()
    ws=wb.active
    ws.title="Grupos"
    ws.append(columns)
    for row in rows:ws.append(row)
    for cell in ws[1]:
        cell.font=Font(bold=True,color="FFFFFF")
        cell.fill=PatternFill("solid",fgColor="20543B")
    for letter,width in zip("ABCD",(32,22,16,24)):
        ws.column_dimensions[letter].width=width
    ws.freeze_panes="A2"
    ws.auto_filter.ref=ws.dimensions
    for target,formula in (("B2:B201",'"'+",".join(get_args(GradeCode))+'"'),("D2:D201",'"administrative,force_majeure,singularity"')):
        validation=DataValidation(type="list",formula1=formula,allow_blank=target.startswith("D"),showErrorMessage=True)
        ws.add_data_validation(validation)
        validation.add(target)
    stream=io.BytesIO()
    wb.save(stream)
    wb.close()
    return Response(content=stream.getvalue(),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers=headers)

class LocalAiPolicy(BaseModel):
    enabled:bool
    correction:bool
    models:list[str]=Field(max_length=20)

@router.get("/ollama")
def read_ollama(response:Response,check:bool=False):
    from ai_provider import deployment,settings,check_catalog
    import os
    response.headers["Cache-Control"]="no-store"
    base=deployment()
    if not base:return {"configured":False}
    active,correction=settings()
    return {"configured":True,"enabled":bool(active),"correction":correction,
            "canCorrect":os.getenv("SIMU_AI_CORRECTION_ENABLED","").lower() in ("1","true"),
            "models":active["models"] if active else [],"allowed":base["models"],
            "catalog":check_catalog(base)["models"] if check else None}

@router.put("/ollama")
def save_ollama(body:LocalAiPolicy):
    from ai_provider import deployment
    import os
    base=deployment()
    if not base:raise HTTPException(409,"Ollama no está habilitado en el servidor")
    if body.correction and (not body.enabled or os.getenv("SIMU_AI_CORRECTION_ENABLED","").lower() not in ("1","true")):
        raise HTTPException(422,"Corrección no habilitada")
    if (body.enabled and not body.models) or not set(body.models)<=set(base["models"]):
        raise HTTPException(422,"Seleccione modelos autorizados")
    with psycopg.connect() as conn:
        conn.execute("""INSERT INTO ollama_policy VALUES(1,%s,%s,%s)
          ON CONFLICT(id) DO UPDATE SET enabled=excluded.enabled,correction=excluded.correction,models=excluded.models""",
          (body.enabled,body.correction,body.models))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"admin_ollama:{body.enabled}:{body.correction}",))
    return {"ok":True}
