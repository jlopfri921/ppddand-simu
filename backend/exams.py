import psycopg
from typing import Literal
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response,Request
from pydantic import BaseModel,Field,model_validator
from teachers import require_roles, owned_draft, recheck_teacher_write
from institution import GradeCode

router=APIRouter(prefix="/api/teacher")
manager=require_roles("manager")
class SelectVersion(BaseModel):
    exam_version_id:int=Field(gt=0)

@router.get("/exam-models")
def models(response:Response,subject_id:int|None=None,published_only:bool=False,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("SELECT m.id,m.subject_id,m.code,m.title,v.content->>'grade_code' AS grade_code,v.content->>'visual_template' AS visual_template,v.id AS version_id,v.version,v.content->>'review_status' AS review_status,v.content->'evaluation'->>'mode' AS evaluation_mode,(v.content->'evaluation'->>'duration_minutes')::integer AS duration_minutes,v.content->'listening'->>'mode' AS listening_mode,jsonb_array_length(v.content->'questions') AS question_count,COALESCE(p.status,'technical_only') AS publication_status FROM exam_models m JOIN exam_versions v ON v.model_id=m.id LEFT JOIN LATERAL (SELECT status FROM exam_publication_events WHERE version_id=v.id ORDER BY id DESC LIMIT 1) p ON true WHERE (%s::integer IS NULL OR m.subject_id=%s::integer) AND (NOT %s OR p.status='published') ORDER BY m.code,v.version DESC",(subject_id,subject_id,published_only)).fetchall()
        return {"models":rows}

@router.get("/exam-models/versions/{version_id}")
def preview(version_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT m.title,m.code,v.version,v.content FROM exam_versions v JOIN exam_models m ON m.id=v.model_id WHERE v.id=%s",(version_id,)).fetchone()
        if not row: raise HTTPException(404,"Versión inexistente")
    return row

@router.put("/convocations/{cid}/exam-version")
def bind(cid:int,body:SelectVersion,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        owned_draft(conn,cid,user)
        if conn.execute("SELECT campaign_id FROM convocations WHERE id=%s",(cid,)).fetchone()[0] is not None:
            raise HTTPException(409,"La campaña fija la versión común del modelo")
        if not conn.execute("SELECT 1 FROM convocations c JOIN exam_models m ON m.subject_id=c.subject_id JOIN exam_versions v ON v.model_id=m.id WHERE c.id=%s AND v.id=%s",(cid,body.exam_version_id)).fetchone():
            raise HTTPException(422,"Modelo incompatible con la materia")
        grades=conn.execute("SELECT g.grade_code,v.content->>'grade_code' FROM convocations c JOIN training_groups g ON g.id=c.group_id CROSS JOIN exam_versions v WHERE c.id=%s AND v.id=%s",(cid,body.exam_version_id)).fetchone()
        if grades and grades[1] is not None and grades[0]!=grades[1]:
            raise HTTPException(422,"Modelo incompatible con el nivel educativo del grupo")
        conn.execute("UPDATE convocations SET exam_version_id=%s,visual_template=COALESCE((SELECT content->>'visual_template' FROM exam_versions WHERE id=%s),visual_template),duration_minutes=COALESCE((SELECT (content->\'evaluation\'->>\'duration_minutes\')::integer FROM exam_versions WHERE id=%s),duration_minutes) WHERE id=%s",(body.exam_version_id,body.exam_version_id,body.exam_version_id,cid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"exam_version_selected:{cid}:teacher:{user['id']}",))
    return {"ok":True}


from decimal import Decimal
from psycopg.types.json import Jsonb
from rubrics import Rubric

class ListeningPolicy(BaseModel):
    mode:Literal["individual","collective"]
    repetitions:int=Field(default=2,ge=1,le=5)
    reading_seconds:int=Field(default=60,ge=0,le=300)
    pause_seconds:int=Field(default=30,ge=0,le=300)
    media_ids:list[int]=Field(min_length=1,max_length=20)
    @model_validator(mode="after")
    def unique_media(self):
        if any(i<=0 for i in self.media_ids) or len(set(self.media_ids))!=len(self.media_ids):
            raise ValueError("Identificadores de audio no válidos")
        return self

class EvaluationPolicy(BaseModel):
    mode:Literal["faithful","training"]="faithful"
    profile:Literal["and-eso-2025-2026"]="and-eso-2025-2026"
    profile_version_id:int|None=Field(default=None,gt=0)
    duration_minutes:int=Field(default=60,ge=5,le=240)
    show_timer:bool=True
    show_progress:bool=True
    warning_minutes:list[int]=Field(default_factory=lambda:[10,5,1],max_length=10)
    @model_validator(mode="after")
    def check_policy(self):
        if self.mode=="faithful" and self.duration_minutes not in (30,60):
            raise ValueError("El perfil fiel admite 30 minutos por parte o 60 minutos por prueba completa")
        if any(m<=0 or m>=self.duration_minutes for m in self.warning_minutes) or len(set(self.warning_minutes))!=len(self.warning_minutes):
            raise ValueError("Avisos temporales no válidos")
        return self

def evaluation_snapshot(conn,policy,listening_modes):
    snapshot=policy.model_dump(mode="json",exclude_none=True)
    if policy.profile_version_id is None:
        return snapshot
    row=conn.execute("""SELECT v.content,v.revision,e.status FROM evaluation_profile_versions v
        JOIN LATERAL (SELECT status FROM evaluation_profile_events WHERE version_id=v.id ORDER BY id DESC LIMIT 1) e ON true
        WHERE v.id=%s""",(policy.profile_version_id,)).fetchone()
    if not row or row[2]!="approved":
        raise HTTPException(422,"Se requiere una revisión de perfil aprobada")
    from evaluation_profiles import EvaluationProfile
    profile=EvaluationProfile.model_validate(row[0])
    structure=profile.structure
    if policy.mode not in structure.modes or policy.duration_minutes not in structure.durations or any(m not in structure.listening_modes for m in listening_modes):
        raise HTTPException(422,"Modalidad, duración o escucha incompatible con el perfil")
    if policy.warning_minutes!=structure.warning_minutes or policy.show_timer!=profile.presentation.show_timer or policy.show_progress!=profile.presentation.show_progress:
        raise HTTPException(422,"Indicadores temporales incompatibles con el perfil")
    snapshot["profile"]=profile.key
    snapshot["profile_revision"]=row[1]
    snapshot["profile_snapshot"]=profile.model_dump(mode="json")
    return snapshot

@router.get("/evaluation-profiles")
def profiles(user=Depends(manager)):
    return {"profiles":[{"id":"and-eso-2025-2026","title":"Andalucía · 2.º ESO · 2025/2026","duration_minutes":60,"allowed_duration_minutes":[30,60],"part_duration_minutes":30,"complete_duration_minutes":60,"listening_mode":"collective","source":"Referencia histórica; no certificación oficial del simulador"}],"modes":["faithful","training"]}

class DataTable(BaseModel):
    caption:str=Field(min_length=1,max_length=200)
    headers:list[str]=Field(min_length=1,max_length=12)
    rows:list[list[str]]=Field(min_length=1,max_length=40)
    @model_validator(mode="after")
    def rectangular(self):
        if not self.caption.strip() or any(not h.strip() or len(h)>200 for h in self.headers):
            raise ValueError("Título y encabezados obligatorios")
        if any(len(r)!=len(self.headers) or any(len(c)>500 for c in r) for r in self.rows):
            raise ValueError("Tabla rectangular y celdas de hasta 500 caracteres")
        return self

class DataChart(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    kind:Literal["bar","line","pie"]
    unit:str=Field(default="",max_length=40)
    labels:list[str]=Field(min_length=2,max_length=12)
    values:list[float]=Field(min_length=2,max_length=12)
    @model_validator(mode="after")
    def valid_data(self):
        import math
        if not self.title.strip() or len(self.labels)!=len(self.values) or any(not x.strip() or len(x)>40 for x in self.labels):
            raise ValueError("Categorías y valores no válidos")
        if any(not math.isfinite(v) or abs(v)>1e12 for v in self.values):
            raise ValueError("Valores fuera de rango")
        if self.kind=="pie" and (min(self.values)<0 or sum(self.values)<=0):
            raise ValueError("Sectores requieren valores no negativos y total positivo")
        return self

class Geometry(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    kind:Literal["rectangle","triangle","circle","cuboid"]
    a:float=Field(gt=0,le=1000000,allow_inf_nan=False)
    b:float=Field(default=1,gt=0,le=1000000,allow_inf_nan=False)
    c:float=Field(default=1,gt=0,le=1000000,allow_inf_nan=False)
    unit:str=Field(default="cm",max_length=20)
    show_dimensions:bool=True
    alt:str=Field(min_length=1,max_length=500)

class MathExpression(BaseModel):
    kind:Literal["plain","fraction","power","root"]
    a:str=Field(min_length=1,max_length=120)
    b:str=Field(default="",max_length=120)
    @model_validator(mode="after")
    def operands(self):
        if not self.a.strip() or (self.kind in ("fraction","power") and not self.b.strip()):
            raise ValueError("Operandos obligatorios")
        return self

class OpenModel(BaseModel):
    subject_id:int=Field(gt=0)
    code:str=Field(pattern=r"^[A-Z0-9][A-Z0-9_-]{2,39}$")
    title:str=Field(min_length=1,max_length=160)
    stimulus:str=Field(min_length=1,max_length=12000)
    prompt:str=Field(min_length=1,max_length=4000)
    rubric_version_id:int=Field(gt=0)
    question_type:Literal["open_text","short_text"]="open_text"
    geometries:list[Geometry]=Field(default_factory=list,max_length=10)
    expressions:list[MathExpression]=Field(default_factory=list,max_length=20)
    charts:list[DataChart]=Field(default_factory=list,max_length=5)
    tables:list[DataTable]=Field(default_factory=list,max_length=5)
    image_ids:list[int]=Field(default_factory=list,max_length=10)
    listening:ListeningPolicy|None=None
    evaluation:EvaluationPolicy=Field(default_factory=EvaluationPolicy)
    @model_validator(mode="after")
    def check_listening(self):
        if any(i<=0 for i in self.image_ids) or len(set(self.image_ids))!=len(self.image_ids):raise ValueError("Imágenes no válidas")
        if self.evaluation.mode=="faithful" and self.listening and self.listening.mode!="collective":
            raise ValueError("El perfil fiel 2025/2026 establece escucha colectiva")
        return self

@router.post("/exam-models/open",status_code=201)
def create_open_model(body:OpenModel,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        rv=conn.execute("""SELECT v.content FROM rubric_versions v JOIN rubrics r ON r.id=v.rubric_id
           JOIN subjects s ON s.id=r.subject_id WHERE v.id=%s AND r.subject_id=%s AND s.active""",(body.rubric_version_id,body.subject_id)).fetchone()
        if not rv:raise HTTPException(422,"Rúbrica incompatible con la materia")
        if body.listening:
            count=conn.execute("SELECT count(*) FROM bank_media WHERE subject_id=%s AND mime_type IN ('audio/wav','audio/mpeg','audio/ogg') AND id=ANY(%s)",(body.subject_id,body.listening.media_ids)).fetchone()[0]
            if count!=len(body.listening.media_ids):raise HTTPException(422,"Audios incompatibles con la materia")
        images=[]
        for mid in body.image_ids:
            img=conn.execute("SELECT id,description FROM bank_media WHERE id=%s AND subject_id=%s AND mime_type IN (\'image/png\',\'image/jpeg\')",(mid,body.subject_id)).fetchone()
            if not img:raise HTTPException(422,"Imagen incompatible con la materia")
            images.append({"id":img[0],"alt":img[1]})
        rubric=Rubric.model_validate(rv[0])
        maximum=sum(c.levels[-1].points for c in rubric.criteria)
        model=conn.execute("INSERT INTO exam_models(subject_id,code,title) VALUES (%s,%s,%s) ON CONFLICT(code) DO NOTHING RETURNING id",(body.subject_id,body.code,body.title)).fetchone()
        if not model:raise HTTPException(409,"Código de modelo existente")
        content={"schema_version":1,"provenance":"teacher_original","review_status":"technical_only","stimulus":{"type":"text","text":body.stimulus},"questions":[{"id":"q1","type":body.question_type,"prompt":body.prompt,"options":[],"points":float(maximum),"rubric_version_id":body.rubric_version_id,"rubric":rubric.model_dump(mode="json")}]}
        content["stimulus"]["images"]=images
        content["stimulus"]["geometries"]=[g.model_dump(mode="json") for g in body.geometries]
        content["stimulus"]["expressions"]=[e.model_dump(mode="json") for e in body.expressions]
        content["stimulus"]["charts"]=[c.model_dump(mode="json") for c in body.charts]
        content["stimulus"]["tables"]=[t.model_dump(mode="json") for t in body.tables]
        content["evaluation"]=evaluation_snapshot(conn,body.evaluation,[body.listening.mode] if body.listening else [])
        if body.listening:content["listening"]=body.listening.model_dump(mode="json")
        vid=conn.execute("INSERT INTO exam_versions(model_id,version,content) VALUES (%s,1,%s) RETURNING id",(model[0],Jsonb(content))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"open_model_created:{model[0]}:teacher:{user['id']}",))
    return {"id":model[0],"version_id":vid}



# D18: immutable composition of existing question versions into ordered units.
class GroupedRubricInput(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    question_version_ids:list[int]=Field(min_length=2,max_length=20)
    rubric_version_id:int=Field(gt=0)
    competency_only:bool=False
    @model_validator(mode="after")
    def check_members(self):
        if not self.title.strip() or any(v<=0 for v in self.question_version_ids) or len(set(self.question_version_ids))!=len(self.question_version_ids):
            raise ValueError("Grupo de rúbrica no válido")
        return self

class UnitInput(BaseModel):
    listening:ListeningPolicy|None=None
    geometries:list[Geometry]=Field(default_factory=list,max_length=10)
    expressions:list[MathExpression]=Field(default_factory=list,max_length=20)
    charts:list[DataChart]=Field(default_factory=list,max_length=5)
    tables:list[DataTable]=Field(default_factory=list,max_length=5)
    image_ids:list[int]=Field(default_factory=list,max_length=10)
    title:str=Field(min_length=1,max_length=160)
    question_version_ids:list[int]=Field(min_length=1,max_length=100)
    weight:Decimal|None=Field(default=None,gt=0,le=100,decimal_places=2)
    grouped_rubrics:list[GroupedRubricInput]=Field(default_factory=list,max_length=20)
    points_override:dict[int,Decimal]=Field(default_factory=dict,max_length=100)
    stimulus_version_id:int|None=Field(default=None,gt=0)
    @model_validator(mode="after")
    def check_ids(self):
        if any(i<=0 for i in self.image_ids) or len(set(self.image_ids))!=len(self.image_ids):raise ValueError("Imágenes de unidad no válidas")
        if any(k not in self.question_version_ids or not v.is_finite() or v<Decimal("0.01") or v>100 or v!=v.quantize(Decimal("0.01")) for k,v in self.points_override.items()):
            raise ValueError("Puntuaciones personalizadas no válidas")
        grouped=[v for g in self.grouped_rubrics for v in g.question_version_ids]
        if any(v not in self.question_version_ids or v in self.points_override for v in grouped):
            raise ValueError("Los grupos deben pertenecer a la unidad y no tener puntuaciones individuales personalizadas")
        for i,g in enumerate(self.grouped_rubrics):
            for other in self.grouped_rubrics[:i]:
                a,b=set(g.question_version_ids),set(other.question_version_ids)
                if a & b and not (a==b and g.competency_only and other.competency_only and g.rubric_version_id!=other.rubric_version_id):
                    raise ValueError("Solo se admite solapamiento completo entre rúbricas competenciales distintas")
        if not self.title.strip() or any(v<=0 for v in self.question_version_ids) or len(set(self.question_version_ids))!=len(self.question_version_ids):
            raise ValueError("Unidad o versiones de preguntas no válidas")
        return self

class CompositeModel(BaseModel):
    visual_template:Literal["classic","modern"]|None=None
    grade_code:GradeCode|None=None
    subject_id:int=Field(gt=0)
    code:str=Field(pattern=r"^[A-Z0-9][A-Z0-9_-]{2,39}$")
    title:str=Field(min_length=1,max_length=160)
    instructions:str=Field(default="",max_length=12000)
    units:list[UnitInput]=Field(min_length=1,max_length=20)
    result_scale:Literal[10,100,500,1000]|None=None
    evaluation:EvaluationPolicy=Field(default_factory=EvaluationPolicy)
    @model_validator(mode="after")
    def unique_questions(self):
        if self.evaluation.mode=="faithful" and any(u.listening and u.listening.mode!="collective" for u in self.units):raise ValueError("El perfil fiel requiere escucha colectiva")
        weights=[u.weight for u in self.units]
        if any(w is not None for w in weights) and (any(w is None for w in weights) or sum(w for w in weights if w is not None)!=100):
            raise ValueError("Los pesos de todas las unidades deben sumar 100")
        ids=[i for u in self.units for i in u.question_version_ids]
        if len(ids)>100 or len(ids)!=len(set(ids)) or not self.title.strip():
            raise ValueError("Máximo 100 preguntas sin versiones duplicadas")
        return self

def compose_units(conn,body):
    units=[]
    questions=[]
    seen=set()
    for index,u in enumerate(body.units,1):
        uid=f"u{index}"
        common=None
        if u.stimulus_version_id:
            row=conn.execute("SELECT v.content FROM bank_stimulus_versions v JOIN bank_stimuli s ON s.id=v.stimulus_id WHERE v.id=%s AND s.subject_id=%s",(u.stimulus_version_id,body.subject_id)).fetchone()
            if not row:raise HTTPException(422,"Estímulo de unidad incompatible")
            common=row[0]["text"]
        unit={"id":uid,"title":u.title,"stimulus_version_id":u.stimulus_version_id,"stimulus":{"type":"text","text":common or ""},"question_ids":[]}
        if u.listening:
            count=conn.execute("SELECT count(*) FROM bank_media WHERE subject_id=%s AND mime_type IN ('audio/wav','audio/mpeg','audio/ogg') AND id=ANY(%s)",(body.subject_id,u.listening.media_ids)).fetchone()[0]
            if count!=len(u.listening.media_ids):raise HTTPException(422,"Audios de unidad incompatibles")
            unit["listening"]=u.listening.model_dump(mode="json")
        images=[]
        for mid in u.image_ids:
            img=conn.execute("SELECT id,description FROM bank_media WHERE id=%s AND subject_id=%s AND mime_type IN ('image/png','image/jpeg')",(mid,body.subject_id)).fetchone()
            if not img or not img[1].strip():raise HTTPException(422,"Imagen de unidad incompatible o sin descripción")
            images.append({"id":img[0],"alt":img[1]})
        unit["stimulus"]["images"]=images
        for key in ("geometries","expressions","charts","tables"):
            unit["stimulus"][key]=[v.model_dump(mode="json") for v in getattr(u,key)]
        for vid in u.question_version_ids:
            row=conn.execute("SELECT q.id,v.content,v.review_status FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id WHERE v.id=%s AND q.subject_id=%s",(vid,body.subject_id)).fetchone()
            if not row or row[2]=="archived":raise HTTPException(422,"Versión de pregunta no disponible")
            if row[0] in seen:raise HTTPException(422,"Una pregunta no puede aparecer varias veces")
            seen.add(row[0])
            data=row[1]
            if body.grade_code is not None and data.get('grade_code')!=body.grade_code:
                raise HTTPException(422,"Pregunta sin clasificar o de nivel educativo incompatible")
            # Do not silently discard a question's own stimulus.
            own=data.get("stimulus","")
            if common is not None and own and own!=common:raise HTTPException(422,"Estímulo de pregunta distinto del estímulo común")
            question={k:data[k] for k in ("type","prompt","options","points")}
            question.update({"id":f"q{len(questions)+1}","unit_id":uid,"bank_question_version_id":vid,"stimulus_text":"" if common is not None else own})
            for k in ("correct_index","correct_indices","scoring","selection_score_rules","short_text_policy","left_items","gaps","case_sensitive","numeric_value","numeric_tolerance","image_id","image_alt","option_images","zones","table_headers","table_rows","rubric","rubric_version_id","response_coding","curriculum","competency","criterion","content_area","difficulty","difficulty_basis","difficulty_reference","reference_answer","reference_requires_review","provenance","ai_generation","grade_code"):
                if k in data:question[k]=data[k]
            original=Decimal(str(question["points"]))
            if vid in u.points_override and original<=0:raise HTTPException(422,"La rúbrica debe tener puntuación máxima positiva")
            if question.get("selection_score_rules") is not None and vid in u.points_override and Decimal(str(u.points_override[vid]))!=original:
                raise HTTPException(422,"Las reglas explícitas requieren conservar la puntuación original")
            question["original_points"]=float(original)
            question["points"]=float(u.points_override.get(vid,original))
            questions.append(question)
            unit["question_ids"].append(question["id"])
        if u.grouped_rubrics:
            by_version={q["bank_question_version_id"]:q for q in questions if q["unit_id"]==uid}
            groups=[]
            competency_keys=set()
            for gindex,g in enumerate(u.grouped_rubrics,1):
                members=[by_version[v] for v in g.question_version_ids]
                if any(q["type"] not in ("open_text","short_text") or q.get("short_text_policy") is not None for q in members):
                    raise HTTPException(422,"Las rúbricas agrupadas requieren respuestas escritas")
                rv=conn.execute("SELECT v.content FROM rubric_versions v JOIN rubrics r ON r.id=v.rubric_id WHERE v.id=%s AND r.subject_id=%s",(g.rubric_version_id,body.subject_id)).fetchone()
                if not rv:raise HTTPException(422,"Rúbrica agrupada incompatible con materia")
                rubric=Rubric.model_validate(rv[0])
                maximum=sum(c.levels[-1].points for c in rubric.criteria)
                if maximum<=0:raise HTTPException(422,"Rúbrica agrupada sin puntuación positiva")
                if g.competency_only:
                    if not rubric.competency:raise HTTPException(422,"Rúbrica competencial sin competencia identificada")
                    key=(frozenset(g.question_version_ids),rubric.competency.casefold())
                    if key in competency_keys:raise HTTPException(422,"Competencia duplicada para las mismas respuestas")
                    competency_keys.add(key)
                groups.append({"id":f"{uid}-g{gindex}","title":g.title,"question_ids":[q["id"] for q in members],"rubric_version_id":g.rubric_version_id,"rubric":rubric.model_dump(mode="json",exclude_none=True),"points":str(maximum),**({"competency_only":True} if g.competency_only else {})})
            unit["grouped_rubrics"]=groups
        if u.weight is not None:
            if sum(Decimal(str(q["points"])) for q in questions if q["unit_id"]==uid)<=0:raise HTTPException(422,"Unidad ponderada sin puntuación positiva")
            unit["weight"]=float(u.weight)
        units.append(unit)
    return {"schema_version":2,"visual_template":body.visual_template,"grade_code":body.grade_code,"provenance":"teacher_original","review_status":"technical_only","stimulus":{"type":"text","text":body.instructions},"units":units,"questions":questions,"result_scale":body.result_scale,"evaluation":evaluation_snapshot(conn,body.evaluation,[u.listening.mode for u in body.units if u.listening])}

@router.post("/exam-models/composite",status_code=201)
def create_composite(body:CompositeModel,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        content=compose_units(conn,body)
        model=conn.execute("INSERT INTO exam_models(subject_id,code,title) VALUES (%s,%s,%s) ON CONFLICT(code) DO NOTHING RETURNING id",(body.subject_id,body.code,body.title)).fetchone()
        if not model:raise HTTPException(409,"Código de modelo existente")
        vid=conn.execute("INSERT INTO exam_versions(model_id,version,content) VALUES (%s,1,%s) RETURNING id",(model[0],Jsonb(content))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"composite_model_created:{model[0]}:teacher:{user['id']}",))
    return {"id":model[0],"version_id":vid,"unit_count":len(content["units"]),"question_count":len(content["questions"])}

# Incomplete working documents are deliberately separate from immutable exam versions.
class WorkingDraft(BaseModel):
    subject_id:int=Field(gt=0)
    title:str=Field(default="Sin título",max_length=160)
    payload:dict
    expected_revision:int|None=Field(default=None,ge=1)
    @model_validator(mode="after")
    def bounded(self):
        import json
        if len(json.dumps(self.payload,ensure_ascii=False).encode("utf-8"))>512*1024:raise ValueError("Borrador demasiado grande")
        return self

# Portable complete exams use question positions, never database identifiers.
from bank import LinkedQuestionPackage, PackageRubric, PackageImage, insert_linked_package

from media import PortableAudio, prepare_portable_audio, insert_portable_audio

class PortableListening(BaseModel):
    model_config={"extra":"forbid"}
    mode:Literal["individual","collective"]
    repetitions:int=Field(default=2,ge=1,le=5)
    reading_seconds:int=Field(default=60,ge=0,le=300)
    pause_seconds:int=Field(default=30,ge=0,le=300)
    audio_positions:list[int]=Field(min_length=1,max_length=20)

class PortableGroupedRubric(BaseModel):
    model_config={"extra":"forbid"}
    title:str=Field(min_length=1,max_length=160)
    question_positions:list[int]=Field(min_length=2,max_length=20)
    rubric:PackageRubric
    competency_only:bool=False

class PortableExamUnit(BaseModel):
    model_config={"extra":"forbid"}
    title:str=Field(min_length=1,max_length=160)
    question_positions:list[int]=Field(min_length=1,max_length=100)
    points_override:dict[int,Decimal]=Field(default_factory=dict,max_length=100)
    image_keys:list[str]=Field(default_factory=list,max_length=10)
    stimulus_key:str|None=Field(default=None,max_length=64)
    listening:PortableListening|None=None
    grouped_rubrics:list[PortableGroupedRubric]=Field(default_factory=list,max_length=20)
    weight:Decimal|None=Field(default=None,gt=0,le=100,decimal_places=2)
    geometries:list[Geometry]=Field(default_factory=list,max_length=10)
    expressions:list[MathExpression]=Field(default_factory=list,max_length=20)
    charts:list[DataChart]=Field(default_factory=list,max_length=5)
    tables:list[DataTable]=Field(default_factory=list,max_length=5)

class PortableExam(BaseModel):
    visual_template:Literal["classic","modern"]|None=None
    model_config={"extra":"forbid"}
    grade_code:GradeCode|None=None
    schema_version:Literal[1]
    code:str=Field(pattern=r"^[A-Z0-9][A-Z0-9_-]{2,39}$")
    title:str=Field(min_length=1,max_length=160)
    instructions:str=Field(default="",max_length=12000)
    duration_minutes:int=Field(default=60,ge=5,le=240)
    mode:Literal["faithful","training"]="training"
    show_timer:bool=True
    show_progress:bool=True
    warning_minutes:list[int]|None=Field(default=None,max_length=10)
    result_scale:Literal[10,100,500,1000]|None=None
    audio:list[PortableAudio]=Field(default_factory=list,max_length=20)
    package:LinkedQuestionPackage
    unit_images:dict[str,PackageImage]=Field(default_factory=dict,max_length=50)
    units:list[PortableExamUnit]=Field(min_length=1,max_length=20)
    @model_validator(mode="after")
    def check_layout(self):
        if self.grade_code is not None and any(q.question.get('grade_code') not in (None,self.grade_code) for q in self.package.questions):
            raise ValueError("El paquete contiene preguntas de otro nivel educativo")
        positions=[p for u in self.units for p in u.question_positions]
        if sorted(positions)!=list(range(len(self.package.questions))):
            raise ValueError("Cada pregunta debe aparecer exactamente una vez en las unidades")
        if any(not u.title.strip() or (u.stimulus_key is not None and u.stimulus_key not in self.package.stimuli) for u in self.units):
            raise ValueError("Título o estímulo de unidad incompatible")
        weights=[u.weight for u in self.units]
        if any(w is not None for w in weights) and (any(w is None for w in weights) or sum(w for w in weights if w is not None)!=100):
            raise ValueError("Los pesos deben sumar 100")
        EvaluationPolicy(mode=self.mode,duration_minutes=self.duration_minutes,show_timer=self.show_timer,show_progress=self.show_progress,warning_minutes=self.warning_minutes if self.warning_minutes is not None else [n for n in (10,5,1) if n<self.duration_minutes])
        import re
        if len(self.unit_images)+len(self.package.images)>50 or any(not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) for k in self.unit_images):raise ValueError("Imágenes de unidad fuera de límites")
        if {k for u in self.units for k in u.image_keys}!=set(self.unit_images) or any(len(set(u.image_keys))!=len(u.image_keys) for u in self.units):raise ValueError("Referencias de imágenes de unidad incompatibles")
        audio_refs=set()
        for unit in self.units:
            grouped={p for g in unit.grouped_rubrics for p in g.question_positions}
            if any(p not in unit.question_positions or p in grouped or not v.is_finite() or v<Decimal("0.01") or v>100 or v!=v.quantize(Decimal("0.01")) for p,v in unit.points_override.items()):
                raise ValueError("Puntuaciones personalizadas incompatibles con la unidad")
            for p,v in unit.points_override.items():
                q=self.package.questions[p].question
                if q.get("selection_score_rules") is not None and v!=Decimal(str(q["points"])):
                    raise ValueError("Las reglas explícitas requieren conservar la puntuación original")
            if unit.listening:
                p=unit.listening.audio_positions
                if len(set(p))!=len(p) or any(i<0 or i>=len(self.audio) for i in p):
                    raise ValueError("Referencias de audio incompatibles")
                if self.mode=="faithful" and unit.listening.mode!="collective":
                    raise ValueError("El perfil fiel requiere escucha colectiva")
                audio_refs.update(p)
        if audio_refs!=set(range(len(self.audio))):
            raise ValueError("Audios sin utilizar")
        if len(self.model_dump_json().encode("utf-8"))>17*1024*1024:
            raise ValueError("Prueba superior a 17 MiB")
        for unit in self.units:
            for group in unit.grouped_rubrics:
                if not group.title.strip() or len(set(group.question_positions))!=len(group.question_positions) or not set(group.question_positions)<=set(unit.question_positions):
                    raise ValueError("Rúbrica conjunta fuera de su unidad o miembros duplicados")
                if any(self.package.questions[p].question.get("type") not in ("open_text","short_text") or self.package.questions[p].question.get("short_text_policy") is not None for p in group.question_positions):
                    raise ValueError("La rúbrica conjunta requiere respuestas escritas")
                if group.competency_only and not group.rubric.competency:
                    raise ValueError("Identifique la competencia de la rúbrica conjunta")
        if not self.title.strip() or (self.mode=="faithful" and self.duration_minutes not in (30,60)):
            raise ValueError("Título o duración incompatible")
        return self

# Tabular authoring contract. Conversion is independent of the workbook reader.
EXCEL_COLUMNS={
    "Prueba":("codigo","materia","titulo","instrucciones","duracion","modalidad","escala"),
    "Unidades":("clave","orden","titulo","estimulo","peso"),
    "Preguntas":("clave","unidad","orden","tipo","titulo","enunciado","puntos","respuesta_numerica","tolerancia","rubrica","competencia","criterio","saber","dificultad"),
    "Opciones":("pregunta","posicion","texto","correcta"),
    "Rubricas":("clave","titulo","competencia"),
    "Niveles":("rubrica","criterio","orden","etiqueta","descriptor","puntos"),
}

def convert_exam_tables(tables):
    from pydantic import ValidationError
    import re
    location="Estructura general"
    class TableContractError(ValueError):pass
    def require(ok,message):
        if not ok:raise TableContractError(message)
    def text(v):
        return "" if v is None else str(v).strip()
    def key(v):
        k=text(v)
        require(bool(re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k)),"Clave no válida")
        return k
    def integer(v):
        require(bool(re.fullmatch(r"[0-9]+",text(v))),"Orden o entero no válido")
        return int(text(v))
    def ordered(rows,column):
        pairs=sorted((integer(r[column]),i,r) for i,r in enumerate(rows))
        require([p[0] for p in pairs]==list(range(1,len(rows)+1)),"Orden debe comenzar en 1 y ser consecutivo")
        return [p[2] for p in pairs]
    def index(rows,sheet):
        nonlocal location
        result={}
        for number,row in enumerate(rows,1):
            location=f"{sheet}, registro {number}"
            k=key(row["clave"])
            require(k not in result,"Clave repetida")
            result[k]=row
        return result
    try:
        require(set(tables)==set(EXCEL_COLUMNS),"Hojas incompatibles")
        require(len(tables["Prueba"])==1,"Una sola fila de prueba")
        require(1<=len(tables["Unidades"])<=20 and 1<=len(tables["Preguntas"])<=100,"Número de unidades o preguntas no válido")
        m=tables["Prueba"][0]
        units=index(tables["Unidades"],"Unidades");questions=index(tables["Preguntas"],"Preguntas");rubrics=index(tables["Rubricas"],"Rubricas")
        options={k:[] for k in questions};levels={k:{} for k in rubrics}
        for number,row in enumerate(tables["Opciones"],1):
            location=f"Opciones, registro {number}"
            k=key(row["pregunta"]);require(k in options,"Opción sin pregunta");options[k].append(row)
        for number,row in enumerate(tables["Niveles"],1):
            location=f"Niveles, registro {number}"
            k=key(row["rubrica"]);require(k in levels,"Nivel sin rúbrica")
            levels[k].setdefault(text(row["criterio"]),[]).append(row)
        location="Niveles y Rubricas"
        rubric_data={k:{"title":text(r["titulo"]),"competency":text(r["competencia"]) or None,
            "criteria":[{"title":title,"levels":[{"label":text(l["etiqueta"]),"descriptor":text(l["descriptor"]),"points":text(l["puntos"])} for l in ordered(ls,"orden")]} for title,ls in levels[k].items()]} for k,r in rubrics.items()}
        out_questions=[];out_units=[]
        location="Preguntas"
        require(all(key(q["unidad"]) in units for q in questions.values()),"Pregunta sin unidad")
        location="Unidades"
        for unit_number,u in enumerate(ordered(list(units.values()),"orden"),1):
            location=f"Unidad {unit_number}, orden de preguntas"
            members=ordered([q for q in questions.values() if key(q["unidad"])==key(u["clave"])],"orden")
            unit={"title":text(u["titulo"]),"question_positions":[]}
            if text(u["peso"]):unit["weight"]=text(u["peso"])
            for question_number,q in enumerate(members,1):
                location=f"Unidad {unit_number}, pregunta {question_number}"
                kind=text(q["tipo"]);require(kind in ("single_choice","multiple_choice","true_false","numeric","open_text"),"Tipo no admitido en Excel")
                item={"title":text(q["titulo"]),"prompt":text(q["enunciado"]),"stimulus":text(u["estimulo"]),"type":kind,"points":text(q["puntos"]),
                    "competency":text(q["competencia"]),"criterion":text(q["criterio"]),"content_area":text(q["saber"]),
                    "difficulty":text(q["dificultad"]) or "intermediate","difficulty_basis":"teacher_estimate"}
                entry={"question":item}
                opts=ordered(options[key(q["clave"])],"posicion")
                if kind in ("single_choice","multiple_choice","true_false"):
                    flags=[text(o["correcta"]).lower() for o in opts]
                    require(all(f in ("0","1") for f in flags),"Correcta debe ser 0 o 1")
                    correct=[i for i,f in enumerate(flags) if f=="1"]
                    item["options"]=[text(o["texto"]) for o in opts]
                    if kind=="multiple_choice":item["correct_indices"]=correct
                    else:
                        require(len(correct)==1,"Se requiere una opción correcta")
                        item["correct_index"]=correct[0]
                else:require(not opts,"Opciones incompatibles")
                if kind=="numeric":
                    item["numeric_value"]=text(q["respuesta_numerica"]);item["numeric_tolerance"]=text(q["tolerancia"]) or "0"
                else:require(not text(q["respuesta_numerica"]) and not text(q["tolerancia"]),"Respuesta numérica incompatible")
                if kind=="open_text":entry["rubric_key"]=key(q["rubrica"])
                else:require(not text(q["rubrica"]),"Rúbrica incompatible")
                unit["question_positions"].append(len(out_questions));out_questions.append(entry)
            out_units.append(unit)
        location="Prueba y validación del paquete convertido"
        return PortableExam.model_validate({"schema_version":1,"code":text(m["codigo"]),"title":text(m["titulo"]),
            "instructions":text(m["instrucciones"]),"duration_minutes":integer(m["duracion"]),"mode":text(m["modalidad"]),
            "result_scale":integer(m["escala"]) if text(m["escala"]) else None,
            "package":{"schema_version":2,"subject_code":text(m["materia"]),"rights_confirmed":True,"questions":out_questions,"rubrics":rubric_data},"units":out_units})
    except TableContractError as exc:
        raise HTTPException(422,f"{location}: {exc}. Revise la plantilla y vuelva a prevalidar.") from exc
    except (ValueError,TypeError,KeyError,ValidationError) as exc:
        raise HTTPException(422,f"{location}: datos tabulares incompatibles. Revise claves, orden, opciones y rúbricas.") from exc

def exam_template_rows(subject_code,code):
    samples={
        "Prueba":[[code,subject_code,"Ejemplo de prueba","Lea y responda. Material sintético no oficial.",15,"training",100]],
        "Unidades":[["U01",1,"Biblioteca escolar","La biblioteca abre dos tardes por semana.",100]],
        "Preguntas":[["P01","U01",1,"single_choice","Comprensión","¿Cuántas tardes abre la biblioteca?",1,None,None,None,None,None,None,"basic"],
                     ["P02","U01",2,"open_text","Justificación","Explique una ventaja de ampliar el horario.",2,None,None,"R01",None,None,None,"intermediate"]],
        "Opciones":[["P01",1,"Una",0],["P01",2,"Dos",1],["P01",3,"Tres",0]],
        "Rubricas":[["R01","Justificación",None]],
        "Niveles":[["R01","Argumentación",1,"Insuficiente","No identifica una ventaja.",0],
                   ["R01","Argumentación",2,"Parcial","Identifica una ventaja sin explicarla.",1],
                   ["R01","Argumentación",3,"Completa","Identifica y explica una ventaja razonable.",2]],
    }
    return samples

@router.get("/exam-drafts/xlsx-template")
def exam_xlsx_template(subject_code:str,user=Depends(manager)):
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font,PatternFill,Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation
    with psycopg.connect() as conn:
        subject=conn.execute("SELECT code,name FROM subjects WHERE code=%s AND active",(subject_code,)).fetchone()
        if not subject:raise HTTPException(422,"Materia no disponible")
    samples=exam_template_rows(subject[0],"DEMO-XLSX")
    workbook=Workbook()
    workbook.remove(workbook.active)
    for name,columns in EXCEL_COLUMNS.items():
        sheet=workbook.create_sheet(name)
        sheet.append(columns)
        for row in samples[name]:sheet.append(row)
        sheet.freeze_panes="A2"
        sheet.auto_filter.ref=sheet.dimensions
        sheet.sheet_view.showGridLines=False
        for cell in sheet[1]:
            cell.font=Font(bold=True,color="FFFFFF")
            cell.fill=PatternFill("solid",fgColor="20543B")
            cell.alignment=Alignment(wrap_text=True,vertical="center")
        sheet.row_dimensions[1].height=30
        for i,col in enumerate(columns,1):
            sheet.column_dimensions[get_column_letter(i)].width=55 if col in ("instrucciones","estimulo","enunciado","descriptor") else 24
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment=Alignment(wrap_text=True,vertical="top")
                cell.fill=PatternFill("solid",fgColor="EFF6F1")
            sheet.row_dimensions[row[0].row].height=45
    for name,range_,choices in [("Preguntas","D2:D101","single_choice,multiple_choice,true_false,numeric,open_text"),("Preguntas","N2:N101","basic,intermediate,advanced"),("Prueba","F2","training,faithful"),("Opciones","D2:D801","0,1")]:
        validation=DataValidation(type="list",formula1='"'+choices+'"',allow_blank=False,showErrorMessage=True)
        workbook[name].add_data_validation(validation)
        validation.add(range_)
    output=io.BytesIO()
    workbook.save(output)
    workbook.close()
    return Response(content=output.getvalue(),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":'attachment; filename="plantilla-prueba.xlsx"',"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

@router.get("/exam-drafts/docx-template")
def exam_docx_template(subject_code:str,user=Depends(manager)):
    import io,zipfile
    from xml.sax.saxutils import escape
    with psycopg.connect() as conn:
        subject=conn.execute("SELECT code FROM subjects WHERE code=%s AND active",(subject_code,)).fetchone()
        if not subject:raise HTTPException(422,"Materia no disponible")
    samples=exam_template_rows(subject[0],"DEMO-DOCX")
    def paragraph(value,bold=False,size=20,color="243B32"):
        return '<w:p><w:r><w:rPr>'+('<w:b/>' if bold else '')+'<w:color w:val="'+color+'"/><w:sz w:val="'+str(size)+'"/></w:rPr><w:t xml:space="preserve">'+escape("" if value is None else str(value))+'</w:t></w:r></w:p>'
    parts=[paragraph("Simulador de pruebas de diagnóstico",True,36),paragraph("Plantilla de elaboración docente. Material sintético no oficial."),paragraph("Conserve los encabezados, las seis tablas y sus claves. Edite los ejemplos. Para pruebas extensas, se recomienda Excel o JSON.")]
    for name,columns in EXCEL_COLUMNS.items():
        parts.append(paragraph(name,True,28))
        width=14000//len(columns)
        grid=''.join('<w:gridCol w:w="'+str(width)+'"/>' for _ in columns)
        parts.append('<w:tbl><w:tblPr><w:tblW w:w="14000" w:type="dxa"/><w:tblBorders>'+''.join('<w:'+edge+' w:val="single" w:sz="4" w:color="B7C9BD"/>' for edge in ("top","left","bottom","right","insideH","insideV"))+'</w:tblBorders></w:tblPr><w:tblGrid>'+grid+'</w:tblGrid>')
        for i,row in enumerate([columns,*samples[name]]):
            parts.append('<w:tr>'+''.join('<w:tc><w:tcPr><w:tcW w:w="'+str(width)+'" w:type="dxa"/>'+('<w:shd w:fill="20543B"/>' if i==0 else '')+'</w:tcPr>'+paragraph(v,i==0,16 if name=="Preguntas" else 20,"FFFFFF" if i==0 else "243B32")+'</w:tc>' for v in row)+'</w:tr>')
        parts.append('</w:tbl>')
    document='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join(parts)+'<w:sectPr><w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/><w:pgMar w:top="850" w:right="900" w:bottom="850" w:left="900"/></w:sectPr></w:body></w:document>'
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr("_rels/.rels",'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr("word/document.xml",document)
    return Response(content=output.getvalue(),media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",headers={"Content-Disposition":'attachment; filename="plantilla-prueba.docx"',"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

def decode_exam_docx(raw:bytes):
    """Read six explicitly named tables from a restricted OOXML Word document."""
    import io,zipfile,stat
    from xml.etree import ElementTree as ET
    ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    def cell_text(cell):
        if cell.find(".//w:tbl",ns) is not None or cell.find(".//w:gridSpan",ns) is not None or cell.find(".//w:vMerge",ns) is not None:
            raise ValueError()
        return "\n".join("".join(t.text or "" for t in p.findall(".//w:t",ns)) for p in cell.findall("w:p",ns)).strip()
    try:
        if len(raw)>2*1024*1024:raise ValueError()
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries=archive.infolist()
            if len(entries)>100 or sum(x.file_size for x in entries)>8*1024*1024:raise ValueError()
            names=set()
            for item in entries:
                name=item.filename
                if name.casefold() in names or item.flag_bits&1 or stat.S_ISLNK(item.external_attr>>16) or name.startswith("/") or "\\" in name or ".." in name.split("/") or item.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise ValueError()
                names.add(name.casefold())
                if any(s in name.lower() for s in ("vbaproject","embeddings/","activex/","altchunk","word/media/")):raise ValueError()
                # Restricted text-only OOXML contract: validate every non-directory part.
                # A relationship may point to a part with an unexpected extension.
                if not item.is_dir():
                    if not name.lower().endswith((".xml",".rels")):raise ValueError()
                    data=archive.read(item)
                    # Reject non-UTF8 XML and declarations before parsing.
                    decoded=data.decode("utf-8-sig")
                    if "\x00" in decoded or "<!DOCTYPE" in decoded.upper() or "<!ENTITY" in decoded.upper():raise ValueError()
                    if name.lower().endswith(".rels"):
                        root=ET.fromstring(decoded)
                        if any(e.get("TargetMode","").lower()=="external" for e in root):raise ValueError()
            root=ET.fromstring(archive.read("word/document.xml").decode("utf-8-sig"))
            body=root.find("w:body",ns)
            if body is None:raise ValueError()
            forbidden=("ins","del","fldSimple","fldChar","instrText","drawing","object","altChunk","sdt")
            if any(body.find(".//w:"+tag,ns) is not None for tag in forbidden):raise ValueError()
            tables={};heading=None
            for node in body:
                if node.tag=="{"+ns["w"]+"}p":
                    heading="".join(t.text or "" for t in node.findall(".//w:t",ns)).strip()
                elif node.tag=="{"+ns["w"]+"}tbl":
                    if heading not in EXCEL_COLUMNS or heading in tables:raise ValueError()
                    columns=EXCEL_COLUMNS[heading]
                    rows=[[cell_text(cell) for cell in row.findall("w:tc",ns)] for row in node.findall("w:tr",ns)]
                    if not rows or tuple(rows[0])!=columns or any(len(row)!=len(columns) for row in rows):raise ValueError()
                    tables[heading]=[dict(zip(columns,row)) for row in rows[1:] if any(row)]
                    heading=None
            return convert_exam_tables(tables)
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RuntimeError,zipfile.BadZipFile,ET.ParseError,UnicodeError) as exc:
        raise HTTPException(422,"Word incompatible: utilice seis tablas identificadas, sin celdas combinadas, imágenes ni vínculos externos") from exc

@router.post("/exam-drafts/import-docx",status_code=201)
async def import_exam_docx(request:Request,user=Depends(manager)):
    from starlette.concurrency import run_in_threadpool
    if request.headers.get("content-type","").split(";")[0] not in ("application/vnd.openxmlformats-officedocument.wordprocessingml.document","application/octet-stream"):
        raise HTTPException(415,"Se requiere un archivo DOCX")
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>2*1024*1024:raise HTTPException(413,"Word superior a 2 MiB")
        raw.extend(chunk)
    body=await run_in_threadpool(decode_exam_docx,bytes(raw))
    return await run_in_threadpool(import_exam_package,body,user)

def decode_exam_xlsx(raw:bytes):
    """Read the six-sheet authoring contract; no formula evaluation or file extraction."""
    import io,zipfile,stat
    from xml.etree import ElementTree as ET
    from openpyxl import load_workbook
    from openpyxl.utils.exceptions import InvalidFileException
    caps={"Prueba":1,"Unidades":20,"Preguntas":100,"Opciones":800,"Rubricas":100,"Niveles":20000}
    try:
        if len(raw)>2*1024*1024:raise ValueError()
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries=archive.infolist()
            if len(entries)>100 or sum(x.file_size for x in entries)>8*1024*1024:raise ValueError()
            names=set()
            for item in entries:
                name=item.filename
                if name.casefold() in names or item.flag_bits&1 or stat.S_ISLNK(item.external_attr>>16) or name.startswith("/") or "\\" in name or ".." in name.split("/") or item.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise ValueError()
                names.add(name.casefold())
                if any(s in name.lower() for s in ("vbaproject","externallinks/","embeddings/","activex/")):raise ValueError()
                # Restricted text-only OOXML contract: validate every non-directory part.
                # A relationship may point to a part with an unexpected extension.
                if not item.is_dir():
                    if not name.lower().endswith((".xml",".rels")):raise ValueError()
                    data=archive.read(item)
                    decoded=data.decode("utf-8-sig")
                    if "\x00" in decoded or "<!DOCTYPE" in decoded.upper() or "<!ENTITY" in decoded.upper():raise ValueError()
                    if name.lower().endswith(".rels"):
                        root=ET.fromstring(data)
                        if any(e.get("TargetMode","").lower()=="external" for e in root):raise ValueError()
        workbook=load_workbook(io.BytesIO(raw),read_only=True,data_only=False,keep_links=False)
        try:
            if set(workbook.sheetnames)!=set(EXCEL_COLUMNS):raise ValueError()
            tables={}
            for name,columns in EXCEL_COLUMNS.items():
                sheet=workbook[name]
                if sheet.max_row is None or sheet.max_column is None or sheet.max_row>caps[name]+1 or sheet.max_column>len(columns):raise ValueError()
                rows=sheet.iter_rows(max_col=len(columns))
                header=next(rows,None)
                if header is None or tuple(cell.value for cell in header)!=columns:raise ValueError()
                result=[]
                for row_number,row in enumerate(rows,1):
                    # Enforce actual streamed row count as well as declared worksheet dimensions.
                    if row_number>caps[name]:raise ValueError()
                    if any(cell.data_type in ("f","e") or (cell.value is not None and not isinstance(cell.value,(str,int,float))) for cell in row):raise ValueError()
                    values=[cell.value for cell in row]
                    if any(v is not None for v in values):result.append(dict(zip(columns,values)))
                tables[name]=result
            return convert_exam_tables(tables)
        finally:
            workbook.close()
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RuntimeError,zipfile.BadZipFile,InvalidFileException,ET.ParseError,UnicodeError) as exc:
        raise HTTPException(422,"Excel incompatible: utilice la plantilla de seis hojas sin fórmulas ni vínculos externos") from exc

@router.post("/exam-drafts/import-xlsx",status_code=201)
async def import_exam_xlsx(request:Request,user=Depends(manager)):
    from starlette.concurrency import run_in_threadpool
    if request.headers.get("content-type","").split(";")[0] not in ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","application/octet-stream"):
        raise HTTPException(415,"Se requiere un archivo XLSX")
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>2*1024*1024:raise HTTPException(413,"Excel superior a 2 MiB")
        raw.extend(chunk)
    body=await run_in_threadpool(decode_exam_xlsx,bytes(raw))
    return await run_in_threadpool(import_exam_package,body,user)

def encode_portable_zip(body:PortableExam):
    """Produce the same bounded archive contract accepted by the portable decoder."""
    import io,zipfile,json,base64,hashlib
    document=body.model_dump(mode="json")
    extensions={"image/png":"png","image/jpeg":"jpg","audio/wav":"wav","audio/mpeg":"mp3","audio/ogg":"ogg"}
    files={}
    media=[*document["package"]["images"].values(),*document["unit_images"].values(),*document["audio"]]
    for index,item in enumerate(media,1):
        try:
            raw=base64.b64decode(item.pop("data_base64"),validate=True)
            extension=extensions[item["mime_type"]]
        except (ValueError,KeyError) as exc:
            raise HTTPException(422,"Recurso incompatible con exportación ZIP") from exc
        if hashlib.sha256(raw).hexdigest()!=item["sha256"]:
            raise HTTPException(422,"Integridad de recurso no válida")
        filename=f"media/resource-{index}.{extension}"
        item["file"]=filename
        files[filename]=raw
    manifest=json.dumps(document,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
    if len(files)>70 or len(manifest)>2*1024*1024 or len(manifest)+sum(map(len,files.values()))>12*1024*1024:
        raise HTTPException(422,"Paquete superior a los límites ZIP; pruebe el formato JSON")
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("exam.json",manifest)
        for name,raw in files.items():
            archive.writestr(name,raw)
    raw=output.getvalue()
    if len(raw)>12*1024*1024:raise HTTPException(422,"ZIP superior a 12 MiB")
    return raw

def decode_portable_zip(raw:bytes):
    """Read a strictly bounded archive without extracting files to disk."""
    import io,zipfile,json,base64,re,stat
    from pydantic import ValidationError
    try:
        if len(raw)>12*1024*1024:raise ValueError()
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries=archive.infolist()
            if not 1<=len(entries)<=71:raise ValueError()
            names=set()
            for item in entries:
                name=item.filename
                if name in names or item.is_dir() or item.flag_bits&1 or stat.S_ISLNK(item.external_attr>>16):
                    raise ValueError()
                if name!="exam.json" and not re.fullmatch(r"media/[A-Za-z0-9_-]{1,64}\.(png|jpg|jpeg|wav|mp3|ogg)",name):
                    raise ValueError()
                if item.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED):raise ValueError()
                names.add(name)
            if "exam.json" not in names or sum(i.file_size for i in entries)>12*1024*1024 or archive.getinfo("exam.json").file_size>2*1024*1024:
                raise ValueError()
            def unique_object(pairs):
                result={}
                for key,value in pairs:
                    if key in result:raise ValueError("Clave JSON repetida")
                    result[key]=value
                return result
            def reject_constant(value):raise ValueError("Constante JSON incompatible")
            document=json.loads(archive.read("exam.json").decode("utf-8"),object_pairs_hook=unique_object,parse_constant=reject_constant)
            if not isinstance(document,dict) or not isinstance(document.get("package"),dict):raise ValueError()
            images=document["package"].get("images",{})
            audio=document.get("audio",[])
            unit_images=document.get("unit_images",{})
            if not isinstance(unit_images,dict) or len(unit_images)>50:raise ValueError()
            if not isinstance(images,dict) or not isinstance(audio,list) or len(images)+len(unit_images)>50 or len(audio)>20:raise ValueError()
            used={"exam.json"}
            for media in [*images.values(),*unit_images.values(),*audio]:
                if not isinstance(media,dict) or "data_base64" in media:raise ValueError()
                filename=media.pop("file",None)
                if not isinstance(filename,str) or filename not in names-used:raise ValueError()
                used.add(filename)
                media["data_base64"]=base64.b64encode(archive.read(filename)).decode("ascii")
            if used!=names:raise ValueError()
            return PortableExam.model_validate(document)
    except (ValueError,TypeError,KeyError,RuntimeError,zipfile.BadZipFile,NotImplementedError,ValidationError,UnicodeError,OverflowError,RecursionError) as exc:
        raise HTTPException(422,"ZIP de prueba incompatible, incompleto o superior a los límites") from exc

@router.post("/exam-drafts/import-zip",status_code=201)
async def import_exam_zip(request:Request,user=Depends(manager)):
    from starlette.concurrency import run_in_threadpool
    if request.headers.get("content-type","").split(";")[0] not in ("application/zip","application/octet-stream"):
        raise HTTPException(415,"Se requiere un archivo ZIP")
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>12*1024*1024:raise HTTPException(413,"ZIP superior a 12 MiB")
        raw.extend(chunk)
    body=await run_in_threadpool(decode_portable_zip,bytes(raw))
    return await run_in_threadpool(import_exam_package,body,user)

def prepare_exam_package(body:PortableExam):
    payloads={key:image.verified_payload() for key,image in body.package.images.items()}
    if sum(map(len,payloads.values()))>10*1024*1024:
        raise HTTPException(422,"Imágenes normalizadas superiores a 10 MiB")
    prepared_audio=prepare_portable_audio(body.audio)
    unit_payloads={k:image.verified_payload() for k,image in body.unit_images.items()}
    if sum(map(len,payloads.values()))+sum(map(len,unit_payloads.values()))+sum(len(p) for _,p in prepared_audio)>10*1024*1024:
        raise HTTPException(422,"Recursos multimedia normalizados superiores a 10 MiB")
    return payloads,prepared_audio,unit_payloads

def reserve_draft_slot(conn,owner_id:int):
    # All draft creation paths share the owner lock until transaction completion.
    conn.execute("SELECT id FROM teachers WHERE id=%s FOR UPDATE",(owner_id,))
    if conn.execute("SELECT count(*) FROM exam_drafts WHERE owner_id=%s",(owner_id,)).fetchone()[0]>=100:
        raise HTTPException(409,"Límite de 100 borradores")

def inspect_exam_package(body:PortableExam):
    payloads,prepared_audio,unit_payloads=prepare_exam_package(body)
    with psycopg.connect() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        if not conn.execute("SELECT 1 FROM subjects WHERE code=%s AND active",(body.package.subject_code,)).fetchone():
            raise HTTPException(422,"Materia del paquete no disponible")
        if conn.execute("SELECT 1 FROM exam_models WHERE code=%s",(body.code,)).fetchone():
            raise HTTPException(409,"Código de modelo existente")
    return {"status":"prevalidated","persisted":False,"code":body.code,"title":body.title,
        "subject":body.package.subject_code,"grade_code":body.grade_code,"duration_minutes":body.duration_minutes,
        "mode":body.mode,"questions":len(body.package.questions),"units":len(body.units),
        "rubrics":len(body.package.rubrics)+sum(len(u.grouped_rubrics) for u in body.units),
        "images":len(payloads)+len(unit_payloads),"audio":len(prepared_audio),
        "warnings":["La importación repetirá las validaciones y comprobará la composición final. No acredita derechos de uso ni revisión docente."]}

@router.post("/exam-drafts/validate-package")
def validate_exam_package(body:PortableExam,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    return inspect_exam_package(body)

@router.post("/exam-drafts/validate-file/{kind}")
async def validate_exam_file(kind:Literal["zip","xlsx","docx"],request:Request,response:Response,user=Depends(manager)):
    from starlette.concurrency import run_in_threadpool
    formats={"zip":("application/zip",12*1024*1024,decode_portable_zip),
        "xlsx":("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",2*1024*1024,decode_exam_xlsx),
        "docx":("application/vnd.openxmlformats-officedocument.wordprocessingml.document",2*1024*1024,decode_exam_docx)}
    mime,limit,decoder=formats[kind]
    if request.headers.get("content-type","").split(";")[0] not in (mime,"application/octet-stream"):
        raise HTTPException(415,"Formato de archivo incompatible")
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>limit:raise HTTPException(413,"Archivo superior al límite permitido")
        raw.extend(chunk)
    response.headers["Cache-Control"]="no-store"
    body=await run_in_threadpool(decoder,bytes(raw))
    return await run_in_threadpool(inspect_exam_package,body)

@router.post("/exam-drafts/import-package",status_code=201)
def import_exam_package(body:PortableExam,user=Depends(manager)):
    return persist_package(body,user)

class StarterConfirmation(BaseModel):
    collection:Literal["mat","len","eng","fra","costa"]="mat"
    confirmed:Literal[True]

@router.post("/exam-drafts/starter-mat",status_code=201)
def install_starter(body:StarterConfirmation,user=Depends(manager)):
    return load_starter(body,user)

def load_starter(body:StarterConfirmation,user,*,transaction=None):
    from pathlib import Path
    exam=PortableExam.model_validate_json(Path(__file__).with_name(f"starter_{body.collection}.json").read_bytes())
    return persist_package(exam,user,starter=True,transaction=transaction)

@router.post("/workspace/guide/{revision}/finish",status_code=201)
def finish_guide(revision:int,body:PortableExam,user=Depends(manager)):
    if revision<1:raise HTTPException(422,"Primero guarda la guía")
    return persist_package(body,user,guide_revision=revision)

# Reuse the installed model's immutable references instead of importing its bank again.
STARTER_CODES={
    "MAT-ESO2-CAMPINA-01":"MAT","MAT-ESO2-COSTA-02":"MAT","LEN-ESO2-RUTAS-01":"LEN",
    "ENG-ESO2-RUTAS-01":"ENG","FRA-ESO2-RUTAS-01":"FRA",
}

class SessionSource(BaseModel):
    id:int=Field(gt=0)
    revision:int=Field(gt=0)

class SessionSelection(BaseModel):
    sources:list[SessionSource]=Field(min_length=1,max_length=4)
    visual:Literal["modern","classic"]

@router.get("/session-plans/sources")
def session_sources(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT d.id,d.title,d.revision,s.code AS subject,d.payload->>'code' AS code
            FROM exam_drafts d JOIN subjects s ON s.id=d.subject_id
            WHERE d.owner_id=%s AND s.active AND d.payload->>'code'=ANY(%s)
            ORDER BY d.id""",(user["id"],list(STARTER_CODES))).fetchall()
    return {"sources":[r for r in rows if STARTER_CODES[r["code"]]==r["subject"]]}

def split_starter(source:CompositeModel,subject,source_id,revision,visual):
    if (source.grade_code!="eso_2" or source.evaluation.profile_version_id or
        any(u.weight is not None or u.grouped_rubrics for u in source.units) or
        sum(len(u.question_version_ids) for u in source.units)!=20):
        raise HTTPException(422,"El modelo debe conservar 20 preguntas de 2.º ESO sin ponderación, perfil personalizado ni rúbricas agrupadas.")
    halves=[[],[]]
    cursor=0
    for unit in source.units:
        ids=unit.question_version_ids
        cut=max(0,10-cursor)
        if unit.listening and 0<cut<len(ids):
            raise HTTPException(422,"La división cortaría un audio. Reordena las unidades en el constructor.")
        for part,subset in enumerate((ids[:cut],ids[cut:])):
            if not subset:continue
            u=unit.model_copy(deep=True)
            u.question_version_ids=subset
            u.points_override={k:v for k,v in unit.points_override.items() if k in subset}
            if u.listening:u.listening.mode="collective"
            halves[part].append(u)
        cursor+=len(ids)
    for n,units in enumerate(halves,1):
        audio=any(u.listening for u in units)
        yield CompositeModel(
            subject_id=source.subject_id,grade_code="eso_2",visual_template=visual,
            title=f"Parte {n} · {source.title}"[:160],
            code=f"{subject}-{source_id}-{revision}-{visual[0].upper()}-P{n}",
            instructions="Simulacro no oficial. "+("Escucha el audio en el aula. " if audio else "")+
                "Lee cada situación y responde a las diez preguntas. Revisa las respuestas antes de entregar.",
            units=units,result_scale=source.result_scale,evaluation=EvaluationPolicy(mode="faithful",duration_minutes=30))

@router.post("/session-plans/{action}")
def session_plan(action:Literal["preview","create"],body:SessionSelection,user=Depends(manager)):
    from pydantic import ValidationError
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        sources={}
        for ref in body.sources:
            row=conn.execute("""SELECT d.revision,d.payload,d.subject_id,s.code FROM exam_drafts d
                JOIN subjects s ON s.id=d.subject_id WHERE d.id=%s AND d.owner_id=%s AND s.active
                FOR UPDATE OF d""",(ref.id,user["id"])).fetchone()
            if not row:raise HTTPException(404,"Modelo no disponible")
            if row[0]!=ref.revision:raise HTTPException(409,"El modelo cambió. Actualiza la lista y vuelve a revisar.")
            try:model=CompositeModel.model_validate(row[1])
            except ValidationError:raise HTTPException(422,"Completa el modelo en el constructor antes de dividirlo.")
            if model.subject_id!=row[2] or STARTER_CODES.get(model.code)!=row[3] or row[3] in sources:
                raise HTTPException(422,"Elige un modelo de ejemplo distinto por materia.")
            sources[row[3]]=(ref,model)
        if len(sources)!=1 and set(sources) not in ({"MAT","LEN","ENG"},{"MAT","LEN","FRA"},{"MAT","LEN","ENG","FRA"}):
            raise HTTPException(422,"Selecciona una materia o Lengua, Matemáticas y uno o dos idiomas.")
        result=[]
        for subject in ("LEN","MAT","ENG","FRA"):
            if subject not in sources:continue
            ref,source=sources[subject]
            compose_units(conn,source)
            for part in split_starter(source,subject,ref.id,ref.revision,body.visual):
                content=compose_units(conn,part)
                ids=[q["bank_question_version_id"] for q in content["questions"]]
                records=conn.execute("""SELECT content,review_status FROM bank_question_versions
                    WHERE id=ANY(%s)""",(ids,)).fetchall()
                curricula=[q.get("curriculum") or {} for q,_ in records]
                summary={"title":part.title,"subject":subject,"units":[u.title for u in part.units],
                    "audio":any(u.listening for u in part.units),
                    "rubrics":sum(bool(q.get("rubric_version_id")) for q,_ in records),
                    "pending":sum(status!="validated" for _,status in records),
                    "mapped":sum(bool(c.get("specific_competencies") and c.get("assessment_criteria")) for c in curricula),
                    "criteria":sorted({v for c in curricula for v in c.get("assessment_criteria",[])}),
                    "competencies":sorted({v for c in curricula for v in c.get("specific_competencies",[])})}
                existing=conn.execute("""SELECT id,title FROM exam_drafts
                    WHERE owner_id=%s AND payload->>'code'=%s ORDER BY id LIMIT 1""",(user["id"],part.code)).fetchone()
                if existing:
                    summary.update(id=existing[0],existing=True,title=existing[1])
                elif action=="create":
                    if conn.execute("SELECT 1 FROM exam_models WHERE code=%s",(part.code,)).fetchone():
                        raise HTTPException(409,"Una parte ya se convirtió en modelo. Consulta el historial.")
                    reserve_draft_slot(conn,user["id"])
                    draft=WorkingDraft(subject_id=part.subject_id,title=part.title,payload=part.model_dump(mode="json",exclude_none=True))
                    did=conn.execute("""INSERT INTO exam_drafts(subject_id,owner_id,title,payload)
                        VALUES (%s,%s,%s,%s) RETURNING id""",(draft.subject_id,user["id"],draft.title,Jsonb(draft.payload))).fetchone()[0]
                    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"session_part:{did}:source:{ref.id}:teacher:{user['id']}",))
                    summary.update(id=did,existing=False)
                result.append(summary)
        return {"parts":result}

class GuidedParts(BaseModel):
    model_config={"extra":"forbid"}
    parts:list[PortableExam]=Field(min_length=2,max_length=6)

    @model_validator(mode="after")
    def check_parts(self):
        codes=[part.package.subject_code for part in self.parts]
        if len(codes) not in (2,6) or codes[::2]!=codes[1::2]:
            raise ValueError("Se requieren dos partes por materia")
        if not set(codes)<={"LEN","MAT","ENG","FRA"} or (len(codes)==6 and set(codes) not in ({"LEN","MAT","ENG"},{"LEN","MAT","FRA"})):
            raise ValueError("Materias incompatibles")
        if len({part.code for part in self.parts})!=len(codes):
            raise ValueError("Códigos repetidos")
        if any(part.duration_minutes!=30 or part.mode!="faithful" or part.grade_code!="eso_2" for part in self.parts):
            raise ValueError("Cada parte debe ser de 30 minutos para 2.º ESO")
        return self

@router.post("/workspace/guide/{revision}/finish-parts",status_code=201)
def finish_parts(revision:int,body:GuidedParts,user=Depends(manager)):
    import hashlib,json
    from psycopg.types.json import Jsonb
    digest=hashlib.sha256(json.dumps(body.model_dump(mode="json"),sort_keys=True).encode()).hexdigest()
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        state=conn.execute("""SELECT revision,content FROM teacher_workspace
            WHERE owner_id=%s AND area='guide' FOR UPDATE""",(user["id"],)).fetchone()
        if state and state[0]==revision+1 and state[1].get("digest")==digest:
            ids=state[1].get("draftIds",[])
            if len(ids)==len(body.parts) and conn.execute("SELECT count(*) FROM exam_drafts WHERE owner_id=%s AND id=ANY(%s)",(user["id"],ids)).fetchone()[0]==len(ids):
                return {"ids":ids,"recovered":True}
        if not state or state[0]!=revision or not state[1].get("items"):
            raise HTTPException(409,"Otra pestaña ha cambiado la guía. Revisa tus borradores.")
        ids=[persist_package(part,user,transaction=conn)["id"] for part in body.parts]
        conn.execute("""UPDATE teacher_workspace SET revision=revision+1,content=%s
            WHERE owner_id=%s AND area='guide'""",
            (Jsonb({"lastDraftId":ids[-1],"draftIds":ids,"digest":digest}),user["id"]))
    return {"ids":ids}

def persist_package(body:PortableExam,user,*,starter=False,guide_revision=None,transaction=None):
    from contextlib import nullcontext
    from pydantic import ValidationError
    payloads,prepared_audio,unit_payloads=prepare_exam_package(body)
    try:
        # Only the local preview loader supplies an existing transaction.
        with (psycopg.connect() if transaction is None else nullcontext(transaction)) as conn:
            recheck_teacher_write(conn,user)
            if guide_revision is not None:
                import hashlib,json
                fingerprint=hashlib.sha256(json.dumps(body.model_dump(mode="json"),sort_keys=True).encode()).hexdigest()
                state=conn.execute("""SELECT revision,content FROM teacher_workspace
                    WHERE owner_id=%s AND area='guide' FOR UPDATE""",(user["id"],)).fetchone()
                if not state or state[0]!=guide_revision or not state[1].get("items"):
                    # Retry after losing the HTTP response. Never recreate the resources.
                    if state and state[0]==guide_revision+1 and state[1].get("digest")==fingerprint:
                        existing=conn.execute("SELECT id FROM exam_drafts WHERE owner_id=%s AND id=%s",
                            (user["id"],state[1].get("lastDraftId"))).fetchone()
                        if existing:return {"id":existing[0],"status":"draft","recovered":True}
                    raise HTTPException(409,"Otra pestaña ha cambiado o finalizado la guía. Consulta Mis borradores antes de repetir.")
            if starter:
                # The shared bank must only receive one copy, even with concurrent managers.
                conn.execute("SELECT pg_advisory_xact_lock(62104,1)")
                if conn.execute("SELECT 1 FROM security_audit WHERE event=%s",("starter_installed:"+body.code,)).fetchone() or conn.execute("SELECT 1 FROM exam_drafts WHERE payload->>'code'=%s",(body.code,)).fetchone():
                    raise HTTPException(409,"Colección ya instalada. Consulte el inventario y los borradores del gestor que la creó.")
                conn.execute("INSERT INTO security_audit(event) VALUES (%s)",("starter_installed:"+body.code,))
            reserve_draft_slot(conn,user["id"])
            if conn.execute("SELECT 1 FROM exam_models WHERE code=%s",(body.code,)).fetchone():
                raise HTTPException(409,"Código de modelo existente")
            package=body.package.model_copy(deep=True)
            if body.grade_code is not None:
                for item in package.questions:
                    item.question['grade_code']=body.grade_code
            imported=insert_linked_package(conn,package,user,payloads)
            ids=[q["version_id"] for q in imported["questions"]]
            audio_ids=insert_portable_audio(conn,imported["subject_id"],user,prepared_audio)
            import hashlib
            unit_image_ids={}
            for k,image in body.unit_images.items():
                raw=unit_payloads[k]
                unit_image_ids[k]=conn.execute("""INSERT INTO bank_media(subject_id,owner_id,title,mime_type,sha256,payload,description,transcript,source_note) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(imported["subject_id"],user["id"],image.title,image.mime_type,hashlib.sha256(raw).hexdigest(),raw,image.description,"",("Importado sin acreditar: "+image.source_note)[:500])).fetchone()[0]
            units=[]
            for u in body.units:
                groups=[]
                for g in u.grouped_rubrics:
                    rid=conn.execute("INSERT INTO rubrics(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(imported["subject_id"],user["id"])).fetchone()[0]
                    rv=conn.execute("INSERT INTO rubric_versions(rubric_id,version,content) VALUES (%s,1,%s) RETURNING id",(rid,Jsonb({**g.rubric.model_dump(mode="json"),"provenance":"imported_unverified"}))).fetchone()[0]
                    groups.append(GroupedRubricInput(title=g.title,question_version_ids=[ids[p] for p in g.question_positions],rubric_version_id=rv,competency_only=g.competency_only))
                listening=ListeningPolicy(**u.listening.model_dump(exclude={"audio_positions"}),media_ids=[audio_ids[p] for p in u.listening.audio_positions]) if u.listening else None
                units.append(UnitInput(title=u.title,question_version_ids=[ids[p] for p in u.question_positions],listening=listening,image_ids=[unit_image_ids[k] for k in u.image_keys],
                    stimulus_version_id=imported["stimulus_keys"].get(u.stimulus_key),weight=u.weight,grouped_rubrics=groups,points_override={ids[p]:v for p,v in u.points_override.items()},
                    geometries=u.geometries,expressions=u.expressions,charts=u.charts,tables=u.tables))
            model=CompositeModel(visual_template=body.visual_template,grade_code=body.grade_code,subject_id=imported["subject_id"],code=body.code,title=body.title,
                instructions=body.instructions,result_scale=body.result_scale,units=units,
                evaluation=EvaluationPolicy(mode=body.mode,duration_minutes=body.duration_minutes,show_timer=body.show_timer,show_progress=body.show_progress,
                    warning_minutes=body.warning_minutes if body.warning_minutes is not None else [n for n in (10,5,1) if n<body.duration_minutes]))
            compose_units(conn,model)
            draft=WorkingDraft(subject_id=model.subject_id,title=model.title,payload=model.model_dump(mode="json",exclude_none=True))
            did=conn.execute("INSERT INTO exam_drafts(subject_id,owner_id,title,payload) VALUES (%s,%s,%s,%s) RETURNING id",
                (draft.subject_id,user["id"],draft.title,Jsonb(draft.payload))).fetchone()[0]
            if guide_revision is not None:
                conn.execute("""UPDATE teacher_workspace SET revision=revision+1,content=%s
                    WHERE owner_id=%s AND area='guide'""",
                    (Jsonb({"lastDraftId":did,"digest":fingerprint}),user["id"]))
            conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"exam_package_imported:{did}:teacher:{user['id']}",))
    except ValidationError as exc:
        raise HTTPException(422,"Configuración de prueba incompatible") from exc
    return {"id":did,"revision":1,"status":"draft","question_count":len(ids),"unit_count":len(units)}

class ListeningUnitManifest(BaseModel):
    model_config={"extra":"forbid"}
    schema_version:Literal[1]
    title:str=Field(min_length=1,max_length=160)
    question_positions:list[int]=Field(min_length=1,max_length=100)
    audio_positions:list[int]=Field(min_length=1,max_length=20)
    mode:Literal["individual","collective"]
    repetitions:int=Field(default=2,ge=1,le=5)
    reading_seconds:int=Field(default=60,ge=0,le=300)
    pause_seconds:int=Field(default=30,ge=0,le=300)
    @model_validator(mode="after")
    def positions(self):
        for positions in (self.question_positions,self.audio_positions):
            if any(p<0 for p in positions) or len(set(positions))!=len(positions):
                raise ValueError("Posiciones de paquete no válidas")
        return self

class ListeningDraftImport(BaseModel):
    model_config={"extra":"forbid"}
    subject_id:int=Field(gt=0)
    code:str=Field(pattern=r"^[A-Z0-9][A-Z0-9_-]{2,39}$")
    manifest:ListeningUnitManifest
    question_version_ids:list[int]=Field(min_length=1,max_length=100)
    media_ids:list[int]=Field(min_length=1,max_length=20)
    @model_validator(mode="after")
    def resolve(self):
        for ids,positions in ((self.question_version_ids,self.manifest.question_positions),(self.media_ids,self.manifest.audio_positions)):
            if any(i<=0 for i in ids) or len(set(ids))!=len(ids) or any(p>=len(ids) for p in positions):
                raise ValueError("Referencias locales o posiciones incompatibles")
        if not self.manifest.title.strip():raise ValueError("Título obligatorio")
        return self

@router.post("/exam-drafts/listening-package",status_code=201)
def reconstruct_listening_draft(body:ListeningDraftImport,user=Depends(manager)):
    """Resolve zero-based positions from imported packages using explicit local IDs."""
    m=body.manifest
    unit=UnitInput(title=m.title,question_version_ids=[body.question_version_ids[p] for p in m.question_positions],
        listening=ListeningPolicy(mode=m.mode,repetitions=m.repetitions,reading_seconds=m.reading_seconds,
            pause_seconds=m.pause_seconds,media_ids=[body.media_ids[p] for p in m.audio_positions]))
    model=CompositeModel(subject_id=body.subject_id,code=body.code,title=m.title,units=[unit],evaluation=EvaluationPolicy(mode="training"))
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        reserve_draft_slot(conn,user["id"])
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():
            raise HTTPException(422,"Materia no disponible")
        compose_units(conn,model)
        payload=model.model_dump(mode="json",exclude_none=True)
        did=conn.execute("INSERT INTO exam_drafts(subject_id,owner_id,title,payload) VALUES (%s,%s,%s,%s) RETURNING id",
            (body.subject_id,user["id"],m.title,Jsonb(payload))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"listening_package_draft:{did}:teacher:{user['id']}",))
    return {"id":did,"revision":1,"status":"draft"}

@router.get("/exam-drafts")
def list_working_drafts(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"drafts":conn.execute("SELECT id,subject_id,title,revision,updated_at FROM exam_drafts WHERE owner_id=%s ORDER BY updated_at DESC LIMIT 100",(user["id"],)).fetchall()}

@router.post("/exam-drafts",status_code=201)
def create_working_draft(body:WorkingDraft,user=Depends(manager)):
    if body.expected_revision is not None:raise HTTPException(422,"No indique revisión al crear")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        reserve_draft_slot(conn,user["id"])
        did=conn.execute("INSERT INTO exam_drafts(owner_id,subject_id,title,payload) VALUES (%s,%s,%s,%s) RETURNING id",(user["id"],body.subject_id,body.title.strip() or "Sin título",Jsonb(body.payload))).fetchone()[0]
    return {"id":did,"revision":1}

@router.get("/exam-drafts/{did}/export-package")
def export_working_exam(did:int,expected_revision:int,format:Literal["json","zip"]="json",user=Depends(manager)):
    from bank import build_linked_export
    from media import build_audio_export
    from pydantic import ValidationError
    with psycopg.connect(row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row=conn.execute("SELECT subject_id,payload,revision FROM exam_drafts WHERE id=%s AND owner_id=%s",(did,user["id"])).fetchone()
            if not row:raise HTTPException(404,"Borrador no disponible")
            if row["revision"]!=expected_revision:raise HTTPException(409,"El borrador ha cambiado; recargue antes de exportar")
            try:
                model=CompositeModel.model_validate(row["payload"])
                if model.subject_id!=row["subject_id"]:raise HTTPException(422,"Materia incompatible")
                if model.evaluation.profile_version_id:
                    raise HTTPException(422,"El formato portable actual no conserva esta configuración temporal")
                import base64,hashlib
                unit_images={}
                image_keys={}
                for mid in dict.fromkeys(mid for u in model.units for mid in u.image_ids):
                    resource=conn.execute("""SELECT m.mime_type,m.sha256,m.payload,m.title,m.description,m.source_note,
                        (SELECT decision FROM media_reviews WHERE media_id=m.id ORDER BY id DESC LIMIT 1) AS decision,
                        EXISTS(SELECT 1 FROM released_media_transfers WHERE media_id=m.id) AS released
                        FROM bank_media m WHERE m.id=%s AND m.subject_id=%s""",(mid,model.subject_id)).fetchone()
                    if not resource or resource["mime_type"] not in ("image/png","image/jpeg") or resource["decision"]!="validated" or resource["released"] or resource["source_note"].startswith("Importado sin acreditar:"):
                        raise HTTPException(422,"Imagen de unidad sin revisión favorable o de procedencia incompatible")
                    raw=bytes(resource["payload"])
                    if hashlib.sha256(raw).hexdigest()!=resource["sha256"]:raise HTTPException(422,"Integridad de imagen de unidad no válida")
                    k=f"ui{len(unit_images)+1}"
                    unit_images[k]=PackageImage(**{f:resource[f] for f in ("mime_type","sha256","title","description","source_note")},data_base64=base64.b64encode(raw).decode("ascii"))
                    image_keys[mid]=k
                ids=[vid for u in model.units for vid in u.question_version_ids]
                package=build_linked_export(conn,ids)
                subject=conn.execute("SELECT code FROM subjects WHERE id=%s",(model.subject_id,)).fetchone()
                if not subject or package.subject_code!=subject["code"]:raise HTTPException(422,"Materia incompatible")
                audio_ids=list(dict.fromkeys(mid for u in model.units if u.listening for mid in u.listening.media_ids))
                audio=[]
                if audio_ids:
                    audio_package=build_audio_export(conn,audio_ids)
                    if audio_package.subject_code!=package.subject_code:raise HTTPException(422,"Audios de otra materia")
                    audio=audio_package.audio
                units=[]
                for u in model.units:
                    positions=[ids.index(vid) for vid in u.question_version_ids]
                    stimulus_key=None
                    if u.stimulus_version_id:
                        dep=conn.execute("SELECT v.content FROM bank_stimulus_versions v JOIN bank_stimuli s ON s.id=v.stimulus_id WHERE v.id=%s AND s.subject_id=%s",(u.stimulus_version_id,model.subject_id)).fetchone()
                        if not dep or dep["content"].get("provenance")!="teacher_original":raise HTTPException(422,"Estímulo de unidad no exportable")
                        matches=[k for k,v in package.stimuli.items() if v.title==dep["content"].get("title") and v.text==dep["content"].get("text")]
                        if len(matches)!=1:raise HTTPException(422,"Estímulo de unidad no representable en el paquete")
                        stimulus_key=matches[0]
                    groups=[]
                    for g in u.grouped_rubrics:
                        dep=conn.execute("SELECT v.content FROM rubric_versions v JOIN rubrics r ON r.id=v.rubric_id WHERE v.id=%s AND r.subject_id=%s",(g.rubric_version_id,model.subject_id)).fetchone()
                        if not dep or dep["content"].get("provenance","teacher_original")!="teacher_original" or dep["content"].get("ai_generation"):
                            raise HTTPException(422,"Rúbrica agrupada de procedencia incompatible")
                        rubric=PackageRubric.model_validate({k:v for k,v in dep["content"].items() if k in PackageRubric.model_fields})
                        groups.append(PortableGroupedRubric(title=g.title,question_positions=[ids.index(v) for v in g.question_version_ids],rubric=rubric,competency_only=g.competency_only))
                    listening=PortableListening(**u.listening.model_dump(exclude={"media_ids"}),audio_positions=[audio_ids.index(mid) for mid in u.listening.media_ids]) if u.listening else None
                    units.append(PortableExamUnit(title=u.title,question_positions=positions,image_keys=[image_keys[mid] for mid in u.image_ids],points_override={ids.index(vid):v for vid,v in u.points_override.items()},stimulus_key=stimulus_key,listening=listening,weight=u.weight,grouped_rubrics=groups,geometries=u.geometries,expressions=u.expressions,charts=u.charts,tables=u.tables))
                result=PortableExam(schema_version=1,visual_template=model.visual_template,grade_code=model.grade_code,code=model.code,title=model.title,instructions=model.instructions,duration_minutes=model.evaluation.duration_minutes,mode=model.evaluation.mode,show_timer=model.evaluation.show_timer,show_progress=model.evaluation.show_progress,warning_minutes=model.evaluation.warning_minutes,result_scale=model.result_scale,package=package,units=units,audio=audio,unit_images=unit_images)
                prepare_exam_package(result)
            except ValidationError as exc:
                raise HTTPException(422,"Borrador incompleto o incompatible con el formato portable") from exc
    if format=="zip":
        return Response(content=encode_portable_zip(result),media_type="application/zip",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":f'attachment; filename="prueba-{did}-r{expected_revision}.zip"'})
    return Response(content=result.model_dump_json(),media_type="application/json",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Content-Disposition":f'attachment; filename="prueba-{did}-r{expected_revision}.json"'})

@router.get("/exam-drafts/{did}")
def read_working_draft(did:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT id,subject_id,title,payload,revision,updated_at FROM exam_drafts WHERE id=%s AND owner_id=%s",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        return row

@router.put("/exam-drafts/{did}")
def update_working_draft(did:int,body:WorkingDraft,user=Depends(manager)):
    if body.expected_revision is None:raise HTTPException(422,"Revisión requerida")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT revision,subject_id FROM exam_drafts WHERE id=%s AND owner_id=%s FOR UPDATE",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        if row[0]!=body.expected_revision:raise HTTPException(409,"El borrador ha cambiado; recargue antes de editar")
        if row[1]!=body.subject_id:raise HTTPException(422,"La materia del borrador es fija")
        rev=conn.execute("UPDATE exam_drafts SET title=%s,payload=%s,revision=revision+1,updated_at=clock_timestamp() WHERE id=%s RETURNING revision",(body.title.strip() or "Sin título",Jsonb(body.payload),did)).fetchone()[0]
    return {"id":did,"revision":rev}

@router.delete("/exam-drafts/{did}")
def delete_working_draft(did:int,expected_revision:int,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT revision FROM exam_drafts WHERE id=%s AND owner_id=%s FOR UPDATE",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        if row[0]!=expected_revision:raise HTTPException(409,"El borrador ha cambiado")
        conn.execute("""INSERT INTO discarded_exams(id,owner_id,subject_id,title,payload)
            SELECT id,owner_id,subject_id,title,payload FROM exam_drafts WHERE id=%s AND owner_id=%s""",(did,user["id"]))
        conn.execute("""DELETE FROM discarded_exams WHERE owner_id=%s AND id IN (
            SELECT id FROM discarded_exams WHERE owner_id=%s ORDER BY deleted_at DESC,id DESC OFFSET 30)""",(user["id"],user["id"]))
        conn.execute("DELETE FROM exam_drafts WHERE id=%s",(did,))
    return {"ok":True}

@router.post("/exam-drafts/{did}/publish",status_code=201)
def finalize_working_draft(did:int,expected_revision:int,user=Depends(manager)):
    from pydantic import ValidationError
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT revision,subject_id,payload FROM exam_drafts WHERE id=%s AND owner_id=%s FOR UPDATE",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        if row[0]!=expected_revision:raise HTTPException(409,"El borrador ha cambiado")
        try:body=CompositeModel.model_validate(row[2])
        except ValidationError:raise HTTPException(422,"Complete y valide todos los campos antes de crear el modelo")
        if body.subject_id!=row[1] or not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia incompatible")
        content=compose_units(conn,body)
        model=conn.execute("INSERT INTO exam_models(subject_id,code,title) VALUES (%s,%s,%s) ON CONFLICT(code) DO NOTHING RETURNING id",(body.subject_id,body.code,body.title)).fetchone()
        if not model:raise HTTPException(409,"Código de modelo existente")
        vid=conn.execute("INSERT INTO exam_versions(model_id,version,content) VALUES (%s,1,%s) RETURNING id",(model[0],Jsonb(content))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"exam_draft_finalized:{did}:version:{vid}:teacher:{user['id']}",))
    return {"id":model[0],"version_id":vid}

class NextCompositeVersion(CompositeModel):
    expected_version:int=Field(ge=1)

@router.post("/exam-models/{model_id}/versions",status_code=201)
def create_next_composite(model_id:int,body:NextCompositeVersion,user=Depends(manager)):
    # Managers collaborate on the shared model bank. Serialize writers per model.
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        model=conn.execute("SELECT subject_id,code,title FROM exam_models WHERE id=%s FOR UPDATE",(model_id,)).fetchone()
        if not model:raise HTTPException(404,"Modelo inexistente")
        if (body.subject_id,body.code,body.title)!=tuple(model):raise HTTPException(422,"Materia, código y título del modelo deben conservarse; para cambiarlos cree una copia")
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        latest=conn.execute("SELECT max(version) FROM exam_versions WHERE model_id=%s",(model_id,)).fetchone()[0]
        if latest!=body.expected_version:raise HTTPException(409,"Existe una versión más reciente; revise el historial")
        content=compose_units(conn,body)
        version=latest+1
        vid=conn.execute("INSERT INTO exam_versions(model_id,version,content) VALUES (%s,%s,%s) RETURNING id",(model_id,version,Jsonb(content))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"exam_version_created:{model_id}:version:{vid}:teacher:{user['id']}",))
    return {"id":model_id,"version_id":vid,"version":version,"unit_count":len(content["units"]),"question_count":len(content["questions"])}

@router.get("/exam-models/{model_id}/versions")
def model_history(model_id:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        model=conn.execute("SELECT id,subject_id,code,title FROM exam_models WHERE id=%s",(model_id,)).fetchone()
        if not model:raise HTTPException(404,"Modelo inexistente")
        versions=conn.execute("SELECT id AS version_id,version,content->>'review_status' AS review_status,jsonb_array_length(content->'questions') AS question_count FROM exam_versions WHERE model_id=%s ORDER BY version DESC",(model_id,)).fetchall()
    return {"model":model,"versions":versions}

def publication_blockers(conn,content):
    blockers=[]
    questions=content.get("questions",[])
    if not questions:blockers.append("Examen sin preguntas")
    from rubrics import Rubric
    seen_groups=set()
    for unit in content.get("units",[]):
        local={q["id"]:q for q in questions if q.get("unit_id")==unit.get("id")}
        checked_groups=[]
        for group in unit.get("grouped_rubrics",[]):
            gid=group.get("id")
            members=group.get("question_ids",[])
            if group.get("competency_only"):
                blockers.append("Bloque "+str(gid or "?")+" pendiente de integración de resultados competenciales y autorización de publicación")
            try:
                if not gid or gid in seen_groups or not 2<=len(members)<=20 or len(set(members))!=len(members):
                    raise ValueError("Identidad o miembros del grupo inválidos")
                if any(qid not in local or local[qid].get("type") not in ("open_text","short_text") or local[qid].get("short_text_policy") is not None for qid in members):
                    raise ValueError("Miembros incompatibles")
                rubric=Rubric.model_validate(group["rubric"])
                competency_only=group.get("competency_only",False)
                if type(competency_only) is not bool or (competency_only and not rubric.competency):
                    raise ValueError("Identificación competencial inválida")
                current_members=set(members)
                for previous_members,previous_only,previous_competency in checked_groups:
                    if current_members & previous_members and not (current_members==previous_members and competency_only and previous_only and rubric.competency.casefold()!=previous_competency):
                        raise ValueError("Solapamiento o competencia duplicada")
                source=conn.execute("SELECT content FROM rubric_versions WHERE id=%s",(group["rubric_version_id"],)).fetchone()
                if not source or Rubric.model_validate(source[0])!=rubric:
                    raise ValueError("Versión de rúbrica no coincidente")
                maximum=sum(c.levels[-1].points for c in rubric.criteria)
                if maximum<=0 or Decimal(str(group["points"]))!=maximum:
                    raise ValueError("Puntuación agrupada incompatible")
                seen_groups.add(gid)
                checked_groups.append((current_members,competency_only,rubric.competency.casefold() if rubric.competency else None))
            except (ValueError,TypeError,KeyError,ArithmeticError):
                blockers.append("Bloque de corrección conjunta "+str(gid or "?")+" incompatible")
    mids=set()
    for q in questions:
        if q.get("short_text_policy") is not None:
            from bank import ShortTextPolicy
            try:
                if q.get("type")!="short_text" or q.get("rubric") is not None or q.get("rubric_version_id") is not None:
                    raise ValueError("Política incompatible")
                ShortTextPolicy.model_validate(q["short_text_policy"])
            except (ValueError,TypeError):
                blockers.append("Pregunta "+str(q.get("id","?"))+" con política de respuesta breve incompatible")
        vid=q.get("bank_question_version_id")
        row=conn.execute("SELECT review_status FROM bank_question_versions WHERE id=%s",(vid,)).fetchone() if vid else None
        if not row or row[0]!="validated":blockers.append("Pregunta "+str(q.get("id","?"))+" sin validación vigente")
        if vid:
            source=conn.execute("""SELECT c.review_status,c.rights_status,c.variant,c.revision,t.candidate_revision
                FROM bank_question_versions v JOIN released_bank_transfers t ON t.question_id=v.question_id
                JOIN released_candidates c ON c.id=t.candidate_id WHERE v.id=%s""",(vid,)).fetchone()
            if source and (source[0]!="reviewed" or source[1]!="permitted" or source[2]=="unknown" or source[3]!=source[4]):
                blockers.append("Pregunta "+str(q.get("id","?"))+" con autorización de origen no vigente")
        if q.get("image_id"):mids.add(q["image_id"])
        options_images=q.get("option_images",[])
        if options_images:
            if q.get("type") not in ("single_choice","multiple_choice") or len(options_images)!=len(q.get("options",[])):
                blockers.append("Pregunta "+str(q.get("id","?"))+" con imágenes de alternativas incompatibles")
            else:
                ids=set()
                for image in options_images:
                    if image is None:continue
                    if not isinstance(image,dict) or type(image.get("id")) is not int or image["id"]<=0 or image["id"] in ids or not isinstance(image.get("alt"),str) or not image["alt"].strip():
                        blockers.append("Pregunta "+str(q.get("id","?"))+" con imagen de alternativa inválida")
                        continue
                    ids.add(image["id"])
                    mids.add(image["id"])
                if not ids:blockers.append("Pregunta "+str(q.get("id","?"))+" sin imágenes de alternativas válidas")
    for scope in [content,*content.get("units",[])]:
        mids.update(i["id"] for i in scope.get("stimulus",{}).get("images",[]))
        mids.update((scope.get("listening") or {}).get("media_ids",[]))
    for mid in sorted(mids):
        row=conn.execute("SELECT decision FROM media_reviews WHERE media_id=%s ORDER BY id DESC LIMIT 1",(mid,)).fetchone()
        if not row or row[0]!="validated":blockers.append("Recurso "+str(mid)+" sin validación vigente")
        source=conn.execute("""SELECT c.review_status,c.rights_status,c.variant,c.revision,t.candidate_revision
            FROM released_media_transfers t JOIN released_candidates c ON c.id=t.candidate_id WHERE t.media_id=%s""",(mid,)).fetchone()
        if source and (source[0]!="reviewed" or source[1]!="permitted" or source[2]=="unknown" or source[3]!=source[4]):
            blockers.append("Recurso "+str(mid)+" con autorización de origen no vigente")
    return blockers

class PublicationDecision(BaseModel):
    expected_event_id:int|None=Field(default=None,gt=0)
    status:Literal["in_review","approved","published","returned","archived"]
    note:str=Field(min_length=1,max_length=4000)

@router.get("/exam-models/versions/{vid}/publication")
def publication_status(vid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        row=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(vid,)).fetchone()
        if not row:raise HTTPException(404,"Versión inexistente")
        blockers=publication_blockers(conn,row[0])
        events=conn.execute("SELECT id,actor_id,status,note,created_at FROM exam_publication_events WHERE version_id=%s ORDER BY id DESC LIMIT 100",(vid,)).fetchall()
    return {"status":events[0][2] if events else "technical_only","blockers":blockers,"events":[dict(zip(("id","actor_id","status","note","created_at"),e)) for e in events],"user_id":user["id"]}

@router.post("/exam-models/versions/{vid}/publication",status_code=201)
def publication_decision(vid:int,body:PublicationDecision,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT content FROM exam_versions WHERE id=%s FOR UPDATE",(vid,)).fetchone()
        if not row:raise HTTPException(404,"Versión inexistente")
        latest=conn.execute("SELECT id,actor_id,status FROM exam_publication_events WHERE version_id=%s ORDER BY id DESC LIMIT 1",(vid,)).fetchone()
        if (latest[0] if latest else None)!=body.expected_event_id:raise HTTPException(409,"La decisión ha cambiado")
        old=latest[2] if latest else "technical_only"
        new=body.status
        allowed={"technical_only":{"in_review"},"returned":{"in_review","archived"},"in_review":{"approved","returned"},"approved":{"published","returned","archived"},"published":{"archived"},"archived":set()}
        if new not in allowed[old]:raise HTTPException(409,"Transición no permitida")
        if new in ("approved","returned") and old=="in_review" and latest[1]==user["id"]:raise HTTPException(403,"La decisión requiere un gestor distinto del solicitante")
        if not body.note.strip():raise HTTPException(422,"Justificación obligatoria")
        if new in ("approved","published"):
            blockers=publication_blockers(conn,row[0])
            if blockers:raise HTTPException(422,{"message":"Existen contenidos sin validar","blockers":blockers})
        eid=conn.execute("INSERT INTO exam_publication_events(version_id,actor_id,status,note) VALUES (%s,%s,%s,%s) RETURNING id",(vid,user["id"],new,body.note.strip())).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"exam_publication:{vid}:{old}:{new}:teacher:{user['id']}",))
    return {"id":eid,"status":new}

@router.get("/discarded-exams")
def discarded(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"items":conn.execute("SELECT id,title,deleted_at FROM discarded_exams WHERE owner_id=%s ORDER BY deleted_at DESC",(user["id"],)).fetchall()}

@router.post("/discarded-exams/{did}/restore")
def recover_exam(did:int,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        reserve_draft_slot(conn,user["id"])
        row=conn.execute("""WITH recovered AS (DELETE FROM discarded_exams WHERE id=%s AND owner_id=%s
            RETURNING owner_id,subject_id,title,payload)
            INSERT INTO exam_drafts(owner_id,subject_id,title,payload) SELECT * FROM recovered RETURNING id""",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"draft_restored:{did}:{row[0]}:teacher:{user['id']}",))
        return {"id":row[0]}

class WorkspaceSave(BaseModel):
    revision:int=Field(ge=0)
    content:dict

@router.get("/workspace/{area}")
def read_workspace(area:Literal["guide","collections","languages"],response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return conn.execute("SELECT content,revision FROM teacher_workspace WHERE owner_id=%s AND area=%s",(user["id"],area)).fetchone() or {"content":{},"revision":0}

@router.put("/workspace/{area}")
def save_workspace(area:Literal["guide","collections","languages"],body:WorkspaceSave,user=Depends(manager)):
    if len(body.model_dump_json().encode())>512*1024:raise HTTPException(413,"Borrador demasiado grande")
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT revision FROM teacher_workspace WHERE owner_id=%s AND area=%s FOR UPDATE",(user["id"],area)).fetchone()
        if (row[0] if row else 0)!=body.revision:raise HTTPException(409,"Otra pestaña ha modificado este espacio. Recarga antes de continuar.")
        conn.execute("""INSERT INTO teacher_workspace VALUES(%s,%s,%s,1) ON CONFLICT(owner_id,area)
            DO UPDATE SET content=excluded.content,revision=teacher_workspace.revision+1""",(user["id"],area,Jsonb(body.content)))
        return {"revision":body.revision+1}

@router.get("/assembly-bank")
def assembly_bank(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        # Preserve resources that live on the unit, especially listening policies.
        contexts={}
        for row in conn.execute("SELECT payload FROM exam_drafts WHERE owner_id=%s ORDER BY updated_at DESC,id DESC",(user["id"],)):
            try:model=CompositeModel.model_validate(row["payload"])
            except ValueError:continue
            for unit in model.units:
                for vid in unit.question_version_ids:
                    contexts.setdefault(vid,None if unit.grouped_rubrics or unit.points_override or unit.weight is not None else unit.model_dump(mode="json",exclude_none=True,exclude={"question_version_ids"}))
        rows=conn.execute("""SELECT q.id,q.subject_id,s.name AS subject,v.id AS version_id,v.content,v.review_status
            FROM bank_questions q JOIN subjects s ON s.id=q.subject_id AND s.active
            JOIN LATERAL (SELECT id,content,review_status FROM bank_question_versions WHERE question_id=q.id ORDER BY version DESC LIMIT 1) v ON true
            WHERE v.review_status<>'archived' ORDER BY q.id DESC LIMIT 2001""").fetchall()
        units={}
        items=[]
        for row in rows[:2000]:
            data=row.pop("content")
            vid=row["version_id"]
            if vid in contexts:
                unit=contexts[vid]
                if not unit:continue
            elif data.get("provenance")=="imported_unverified":continue
            else:
                unit={"title":data["title"]}
                if data.get("stimulus_version_id"):unit["stimulus_version_id"]=data["stimulus_version_id"]
            import json,hashlib
            key=hashlib.sha256(json.dumps(unit,sort_keys=True).encode()).hexdigest()
            units[key]=unit
            items.append({**row,"unit":key,"manual":bool(data.get("rubric_version_id")),
                **{k:data.get(k) for k in ("grade_code","title","prompt","difficulty","type","points","curriculum","criterion","competency")}})
        return {"items":items,"units":units,"truncated":len(rows)>2000}

class AssembleRequest(BaseModel):
    models:list[CompositeModel]=Field(min_length=1,max_length=3)

@router.post("/assemble-drafts",status_code=201)
def assemble_drafts(body:AssembleRequest,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        ids=[]
        for model in body.models:
            reserve_draft_slot(conn,user["id"])
            if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(model.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
            compose_units(conn,model)
            try: draft=WorkingDraft(subject_id=model.subject_id,title=model.title,payload=model.model_dump(mode="json",exclude_none=True))
            except ValueError as exc:raise HTTPException(422,"Revise el título y el tamaño del borrador") from exc
            ids.append(conn.execute("INSERT INTO exam_drafts(owner_id,subject_id,title,payload) VALUES(%s,%s,%s,%s) RETURNING id",(user["id"],model.subject_id,model.title,Jsonb(draft.payload))).fetchone()[0])
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"assembled:{ids}:teacher:{user['id']}",))
        return {"ids":ids}
