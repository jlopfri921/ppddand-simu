"""Original reusable questions. Metadata are local training classifications, not official mappings."""
from decimal import Decimal
import unicodedata
from typing import Literal
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter,Depends,HTTPException,Response,Query
from pydantic import BaseModel,Field,model_validator
from teachers import require_roles
from rubrics import Rubric
router=APIRouter(prefix="/api/teacher/bank/questions")
manager=require_roles("manager")
class Zone(BaseModel):
    label:str=Field(min_length=1,max_length=160)
    x:int=Field(ge=0,le=99)
    y:int=Field(ge=0,le=99)
    width:int=Field(ge=1,le=100)
    height:int=Field(ge=1,le=100)
    @model_validator(mode="after")
    def bounds(self):
        if self.x+self.width>100 or self.y+self.height>100 or not self.label.strip():raise ValueError("Zona fuera de imagen")
        return self
class TableCell(BaseModel):
    text:str=Field(default="",max_length=200)
    answers:list[str]=Field(default_factory=list,max_length=8)
    numeric_value:Decimal|None=Field(default=None,ge=-1000000000000,le=1000000000000,decimal_places=12)
    tolerance:Decimal=Field(default=Decimal(0),ge=0,le=1000000000000,decimal_places=12)
    @model_validator(mode="after")
    def check_cell(self):
        if self.numeric_value is not None and (self.answers or self.text):raise ValueError("Celda numérica incompatible")
        if self.answers and (self.text or any(not v.strip() or len(v)>200 for v in self.answers)):raise ValueError("Alternativas de celda no válidas")
        if self.numeric_value is None and self.tolerance!=0:raise ValueError("Tolerancia sin valor numérico")
        return self
class SelectionScoreRule(BaseModel):
    indices:list[int]=Field(min_length=1,max_length=8)
    points:Decimal=Field(ge=0,le=100,decimal_places=2)
class ShortTextPolicy(BaseModel):
    accepted_answers:list[str]=Field(min_length=1,max_length=20)
    case_sensitive:bool=True
    ignore_accents:bool=False
    @model_validator(mode="after")
    def check_answers(self):
        def normalize(v):
            v=unicodedata.normalize("NFC",v.strip())
            if self.ignore_accents:
                v=unicodedata.normalize("NFC","".join(c for c in unicodedata.normalize("NFD",v) if unicodedata.category(c)!="Mn"))
            return v if self.case_sensitive else v.casefold()
        normalized=[normalize(v) for v in self.accepted_answers]
        if any(not v or len(v)>200 for v in self.accepted_answers) or any(not v for v in normalized) or len(set(normalized))!=len(normalized):
            raise ValueError("Respuestas breves vacías, duplicadas o demasiado largas")
        return self

class CurriculumMetadata(BaseModel):
    """Optional local mapping; a documentary reference does not certify equivalence."""
    profile:str=Field(default="",max_length=160)
    specific_competencies:list[str]=Field(default_factory=list,max_length=20)
    assessment_criteria:list[str]=Field(default_factory=list,max_length=20)
    basic_knowledge:list[str]=Field(default_factory=list,max_length=30)
    cognitive_processes:list[str]=Field(default_factory=list,max_length=12)
    skill:str=Field(default="",max_length=160)
    mapping_basis:Literal["unspecified","teacher_estimate","documented"]="unspecified"
    reference:str=Field(default="",max_length=1000)
    @model_validator(mode="after")
    def check_mapping(self):
        for key in ("specific_competencies","assessment_criteria","basic_knowledge","cognitive_processes"):
            values=[unicodedata.normalize("NFC",v.strip()) for v in getattr(self,key)]
            if any(not v or len(v)>300 for v in values) or len({v.casefold() for v in values})!=len(values):
                raise ValueError("Referencias curriculares vacías, duplicadas o demasiado largas")
            setattr(self,key,values)
        self.skill=self.skill.strip()
        self.profile=self.profile.strip()
        self.reference=self.reference.strip()
        if self.mapping_basis=="documented" and (not self.reference or not self.profile):
            raise ValueError("La clasificación documentada requiere perfil y referencia")
        return self

class ResponseCoding(BaseModel):
    """Local or documented item-specific codes, independent of score."""
    correct:str=Field(min_length=1,max_length=32)
    incorrect:str=Field(min_length=1,max_length=32)
    omitted:str=Field(min_length=1,max_length=32)
    partial:str|None=Field(default=None,min_length=1,max_length=32)
    reference:str=Field(default="",max_length=1000)
    @model_validator(mode="after")
    def check_codes(self):
        codes=[]
        for key in ("correct","incorrect","omitted","partial"):
            value=getattr(self,key)
            if value is not None:
                value=value.strip()
                if not value:raise ValueError("Código de respuesta vacío")
                setattr(self,key,value)
                codes.append(value)
        if len(set(codes))!=len(codes):raise ValueError("Códigos de respuesta duplicados")
        self.reference=self.reference.strip()
        return self

from institution import GradeCode

class Question(BaseModel):
    grade_code:GradeCode|None=None
    title:str=Field(min_length=1,max_length=160)
    prompt:str=Field(min_length=1,max_length=4000)
    stimulus:str=Field(default="",max_length=12000)
    stimulus_version_id:int|None=Field(default=None,gt=0)
    type:Literal["single_choice","multiple_choice","matching","ordering","cloze","numeric","hotspot","table_fill","true_false","open_text","short_text"]
    options:list[str]=Field(default_factory=list,max_length=8)
    short_text_policy:ShortTextPolicy|None=None
    option_image_ids:list[int|None]=Field(default_factory=list,max_length=8)
    table_headers:list[str]=Field(default_factory=list,max_length=8)
    table_rows:list[list[TableCell]]=Field(default_factory=list,max_length=12)
    image_id:int|None=Field(default=None,gt=0)
    zones:list[Zone]=Field(default_factory=list,max_length=8)
    numeric_value:Decimal|None=Field(default=None,ge=-1000000000000,le=1000000000000,decimal_places=12)
    numeric_tolerance:Decimal=Field(default=Decimal(0),ge=0,le=1000000000000,decimal_places=12)
    gaps:list[list[str]]=Field(default_factory=list,max_length=8)
    case_sensitive:bool=False
    left_items:list[str]=Field(default_factory=list,max_length=8)
    correct_indices:list[int]=Field(default_factory=list,max_length=8)
    scoring:Literal["exact","partial"]="exact"
    selection_score_rules:list[SelectionScoreRule]|None=Field(default=None,min_length=1,max_length=255)
    correct_index:int|None=Field(default=None,ge=0)
    points:Decimal=Field(default=Decimal("1"),gt=0,le=100,decimal_places=2)
    rubric_version_id:int|None=Field(default=None,gt=0)
    curriculum:CurriculumMetadata|None=None
    response_coding:ResponseCoding|None=None
    competency:str=Field(default="",max_length=160)
    criterion:str=Field(default="",max_length=300)
    content_area:str=Field(default="",max_length=160)
    difficulty:Literal["basic","intermediate","advanced"]="intermediate"
    difficulty_basis:Literal["unspecified","teacher_estimate","documented"]="unspecified"
    difficulty_reference:str=Field(default="",max_length=1000)
    source_note:str=Field(default="Original docente",max_length=500)
    tags:list[str]=Field(default_factory=list,max_length=20)
    @model_validator(mode="after")
    def check_shape(self):
        self.difficulty_reference=self.difficulty_reference.strip()
        if self.difficulty_basis=="documented" and not self.difficulty_reference:raise ValueError("La dificultad documentada requiere referencia")
        if not self.title.strip() or not self.prompt.strip():raise ValueError("Título y enunciado obligatorios")
        if any(not t.strip() or len(t)>60 for t in self.tags):raise ValueError("Etiquetas no válidas")
        if self.short_text_policy is not None and (self.type!="short_text" or self.rubric_version_id is not None):raise ValueError("Corrección breve automática incompatible con tipo o rúbrica")
        if self.type!="multiple_choice" and self.selection_score_rules is not None:raise ValueError("Reglas explícitas solo para selección múltiple")
        if self.option_image_ids:
            if self.type not in ("single_choice","multiple_choice") or len(self.option_image_ids)!=len(self.options):raise ValueError("Imágenes de alternativas incompatibles")
            ids=[i for i in self.option_image_ids if i is not None]
            if not ids or any(i<=0 for i in ids) or len(set(ids))!=len(ids):raise ValueError("Imágenes de alternativas no válidas")
        if self.type!="table_fill" and (self.table_headers or self.table_rows):raise ValueError("Tabla incompatible")
        if self.type!="hotspot" and (self.image_id is not None or self.zones):raise ValueError("Zonas incompatibles")
        if self.type!="numeric" and (self.numeric_value is not None or self.numeric_tolerance!=0):raise ValueError("Configuración numérica incompatible")
        if self.type not in ("cloze","table_fill") and (self.gaps or self.case_sensitive):raise ValueError("Configuración de huecos incompatible")
        if self.type!="matching" and self.left_items:raise ValueError("Elementos de emparejamiento incompatibles")
        if self.type not in ("multiple_choice","matching","ordering","cloze","table_fill") and (self.correct_indices or self.scoring!="exact"):raise ValueError("Configuración múltiple incompatible")
        if self.type=="table_fill":
            n=len(self.table_headers)
            if not 2<=n<=8 or not self.table_rows or any(len(r)!=n for r in self.table_rows) or any(not h.strip() or len(h)>160 for h in self.table_headers) or self.options or self.gaps or self.correct_indices or self.correct_index is not None or self.rubric_version_id is not None:raise ValueError("Tabla de respuesta no válida")
            count=sum(bool(c.answers) or c.numeric_value is not None for r in self.table_rows for c in r)
            if not 1<=count<=8:raise ValueError("La tabla requiere de uno a ocho campos de respuesta")
        elif self.type=="hotspot":
            if not self.image_id or not 2<=len(self.zones)<=8 or self.options not in ([],[z.label for z in self.zones]) or self.correct_index is None or self.correct_index>=len(self.zones) or self.rubric_version_id is not None:raise ValueError("Seleccione imagen, zonas y solución")
            if len({z.label.strip().casefold() for z in self.zones})!=len(self.zones):raise ValueError("Etiquetas duplicadas")
            for i,a in enumerate(self.zones):
                for b in self.zones[i+1:]:
                    if a.x<b.x+b.width and b.x<a.x+a.width and a.y<b.y+b.height and b.y<a.y+a.height:raise ValueError("Zonas solapadas")
            self.options=[z.label for z in self.zones]
        elif self.type=="numeric":
            if self.numeric_value is None or self.options or self.correct_index is not None or self.rubric_version_id is not None:raise ValueError("Resultado numérico requerido")
        elif self.type=="cloze":
            if not 1<=len(self.gaps)<=8 or self.prompt.count("___")!=len(self.gaps) or self.options or self.correct_indices or self.correct_index is not None or self.rubric_version_id is not None or any(not 1<=len(g)<=8 or any(not a.strip() or len(a)>200 for a in g) for g in self.gaps):raise ValueError("Use ___ para cada hueco y configure sus respuestas admitidas")
        elif self.type=="ordering":
            n=len(self.options)
            if not 2<=n<=8 or any(not x.strip() or len(x)>1000 for x in self.options) or len({x.strip().casefold() for x in self.options})!=n or sorted(self.correct_indices)!=list(range(n)) or self.correct_index is not None or self.rubric_version_id is not None:raise ValueError("Ordenación requiere una permutación completa")
        elif self.type=="matching":
            n=len(self.left_items)
            if not 2<=n<=8 or len(self.options)!=n or any(not x.strip() or len(x)>1000 for x in self.left_items+self.options) or len({x.strip().casefold() for x in self.left_items})!=n or len({x.strip().casefold() for x in self.options})!=n or sorted(self.correct_indices)!=list(range(n)) or self.correct_index is not None or self.rubric_version_id is not None:raise ValueError("Emparejamiento requiere correspondencia uno a uno")
        elif self.type=="multiple_choice":
            if not 3<=len(self.options)<=8 or any(not o.strip() or len(o)>1000 for o in self.options) or len({o.strip().casefold() for o in self.options})!=len(self.options) or not 2<=len(self.correct_indices)<len(self.options) or len(set(self.correct_indices))!=len(self.correct_indices) or any(i<0 or i>=len(self.options) for i in self.correct_indices) or self.correct_index is not None or self.rubric_version_id is not None:raise ValueError("Opciones múltiples y soluciones no válidas")
            if self.selection_score_rules is not None:
                if self.scoring!="exact":raise ValueError("Las reglas explícitas no se combinan con puntuación proporcional")
                combinations=set()
                full=tuple(sorted(self.correct_indices))
                for rule in self.selection_score_rules:
                    key=tuple(sorted(rule.indices))
                    if len(set(key))!=len(key) or any(i<0 or i>=len(self.options) for i in key) or key in combinations:
                        raise ValueError("Combinación de puntuación inválida o duplicada")
                    if rule.points>self.points or (rule.points==self.points)!=(key==full):
                        raise ValueError("Puntuación incompatible con la solución completa")
                    combinations.add(key)
                if full not in combinations:raise ValueError("Falta la puntuación de la solución completa")
        elif self.type=="true_false":
            if self.options not in ([],["Verdadero","Falso"]) or self.correct_index not in (0,1) or self.rubric_version_id is not None:raise ValueError("Afirmación de verdadero o falso no válida")
            self.options=["Verdadero","Falso"]
        elif self.type=="single_choice":
            if not 2<=len(self.options)<=8 or any(not o.strip() or len(o)>1000 for o in self.options) or len({o.strip().casefold() for o in self.options})!=len(self.options) or self.correct_index is None or self.correct_index>=len(self.options) or self.rubric_version_id is not None:raise ValueError("Opciones y solución no válidas")
        elif self.options or self.correct_index is not None or (not self.rubric_version_id and self.short_text_policy is None):raise ValueError("Respuesta escrita requiere rúbrica o política breve explícita")
        return self
class Create(Question):
    subject_id:int=Field(gt=0)
class Revise(Question):
    expected_version:int=Field(gt=0)
    revised_reference_answer:str|None=Field(default=None,max_length=4000)
def snapshot(conn,body,subject):
    data=body.model_dump(mode="json",exclude={"subject_id","expected_version","revised_reference_answer"})
    data["provenance"]="teacher_original"
    if body.image_id:
        img=conn.execute("SELECT description FROM bank_media WHERE id=%s AND subject_id=%s AND mime_type IN ('image/png','image/jpeg')",(body.image_id,subject)).fetchone()
        if not img or not img[0].strip():raise HTTPException(422,"Imagen compatible con descripción requerida")
        data["image_alt"]=img[0]
    if body.option_image_ids:
        data["option_images"]=[]
        for mid in body.option_image_ids:
            if mid is None:
                data["option_images"].append(None)
                continue
            img=conn.execute("SELECT description FROM bank_media WHERE id=%s AND subject_id=%s AND mime_type IN ('image/png','image/jpeg')",(mid,subject)).fetchone()
            if not img or not img[0].strip():raise HTTPException(422,"Imagen de alternativa compatible con descripción requerida")
            data["option_images"].append({"id":mid,"alt":img[0]})
    if body.stimulus_version_id:
        row=conn.execute("SELECT v.content FROM bank_stimulus_versions v JOIN bank_stimuli s ON s.id=v.stimulus_id WHERE v.id=%s AND s.subject_id=%s",(body.stimulus_version_id,subject)).fetchone()
        if not row:raise HTTPException(422,"Estímulo incompatible con materia")
        data["stimulus"]=row[0]["text"]
        data["stimulus_snapshot"]=row[0]
    if body.rubric_version_id:
        row=conn.execute("SELECT v.content FROM rubric_versions v JOIN rubrics r ON r.id=v.rubric_id WHERE v.id=%s AND r.subject_id=%s",(body.rubric_version_id,subject)).fetchone()
        if not row:raise HTTPException(422,"Rúbrica incompatible con materia")
        rubric=Rubric.model_validate(row[0])
        data["rubric"]=rubric.model_dump(mode="json")
        data["points"]=str(sum(c.levels[-1].points for c in rubric.criteria))
    return data
def audit(conn,qid,user):
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"bank_version_created:{qid}:teacher:{user['id']}",))
@router.get("")
def library(response:Response,subject_id:int|None=None,search:str=Query(default="",max_length=160),difficulty:Literal["basic","intermediate","advanced"]|None=None,limit:int=Query(default=50,ge=1,le=100),offset:int=Query(default=0,ge=0),grade_code:GradeCode|None=None,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"questions":conn.execute("""SELECT q.id,q.subject_id,q.owner_id,v.id AS version_id,v.version,v.content,v.review_status
        FROM bank_questions q JOIN LATERAL (SELECT * FROM bank_question_versions WHERE question_id=q.id ORDER BY version DESC LIMIT 1) v ON true
        WHERE (%s::integer IS NULL OR q.subject_id=%s)
        AND (%s::text IS NULL OR v.content->>'difficulty'=%s)
        AND (%s::text IS NULL OR v.content->>'grade_code'=%s)
        AND (strpos(lower(v.content->>'title'),lower(%s))>0 OR strpos(lower(v.content->>'prompt'),lower(%s))>0 OR strpos(lower(v.content->>'competency'),lower(%s))>0)
        ORDER BY q.id DESC LIMIT %s OFFSET %s""",(subject_id,subject_id,difficulty,difficulty,grade_code,grade_code,search,search,search,limit,offset)).fetchall(),"user_id":user["id"]}
@router.get("/{qid}/versions")
def history(qid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("SELECT id,version,content,review_status FROM bank_question_versions WHERE question_id=%s ORDER BY version DESC",(qid,)).fetchall()
        if not rows:raise HTTPException(404,"Pregunta no disponible")
        return {"versions":rows}
@router.post("",status_code=201)
def create(body:Create,user=Depends(manager)):
    with psycopg.connect() as conn:
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(body.subject_id,)).fetchone():raise HTTPException(422,"Materia no disponible")
        data=snapshot(conn,body,body.subject_id)
        qid=conn.execute("INSERT INTO bank_questions(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(body.subject_id,user["id"])).fetchone()[0]
        vid=conn.execute("INSERT INTO bank_question_versions(question_id,version,content,stimulus_version_id) VALUES (%s,1,%s,%s) RETURNING id",(qid,Jsonb(data),body.stimulus_version_id)).fetchone()[0]
        audit(conn,qid,user)
    return {"id":qid,"version":1,"version_id":vid}
@router.post("/{qid}/versions",status_code=201)
def revise(qid:int,body:Revise,user=Depends(manager)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT subject_id FROM bank_questions WHERE id=%s AND owner_id=%s FOR UPDATE",(qid,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Pregunta propia no disponible")
        current=conn.execute("SELECT max(version) FROM bank_question_versions WHERE question_id=%s",(qid,)).fetchone()[0]
        if current!=body.expected_version:raise HTTPException(409,"Existe una versión más reciente")
        data=snapshot(conn,body,row[0])
        previous=conn.execute("SELECT id,content FROM bank_question_versions WHERE question_id=%s AND version=%s",(qid,current)).fetchone()
        # Provenance of digitized released resources survives every revision.
        # It is server-owned metadata, not a field supplied by the editor.
        if previous[1].get("provenance")=="imported_unverified":
            data["provenance"]="imported_unverified"
        if previous[1].get("released_source"):
            data["provenance"]="released_resource_revised"
            data["released_source"]=previous[1]["released_source"]
            data["official_assessment"]=False
            data["revision_of"]=previous[0]
            if previous[1].get("reference_answer"):
                data["previous_reference_answer"]=previous[1]["reference_answer"]
                data["reference_requires_review"]=True
            elif previous[1].get("previous_reference_answer"):
                data["previous_reference_answer"]=previous[1]["previous_reference_answer"]
                data["reference_requires_review"]=True
        elif previous[1].get("ai_generation"):
            data["provenance"]="ai_assisted_revised"
            data["ai_generation"]=previous[1]["ai_generation"]
            data["revision_of"]=previous[0]
            # Do not silently retain a possibly obsolete reference answer.
            if previous[1].get("reference_answer"):
                data["previous_reference_answer"]=previous[1]["reference_answer"]
                data["reference_requires_review"]=True
            elif previous[1].get("previous_reference_answer"):
                data["previous_reference_answer"]=previous[1]["previous_reference_answer"]
                data["reference_requires_review"]=True
        if body.revised_reference_answer is not None:
            if body.type not in ("short_text","open_text") or not body.revised_reference_answer.strip():raise HTTPException(422,"Respuesta escrita de referencia no válida")
            data["reference_answer"]=body.revised_reference_answer.strip()
            data.pop("previous_reference_answer",None)
            data["reference_requires_review"]=False
        elif body.type not in ("short_text","open_text"):
            data.pop("previous_reference_answer",None)
            data.pop("reference_requires_review",None)
        vid=conn.execute("INSERT INTO bank_question_versions(question_id,version,content,stimulus_version_id) VALUES (%s,%s,%s,%s) RETURNING id",(qid,current+1,Jsonb(data),body.stimulus_version_id)).fetchone()[0]
        audit(conn,qid,user)
    return {"id":qid,"version":current+1,"version_id":vid}

REVIEW_CRITERIA={"curriculum":"Adecuación curricular a 2.º ESO","competency":"Correspondencia con la competencia","difficulty":"Dificultad adecuada","clarity":"Claridad del enunciado","language":"Corrección lingüística","ambiguity":"Ausencia de ambigüedades","solutions":"Validez de soluciones","rubric":"Adecuación de rúbrica (si procede)","media":"Calidad multimedia (si procede)","accessibility":"Accesibilidad","rights":"Originalidad y derechos de uso","bias":"Ausencia de sesgos injustificados"}
class ReviewTransition(BaseModel):
    expected_status:Literal["draft","in_review","validated","archived"]
    next_status:Literal["draft","in_review","validated","archived"]
    note:str=Field(default="",max_length=4000)
    checklist:dict[str,Literal["pass","fail","na"]]=Field(default_factory=dict,max_length=12)

@router.get("/versions/{vid}/review")
def review_history(vid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT v.id,v.review_status,q.owner_id FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id WHERE v.id=%s",(vid,)).fetchone()
        if not row:raise HTTPException(404,"Versión no disponible")
        events=conn.execute("SELECT actor_id,previous_status,next_status,note,created_at,checklist FROM question_review_events WHERE version_id=%s ORDER BY id DESC",(vid,)).fetchall()
        assignment=conn.execute("SELECT a.reviewer_id,t.idea_id,a.assigned_at FROM question_review_assignments a JOIN teachers t ON t.id=a.reviewer_id WHERE a.version_id=%s",(vid,)).fetchone()
    return {"version":row,"events":events,"user_id":user["id"],"assignment":assignment,"criteria":REVIEW_CRITERIA}

@router.post("/versions/{vid}/review")
def transition_review(vid:int,body:ReviewTransition,user=Depends(manager)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT v.review_status,q.owner_id FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id WHERE v.id=%s FOR UPDATE OF v",(vid,)).fetchone()
        if not row:raise HTTPException(404,"Versión no disponible")
        status,owner=row
        if status!=body.expected_status:raise HTTPException(409,"El estado ha cambiado")
        own=owner==user["id"]
        next_status=body.next_status
        allowed=(own and status=="draft" and next_status=="in_review") or (not own and status=="in_review" and next_status in ("validated","draft")) or (own and status in ("draft","validated") and next_status=="archived")
        if not allowed:raise HTTPException(403,"Transición no autorizada; la validación requiere otro gestor")
        assigned=conn.execute("SELECT reviewer_id FROM question_review_assignments WHERE version_id=%s",(vid,)).fetchone()
        if not own and assigned and assigned[0]!=user["id"]:raise HTTPException(403,"La revisión corresponde al gestor asignado")
        note=body.note.strip()
        if next_status in ("validated","draft","archived") and not note:raise HTTPException(422,"Justificación obligatoria")
        checks=body.checklist
        if set(checks)-set(REVIEW_CRITERIA) or any(v=="na" and k not in ("rubric","media") for k,v in checks.items()):raise HTTPException(422,"Lista de comprobación no válida")
        if next_status=="validated":
            if set(checks)!=set(REVIEW_CRITERIA) or "fail" in checks.values():raise HTTPException(422,"Complete favorablemente todas las comprobaciones")
            content=conn.execute("SELECT content FROM bank_question_versions WHERE id=%s",(vid,)).fetchone()[0]
            if content.get("type") in ("short_text","open_text") and not content.get("short_text_policy") and checks["rubric"]!="pass":raise HTTPException(422,"Debe comprobar la rúbrica")
            if (content.get("image_id") or content.get("option_images")) and checks["media"]!="pass":raise HTTPException(422,"Debe comprobar el recurso visual")
        elif next_status!="draft" and checks:raise HTTPException(422,"Lista reservada a decisiones de revisión")
        conn.execute("UPDATE bank_question_versions SET review_status=%s WHERE id=%s",(next_status,vid))
        conn.execute("INSERT INTO question_review_events(version_id,actor_id,previous_status,next_status,note,checklist) VALUES (%s,%s,%s,%s,%s,%s)",(vid,user["id"],status,next_status,note,Jsonb(checks)))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"question_review:{vid}:{status}:{next_status}:teacher:{user['id']}",))
    return {"version_id":vid,"review_status":next_status}

class AssignReviewer(BaseModel):
    reviewer_id:int=Field(gt=0)
    expected_reviewer_id:int|None=Field(default=None,gt=0)

@router.get("/versions/{vid}/reviewers")
def eligible_reviewers(vid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT q.owner_id FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id WHERE v.id=%s",(vid,)).fetchone()
        if not row or row["owner_id"]!=user["id"]:raise HTTPException(404,"Versión propia no disponible")
        return {"reviewers":conn.execute("SELECT id,idea_id FROM teachers WHERE id<>%s AND enabled AND password_hash IS NOT NULL AND 'manager'=ANY(roles) ORDER BY idea_id",(user["id"],)).fetchall()}

@router.put("/versions/{vid}/reviewer")
def assign_reviewer(vid:int,body:AssignReviewer,user=Depends(manager)):
    with psycopg.connect() as conn:
        row=conn.execute("SELECT v.review_status,q.owner_id FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id WHERE v.id=%s FOR UPDATE OF v",(vid,)).fetchone()
        if not row or row[1]!=user["id"]:raise HTTPException(404,"Versión propia no disponible")
        if row[0]!="in_review":raise HTTPException(409,"Solicite revisión antes de asignar")
        if body.reviewer_id==user["id"] or not conn.execute("SELECT 1 FROM teachers WHERE id=%s AND enabled AND password_hash IS NOT NULL AND 'manager'=ANY(roles)",(body.reviewer_id,)).fetchone():raise HTTPException(422,"Revisor no disponible")
        current=conn.execute("SELECT reviewer_id FROM question_review_assignments WHERE version_id=%s",(vid,)).fetchone()
        if (current[0] if current else None)!=body.expected_reviewer_id:raise HTTPException(409,"La asignación ha cambiado")
        conn.execute("INSERT INTO question_review_assignments(version_id,reviewer_id,assigned_by) VALUES (%s,%s,%s) ON CONFLICT(version_id) DO UPDATE SET reviewer_id=excluded.reviewer_id,assigned_by=excluded.assigned_by,assigned_at=clock_timestamp()",(vid,body.reviewer_id,user["id"]))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"question_reviewer_assigned:{vid}:reviewer:{body.reviewer_id}:teacher:{user['id']}",))
    return {"ok":True}

class PortableQuestion(Question):
    model_config={"extra":"forbid"}
    @model_validator(mode="after")
    def no_local_references(self):
        if self.image_id or any(x is not None for x in self.option_image_ids) or self.stimulus_version_id or self.rubric_version_id:
            raise ValueError("El paquete autocontenido no admite referencias locales")
        return self

class QuestionPackage(BaseModel):
    model_config={"extra":"forbid"}
    schema_version:Literal[1]
    subject_code:str=Field(min_length=1,max_length=40)
    questions:list[PortableQuestion]=Field(min_length=1,max_length=100)
    rights_confirmed:Literal[True]
    @model_validator(mode="after")
    def bounded(self):
        if len(self.model_dump_json().encode("utf-8"))>1024*1024:
            raise ValueError("Paquete superior a 1 MiB")
        return self

class PackageExport(BaseModel):
    model_config={"extra":"forbid"}
    version_ids:list[int]=Field(min_length=1,max_length=100)
    rights_confirmed:Literal[True]
    @model_validator(mode="after")
    def unique_versions(self):
        if any(v<=0 for v in self.version_ids) or len(set(self.version_ids))!=len(self.version_ids):
            raise ValueError("Identificadores de versión no válidos")
        return self

@router.post("/packages/export")
def export_package(body:PackageExport,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT v.id,v.question_id,v.content,v.review_status,s.code FROM bank_question_versions v
            JOIN bank_questions q ON q.id=v.question_id JOIN subjects s ON s.id=q.subject_id
            WHERE v.id=ANY(%s)""",(body.version_ids,)).fetchall()
        by_id={row["id"]:row for row in rows}
        if len(rows)!=len(body.version_ids):
            raise HTTPException(422,"Alguna versión no existe")
        if len({row["code"] for row in rows})!=1 or len({row["question_id"] for row in rows})!=len(rows):
            raise HTTPException(422,"Seleccione una sola materia y una revisión por pregunta")
        questions=[]
        from pydantic import ValidationError
        try:
            for vid in body.version_ids:
                row=by_id[vid]
                content=row["content"]
                if row["review_status"]!="validated" or content.get("provenance")!="teacher_original":
                    raise HTTPException(422,"Solo se exportan originales docentes validados")
                questions.append(PortableQuestion.model_validate({k:v for k,v in content.items() if k in Question.model_fields}))
            package=QuestionPackage(schema_version=1,subject_code=rows[0]["code"],questions=questions,rights_confirmed=True)
        except ValidationError:
            raise HTTPException(422,"Contenido no autocontenido o paquete superior al límite")
    return package.model_dump(mode="json")

@router.post("/packages/import",status_code=201)
def import_package(body:QuestionPackage,user=Depends(manager)):
    with psycopg.connect() as conn:
        subject=conn.execute("SELECT id FROM subjects WHERE code=%s AND active",(body.subject_code,)).fetchone()
        if not subject:raise HTTPException(422,"Materia del paquete no disponible")
        ids=[]
        for question in body.questions:
            data=snapshot(conn,question,subject[0])
            data["provenance"]="imported_unverified"
            qid=conn.execute("INSERT INTO bank_questions(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(subject[0],user["id"])).fetchone()[0]
            vid=conn.execute("INSERT INTO bank_question_versions(question_id,version,content,review_status) VALUES (%s,1,%s,'draft') RETURNING id",(qid,Jsonb(data))).fetchone()[0]
            audit(conn,qid,user)
            ids.append({"id":qid,"version_id":vid})
    return {"imported":len(ids),"questions":ids,"status":"draft"}

# Schema 2 uses package-local keys, never database IDs, for textual dependencies.
from stimuli import Stimulus

class PackageStimulus(Stimulus):
    model_config={"extra":"forbid"}

class PackageRubric(Rubric):
    model_config={"extra":"forbid"}

class PackageImage(BaseModel):
    model_config={"extra":"forbid"}
    mime_type:Literal["image/png","image/jpeg"]
    sha256:str=Field(pattern=r"^[0-9a-f]{64}$")
    data_base64:str=Field(min_length=4,max_length=13981016)
    title:str=Field(min_length=1,max_length=160)
    description:str=Field(min_length=1,max_length=2000)
    source_note:str=Field(min_length=1,max_length=500)
    def verified_payload(self):
        import base64,hashlib,binascii
        from media import normalize
        try:
            raw=base64.b64decode(self.data_base64,validate=True)
        except (ValueError,binascii.Error):
            raise HTTPException(422,"Imagen base64 inválida")
        if hashlib.sha256(raw).hexdigest()!=self.sha256:
            raise HTTPException(422,"Hash de imagen no coincide")
        mime,payload=normalize(raw)
        if mime!=self.mime_type or not self.description.strip() or not self.title.strip() or not self.source_note.strip():
            raise HTTPException(422,"Imagen o descripción incompatible")
        return payload

class LinkedPackageQuestion(BaseModel):
    model_config={"extra":"forbid"}
    question:dict
    stimulus_key:str|None=Field(default=None,max_length=64)
    rubric_key:str|None=Field(default=None,max_length=64)
    image_key:str|None=Field(default=None,max_length=64)
    option_image_keys:list[str|None]=Field(default_factory=list,max_length=8)

class LinkedQuestionPackage(BaseModel):
    model_config={"extra":"forbid"}
    schema_version:Literal[2,3]
    subject_code:str=Field(min_length=1,max_length=40)
    rights_confirmed:Literal[True]
    images:dict[str,PackageImage]=Field(default_factory=dict,max_length=50)
    stimuli:dict[str,PackageStimulus]=Field(default_factory=dict,max_length=100)
    rubrics:dict[str,PackageRubric]=Field(default_factory=dict,max_length=100)
    questions:list[LinkedPackageQuestion]=Field(min_length=1,max_length=100)
    @model_validator(mode="after")
    def check_manifest(self):
        import re
        if len(self.model_dump_json().encode("utf-8"))>(1024*1024 if self.schema_version==2 else 16*1024*1024):
            raise ValueError("Paquete superior al límite del esquema")
        refs={k for q in self.questions for k in [q.image_key,*q.option_image_keys] if k is not None}
        if refs!=set(self.images) or (self.schema_version==2 and (refs or any(q.option_image_keys for q in self.questions))):
            raise ValueError("Dependencias gráficas ausentes, sin utilizar o incompatibles con esquema")
        if any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",k) for k in (*self.stimuli,*self.rubrics,*self.images)):
            raise ValueError("Clave de dependencia no válida")
        if any(not s.title.strip() or not s.text.strip() for s in self.stimuli.values()):
            raise ValueError("Estímulo vacío")
        if {q.stimulus_key for q in self.questions if q.stimulus_key is not None}!=set(self.stimuli) or {q.rubric_key for q in self.questions if q.rubric_key is not None}!=set(self.rubrics):
            raise ValueError("Dependencias ausentes o sin utilizar")
        for item in self.questions:
            data=item.question
            if set(data)-set(Question.model_fields):
                raise ValueError("Campos de pregunta desconocidos")
            if any(data.get(k) is not None for k in ("image_id","stimulus_version_id","rubric_version_id")) or data.get("option_image_ids"):
                raise ValueError("No se admiten identificadores locales ni imágenes en este formato")
            image_ids={k:i+1 for i,k in enumerate(self.images)}
            Question.model_validate({**data,"stimulus_version_id":1 if item.stimulus_key else None,"rubric_version_id":1 if item.rubric_key else None,"image_id":image_ids.get(item.image_key),"option_image_ids":[image_ids.get(k) for k in item.option_image_keys]})
        return self

@router.post("/packages/export-linked")
def export_linked_package(body:PackageExport,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            rows=conn.execute("""SELECT v.id,v.question_id,v.content,v.review_status,q.subject_id,s.code
                FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id
                JOIN subjects s ON s.id=q.subject_id WHERE v.id=ANY(%s)""",(body.version_ids,)).fetchall()
            by_id={row["id"]:row for row in rows}
            if len(rows)!=len(body.version_ids) or len({r["subject_id"] for r in rows})!=1 or len({r["question_id"] for r in rows})!=len(rows):
                raise HTTPException(422,"Seleccione versiones existentes de una materia y una por pregunta")
            stimuli={}
            rubrics={}
            images={}
            image_keys={}
            import base64,hashlib
            def resolve_image(mid,subject_id):
                if mid is None:return None
                if mid in image_keys:return image_keys[mid]
                resource=conn.execute("""SELECT m.mime_type,m.sha256,m.payload,m.title,m.description,m.source_note,
                    (SELECT decision FROM media_reviews WHERE media_id=m.id ORDER BY id DESC LIMIT 1) AS decision,
                    EXISTS(SELECT 1 FROM released_media_transfers WHERE media_id=m.id) AS released
                    FROM bank_media m WHERE m.id=%s AND m.subject_id=%s""",(mid,subject_id)).fetchone()
                if not resource or resource["mime_type"] not in ("image/png","image/jpeg") or resource["decision"]!="validated" or resource["released"] or resource["source_note"].startswith("Importado sin acreditar:"):
                    raise HTTPException(422,"Imagen sin revisión favorable o de procedencia incompatible")
                payload=bytes(resource["payload"])
                if hashlib.sha256(payload).hexdigest()!=resource["sha256"]:
                    raise HTTPException(422,"Integridad de imagen no válida")
                if len(images)>=50:raise HTTPException(422,"Demasiadas imágenes")
                key="i"+str(len(images)+1)
                images[key]=PackageImage(mime_type=resource["mime_type"],sha256=resource["sha256"],data_base64=base64.b64encode(payload).decode("ascii"),title=resource["title"],description=resource["description"],source_note=resource["source_note"])
                image_keys[mid]=key
                return key
            questions=[]
            from pydantic import ValidationError
            try:
                for vid in body.version_ids:
                    row=by_id[vid]
                    content=row["content"]
                    if row["review_status"]!="validated" or content.get("provenance")!="teacher_original":
                        raise HTTPException(422,"Solo se exportan originales docentes validados")
                    image_key=resolve_image(content.get("image_id"),row["subject_id"])
                    option_image_keys=[resolve_image(mid,row["subject_id"]) for mid in content.get("option_image_ids",[])]
                    stimulus_key=rubric_key=None
                    if content.get("stimulus_version_id"):
                        dependency=conn.execute("""SELECT v.content FROM bank_stimulus_versions v JOIN bank_stimuli s ON s.id=v.stimulus_id
                            WHERE v.id=%s AND s.subject_id=%s""",(content["stimulus_version_id"],row["subject_id"])).fetchone()
                        if not dependency or dependency["content"].get("provenance")!="teacher_original":
                            raise HTTPException(422,"Estímulo sin procedencia original acreditada")
                        stimulus_key="s"+str(list(dict.fromkeys(r["content"].get("stimulus_version_id") for r in rows if r["content"].get("stimulus_version_id"))).index(content["stimulus_version_id"])+1)
                        stimuli[stimulus_key]=PackageStimulus.model_validate({k:v for k,v in dependency["content"].items() if k in Stimulus.model_fields})
                    if content.get("rubric_version_id"):
                        dependency=conn.execute("""SELECT v.content FROM rubric_versions v JOIN rubrics r ON r.id=v.rubric_id
                            WHERE v.id=%s AND r.subject_id=%s""",(content["rubric_version_id"],row["subject_id"])).fetchone()
                        if not dependency or dependency["content"].get("provenance","teacher_original")!="teacher_original" or dependency["content"].get("ai_generation"):
                            raise HTTPException(422,"Rúbrica de procedencia incompatible")
                        rubric_key="r"+str(list(dict.fromkeys(r["content"].get("rubric_version_id") for r in rows if r["content"].get("rubric_version_id"))).index(content["rubric_version_id"])+1)
                        rubrics[rubric_key]=PackageRubric.model_validate({k:v for k,v in dependency["content"].items() if k in Rubric.model_fields})
                    data={k:v for k,v in content.items() if k in Question.model_fields and k not in ("stimulus_version_id","rubric_version_id","image_id","option_image_ids")}
                    questions.append(LinkedPackageQuestion(question=data,stimulus_key=stimulus_key,rubric_key=rubric_key,image_key=image_key,option_image_keys=option_image_keys))
                if sum(len(base64.b64decode(image.data_base64)) for image in images.values())>10*1024*1024:
                    raise HTTPException(422,"Imágenes superiores a 10 MiB")
                package=LinkedQuestionPackage(schema_version=3 if images else 2,subject_code=rows[0]["code"],rights_confirmed=True,stimuli=stimuli,rubrics=rubrics,images=images,questions=questions)
            except ValidationError:
                raise HTTPException(422,"Dependencias incompatibles o paquete superior al límite")
    return package.model_dump(mode="json")

@router.post("/packages/import-linked",status_code=201)
def import_linked_package(body:LinkedQuestionPackage,user=Depends(manager)):
    import hashlib
    payloads={key:image.verified_payload() for key,image in body.images.items()}
    if sum(map(len,payloads.values()))>10*1024*1024:
        raise HTTPException(422,"Imágenes normalizadas superiores a 10 MiB")
    with psycopg.connect() as conn:
        return insert_linked_package(conn,body,user,payloads)

def insert_linked_package(conn,body,user,payloads):
    """Reuse the linked import transaction for whole-exam drafts."""
    import hashlib
    subject=conn.execute("SELECT id FROM subjects WHERE code=%s AND active",(body.subject_code,)).fetchone()
    if not subject:raise HTTPException(422,"Materia del paquete no disponible")
    sid=subject[0]
    images={}
    for key,image in body.images.items():
        payload=payloads[key]
        digest=hashlib.sha256(payload).hexdigest()
        note=("Importado sin acreditar: "+image.source_note)[:500]
        images[key]=conn.execute("""INSERT INTO bank_media(subject_id,owner_id,title,mime_type,sha256,payload,description,transcript,source_note)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(sid,user["id"],image.title,image.mime_type,digest,payload,image.description,"",note)).fetchone()[0]
    stimuli={}
    rubrics={}
    for key,stim in body.stimuli.items():
        ident=conn.execute("INSERT INTO bank_stimuli(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(sid,user["id"])).fetchone()[0]
        stimuli[key]=conn.execute("INSERT INTO bank_stimulus_versions(stimulus_id,version,content) VALUES (%s,1,%s) RETURNING id",(ident,Jsonb({**stim.model_dump(mode="json"),"type":"text","provenance":"imported_unverified"}))).fetchone()[0]
    for key,rubric in body.rubrics.items():
        ident=conn.execute("INSERT INTO rubrics(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(sid,user["id"])).fetchone()[0]
        rubrics[key]=conn.execute("INSERT INTO rubric_versions(rubric_id,version,content) VALUES (%s,1,%s) RETURNING id",(ident,Jsonb({**rubric.model_dump(mode="json"),"provenance":"imported_unverified"}))).fetchone()[0]
    ids=[]
    for item in body.questions:
        question=Question.model_validate({**item.question,"stimulus_version_id":stimuli.get(item.stimulus_key),"rubric_version_id":rubrics.get(item.rubric_key),"image_id":images.get(item.image_key),"option_image_ids":[images.get(k) for k in item.option_image_keys]})
        data=snapshot(conn,question,sid)
        data["provenance"]="imported_unverified"
        qid=conn.execute("INSERT INTO bank_questions(subject_id,owner_id) VALUES (%s,%s) RETURNING id",(sid,user["id"])).fetchone()[0]
        vid=conn.execute("INSERT INTO bank_question_versions(question_id,version,content,stimulus_version_id,review_status) VALUES (%s,1,%s,%s,'draft') RETURNING id",(qid,Jsonb(data),question.stimulus_version_id)).fetchone()[0]
        audit(conn,qid,user)
        ids.append({"id":qid,"version_id":vid})
    return {"imported":len(ids),"questions":ids,"stimuli":len(stimuli),"rubrics":len(rubrics),"images":len(images),"status":"draft","subject_id":sid,"stimulus_keys":stimuli,"rubric_keys":rubrics,"image_keys":images}

@router.get("/inventory")
def inventory(response:Response,user=Depends(manager)):
    """Count question entities by latest revision, never count historical versions as new items."""
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            rows=conn.execute("""SELECT s.id AS subject_id,s.code AS subject_code,s.name AS subject_name,
                COALESCE(v.content->>'provenance','unknown') AS provenance,
                v.review_status,COALESCE(v.content->>'type','unknown') AS question_type,
                count(*) AS question_count
                FROM bank_questions q JOIN subjects s ON s.id=q.subject_id
                JOIN LATERAL (SELECT content,review_status FROM bank_question_versions
                    WHERE question_id=q.id ORDER BY version DESC LIMIT 1) v ON true
                GROUP BY 1,2,3,4,5,6 ORDER BY 2,4,5,6""").fetchall()
            counts=conn.execute("SELECT count(*) AS question_entities,(SELECT count(*) FROM bank_question_versions) AS revisions FROM bank_questions").fetchone()
            subjects=conn.execute("SELECT id,code,name,active FROM subjects ORDER BY code").fetchall()
    return {"subjects":subjects,"counts":counts,"groups":rows,"basis":"latest_revision_per_question"}

@router.get("/review-queue")
def review_queue(response:Response,subject_id:int|None=None,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"questions":conn.execute("SELECT q.id,q.subject_id,v.id AS version_id,v.version,v.content->>'title' AS title,a.assigned_at FROM question_review_assignments a JOIN bank_question_versions v ON v.id=a.version_id JOIN bank_questions q ON q.id=v.question_id WHERE a.reviewer_id=%s AND v.review_status='in_review' AND (%s::integer IS NULL OR q.subject_id=%s) ORDER BY a.assigned_at LIMIT 100",(user["id"],subject_id,subject_id)).fetchall()}

@router.get("/versions/{vid}/detail")
def review_detail(vid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT q.id,q.subject_id,q.owner_id,v.id AS version_id,v.version,v.content,v.review_status FROM bank_question_versions v JOIN bank_questions q ON q.id=v.question_id WHERE v.id=%s",(vid,)).fetchone()
        if not row:raise HTTPException(404,"Versión no disponible")
        return row
