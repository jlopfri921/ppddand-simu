from decimal import Decimal, ROUND_HALF_UP
import json
import unicodedata
from numeric_answers import parse_number
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field
from teachers import require_roles, recheck_teacher_write

router=APIRouter(prefix="/api/teacher")
manager=require_roles("manager")
corrector=require_roles("corrector")
reader=require_roles("manager","corrector")

class Assignment(BaseModel):
    teacher_ids:list[int]=Field(max_length=20)

def access(conn,cid,user,owner_only=False):
    row=conn.execute("""SELECT id,status,exam_version_id FROM convocations c WHERE id=%s
        AND ((%s AND created_by=%s) OR (%s AND EXISTS
        (SELECT 1 FROM convocation_correctors a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) FOR UPDATE""",
        (cid,"manager" in user["roles"],user["id"],not owner_only and "corrector" in user["roles"],user["id"])).fetchone()
    if not row:raise HTTPException(404,"Convocatoria no disponible")
    return row

@router.get("/correctors")
def correctors(user=Depends(manager)):
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"teachers":conn.execute("SELECT id,idea_id FROM teachers WHERE enabled AND password_hash IS NOT NULL AND 'corrector'=ANY(roles) ORDER BY idea_id").fetchall()}

@router.get("/convocations/{cid}/correctors")
def assigned_correctors(cid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        access(conn,cid,user,True)
        return {"teacher_ids":[r[0] for r in conn.execute("SELECT teacher_id FROM convocation_correctors WHERE convocation_id=%s ORDER BY teacher_id",(cid,)).fetchall()]}

@router.get("/convocations/{cid}/correctors/workload")
def corrector_workload(cid:int,response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        owner=conn.execute("SELECT id FROM convocations WHERE id=%s AND created_by=%s",(cid,user["id"])).fetchone()
        if not owner:raise HTTPException(404,"Convocatoria no disponible")
        rows=conn.execute("""WITH activity AS (
            SELECT corrected_by AS teacher_id, count(*) AS individual, 0::bigint AS grouped, max(corrected_at) AS latest
            FROM correction_items WHERE convocation_id=%s AND corrected_by IS NOT NULL GROUP BY corrected_by
            UNION ALL
            SELECT corrected_by,0::bigint,count(*),max(corrected_at)
            FROM grouped_correction_items WHERE convocation_id=%s AND corrected_by IS NOT NULL GROUP BY corrected_by
        ), totals AS (SELECT teacher_id,sum(individual)::integer AS individual,sum(grouped)::integer AS grouped,max(latest) AS latest FROM activity GROUP BY teacher_id),
        assigned AS (SELECT teacher_id FROM convocation_correctors WHERE convocation_id=%s)
        SELECT t.id,t.idea_id,(a.teacher_id IS NOT NULL) AS assigned,
            COALESCE(v.individual,0) AS individual,COALESCE(v.grouped,0) AS grouped,v.latest
        FROM teachers t LEFT JOIN totals v ON v.teacher_id=t.id LEFT JOIN assigned a ON a.teacher_id=t.id
        WHERE v.teacher_id IS NOT NULL OR a.teacher_id IS NOT NULL ORDER BY t.idea_id""",(cid,cid,cid)).fetchall()
        pending=conn.execute("""SELECT
            (SELECT count(*) FROM correction_items WHERE convocation_id=%s AND status='pending') AS individual,
            (SELECT count(*) FROM grouped_correction_items WHERE convocation_id=%s AND status='pending') AS grouped,
            EXISTS(SELECT 1 FROM correction_runs WHERE convocation_id=%s) AS started""",(cid,cid,cid)).fetchone()
    return {"teachers":rows,"pending":pending}

class TaskDistribution(BaseModel):
    mode: str = Field(pattern="^(individual|grouped|participant|shared)$")

@router.put("/convocations/{cid}/correctors/tasks")
def distribute_tasks(cid:int,body:TaskDistribution,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=access(conn,cid,user,True)
        if row[1]!="closed":raise HTTPException(409,"Cierre la convocatoria antes de distribuir tareas")
        teachers=[r[0] for r in conn.execute("""SELECT a.teacher_id FROM convocation_correctors a JOIN teachers t ON t.id=a.teacher_id
            WHERE a.convocation_id=%s AND t.enabled AND 'corrector'=ANY(t.roles) ORDER BY a.teacher_id""",(cid,)).fetchall()]
        if body.mode!="shared" and not teachers:raise HTTPException(409,"Asigne correctores activos")
        if body.mode!="shared" and not conn.execute("SELECT 1 FROM correction_runs WHERE convocation_id=%s",(cid,)).fetchone():raise HTTPException(409,"Ejecute primero la corrección automática")
        conn.execute("DELETE FROM correction_tasks WHERE convocation_id=%s",(cid,))
        tasks=[]
        if body.mode!="shared":
            tasks=conn.execute("""SELECT position,'individual',question_id FROM correction_items WHERE convocation_id=%s AND status='pending'
                UNION ALL SELECT position,'grouped',group_id FROM grouped_correction_items WHERE convocation_id=%s AND status='pending' ORDER BY 2,3,1""",(cid,cid)).fetchall()
            keys={}
            for pos,kind,item in tasks:
                key=pos if body.mode=="participant" else (kind,item) if body.mode=="individual" or (body.mode=="grouped" and kind=="grouped") else (kind,item,pos)
                if key not in keys:keys[key]=teachers[len(keys)%len(teachers)]
                conn.execute("INSERT INTO correction_tasks VALUES (%s,%s,%s,%s,%s)",(cid,pos,kind,item,keys[key]))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"correction_tasks:{cid}:{body.mode}:teacher:{user['id']}",))
    return {"assigned_count":len(tasks),"mode":body.mode}

@router.get("/convocations/{cid}/correctors/tasks")
def list_tasks(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        access(conn,cid,user)
        rows=conn.execute("""SELECT x.position,x.kind,x.item_id,x.teacher_id FROM correction_tasks x
            JOIN convocation_correctors a ON a.convocation_id=x.convocation_id AND a.teacher_id=x.teacher_id
            JOIN teachers t ON t.id=a.teacher_id AND t.enabled AND 'corrector'=ANY(t.roles)
            WHERE x.convocation_id=%s AND ((x.kind='individual' AND EXISTS(SELECT 1 FROM correction_items i WHERE i.convocation_id=x.convocation_id AND i.position=x.position AND i.question_id=x.item_id AND i.status='pending'))
            OR (x.kind='grouped' AND EXISTS(SELECT 1 FROM grouped_correction_items g WHERE g.convocation_id=x.convocation_id AND g.position=x.position AND g.group_id=x.item_id AND g.status='pending')))
            ORDER BY x.kind,x.item_id,x.position""",(cid,)).fetchall()
    return {"teacher_id":user["id"],"tasks":[{"position":p,"kind":k,"item_id":i,"teacher_id":t} for p,k,i,t in rows]}

@router.put("/convocations/{cid}/correctors")
def assign(cid:int,body:Assignment,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=access(conn,cid,user,True)
        if row[1]=="cancelled":raise HTTPException(409,"Convocatoria cancelada")
        ids=sorted(set(body.teacher_ids))
        for tid in ids:
            if not conn.execute("SELECT 1 FROM teachers WHERE id=%s AND enabled AND password_hash IS NOT NULL AND 'corrector'=ANY(roles)",(tid,)).fetchone():raise HTTPException(422,"Corrector no disponible")
        conn.execute("DELETE FROM convocation_correctors WHERE convocation_id=%s",(cid,))
        for tid in ids:conn.execute("INSERT INTO convocation_correctors VALUES (%s,%s)",(cid,tid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"correctors_assigned:{cid}:teacher:{user['id']}",))
    return {"ok":True}

@router.get("/correction/convocations")
def list_assigned(response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        entries=conn.execute("""SELECT c.id,c.title,c.status,g.name AS group_name,s.name AS subject_name,y.start_year AS academic_start_year,g.grade_code,s.id AS subject_id,c.closed_at,c.exam_version_id
          FROM convocations c JOIN training_groups g ON g.id=c.group_id JOIN academic_years y ON y.id=g.year_id JOIN subjects s ON s.id=c.subject_id
          WHERE c.status='closed' AND ((%s AND c.created_by=%s) OR (%s AND EXISTS
          (SELECT 1 FROM convocation_correctors a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) ORDER BY c.id DESC""",
          ("manager" in user["roles"],user["id"],"corrector" in user["roles"],user["id"])).fetchall()
    # Use the same completeness rules as the correction detail, not a global score proxy.
    visible=[]
    with psycopg.connect() as conn:
        for entry in entries:
            cid=entry["id"]
            try:
                current=access(conn,cid,user)
            except HTTPException as exc:
                if exc.status_code==404:continue
                raise
            if current[1]!="closed":continue
            entry.pop("exam_version_id")
            snapshot=correction_snapshot(conn,cid,current)
            visible.append(entry)
            rows=snapshot["participants"]
            submitted=[p for p in rows if p["submitted"]]
            complete=sum(p["evaluation_complete"] for p in submitted)
            entry.update({"registered_count":len(rows),"submitted_count":len(submitted),"complete_count":complete,
                "pending_item_count":sum(i["score"] is None for p in submitted for i in p["items"]+p["grouped_items"]) if snapshot["corrected"] else None,
                "correction_state":"no_submissions" if not submitted else "not_started" if not snapshot["corrected"] else "complete" if complete==len(submitted) else "pending"})
    return {"convocations":visible}

def score_item(q,choice,text=None,choices=None):
    maximum=Decimal(str(q["points"]))
    if q["type"]=="numeric":
        if not text or not text.strip():return "omitted",Decimal(0),maximum
        try:correct=abs(parse_number(text)-Decimal(str(q["numeric_value"])))<=Decimal(str(q.get("numeric_tolerance",0)))
        except ValueError:correct=False
        return ("correct",maximum,maximum) if correct else ("incorrect",Decimal(0),maximum)
    if q["type"]=="table_fill":
        if not text:return "omitted",Decimal(0),maximum
        values=json.loads(text)
        if not any(v.strip() for v in values):return "omitted",Decimal(0),maximum
        cells=[c for r in q["table_rows"] for c in r if c["answers"] or c["numeric_value"] is not None]
        def norm(v):
            v=unicodedata.normalize("NFC",v.strip())
            return v if q.get("case_sensitive") else v.casefold()
        hits=0
        for v,c in zip(values,cells):
            if c["numeric_value"] is not None:
                try:ok=abs(parse_number(v)-Decimal(str(c["numeric_value"])))<=Decimal(str(c["tolerance"]))
                except ValueError:ok=False
            else:ok=norm(v) in {norm(a) for a in c["answers"]}
            hits+=int(ok)
        if hits==len(cells):return "correct",maximum,maximum
        if q.get("scoring")!="partial":return "incorrect",Decimal(0),maximum
        score=(maximum*Decimal(hits)/Decimal(len(cells))).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP)
        return ("correct" if score==maximum else "partial" if score>0 else "incorrect"),score,maximum
    if q["type"]=="cloze":
        if not text:return "omitted",Decimal(0),maximum
        answers=json.loads(text)
        if not any(v.strip() for v in answers):return "omitted",Decimal(0),maximum
        def normalize(v):
            v=unicodedata.normalize("NFC",v.strip())
            return v if q.get("case_sensitive") else v.casefold()
        hits=sum(normalize(v) in {normalize(a) for a in accepted} for v,accepted in zip(answers,q["gaps"]))
        if hits==len(q["gaps"]):return "correct",maximum,maximum
        if q.get("scoring")!="partial":return "incorrect",Decimal(0),maximum
        score=(maximum*Decimal(hits)/Decimal(len(q["gaps"]))).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP)
        return ("correct" if score==maximum else "partial" if score>0 else "incorrect"),score,maximum
    if q["type"] in ("matching","ordering"):
        if not choices or all(v<0 for v in choices):return "omitted",Decimal(0),maximum
        hits=sum(a==b for a,b in zip(choices,q["correct_indices"]))
        if hits==len(q["correct_indices"]):return "correct",maximum,maximum
        if q.get("scoring")!="partial":return "incorrect",Decimal(0),maximum
        score=(maximum*Decimal(hits)/Decimal(len(q["correct_indices"]))).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP)
        return ("correct" if score==maximum else "partial" if score>0 else "incorrect"),score,maximum
    if q["type"]=="multiple_choice":
        if not choices:return "omitted",Decimal(0),maximum
        selected,correct=set(choices),set(q["correct_indices"])
        if q.get("selection_score_rules") is not None:
            # Explicit, locally reviewed scores override proportional scoring.
            # Unlisted nonempty combinations receive zero.
            rules=q["selection_score_rules"]
            matched=next((r for r in rules if set(r["indices"])==selected),None)
            score=Decimal(str(matched["points"])) if matched else Decimal(0)
            if not score.is_finite() or not 0<=score<=maximum:
                raise ValueError("Invalid explicit selection score")
            return ("correct" if score==maximum else "partial" if score>0 else "incorrect"),score,maximum
        if selected==correct:return "correct",maximum,maximum
        if q.get("scoring")!="partial":return "incorrect",Decimal(0),maximum
        hits=max(0,len(selected&correct)-len(selected-correct))
        score=(maximum*Decimal(hits)/Decimal(len(correct))).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP)
        return ("correct" if score==maximum else "partial" if score>0 else "incorrect"),score,maximum
    if q["type"]=="short_text" and q.get("short_text_policy") is not None:
        if not text or not text.strip():return "omitted",Decimal(0),maximum
        # Validate the immutable policy before applying it; do not infer tolerances.
        from bank import ShortTextPolicy
        policy=ShortTextPolicy.model_validate(q["short_text_policy"])
        def normalize(v):
            v=unicodedata.normalize("NFC",v.strip())
            if policy.ignore_accents:
                v=unicodedata.normalize("NFC","".join(c for c in unicodedata.normalize("NFD",v) if unicodedata.category(c)!="Mn"))
            return v if policy.case_sensitive else v.casefold()
        correct=normalize(text) in {normalize(v) for v in policy.accepted_answers}
        return ("correct",maximum,maximum) if correct else ("incorrect",Decimal(0),maximum)
    if q["type"] in ("open_text","short_text"):
        return ("pending",None,maximum) if text and text.strip() else ("omitted",Decimal(0),maximum)
    if q["type"] not in ("single_choice","true_false","hotspot"):return "pending",None,maximum
    if choice is None:return "omitted",Decimal(0),maximum
    if choice==q["correct_index"]:return "correct",maximum,maximum
    return "incorrect",Decimal(0),maximum

@router.post("/convocations/{cid}/correction/run")
def run(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=access(conn,cid,user)
        if row[1]!="closed" or not row[2]:raise HTTPException(409,"Cierre la convocatoria antes de corregir")
        if conn.execute("SELECT 1 FROM correction_runs WHERE convocation_id=%s",(cid,)).fetchone():
            return {"corrected":True,"already_exists":True}
        content=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]
        questions=content["questions"]
        groups=[g for u in content.get("units",[]) for g in u.get("grouped_rubrics",[])]
        grouped_ids={qid for g in groups for qid in g["question_ids"]}
        positions=conn.execute("SELECT position FROM participants WHERE convocation_id=%s AND submitted_at IS NOT NULL",(cid,)).fetchall()
        answers={(p,q):(a,t,cs) for p,q,a,t,cs in conn.execute("SELECT position,question_id,choice,answer_text,choices FROM student_answers WHERE convocation_id=%s",(cid,)).fetchall()}
        for (pos,) in positions:
            for g in groups:
                answered=any((answers.get((pos,qid),(None,None,None))[1] or "").strip() for qid in g["question_ids"])
                conn.execute("INSERT INTO grouped_correction_items(convocation_id,position,group_id,status,score,max_score) VALUES (%s,%s,%s,%s,%s,%s)",(cid,pos,g["id"],"pending" if answered else "omitted",None if answered else Decimal(0),Decimal(str(g["points"]))))
            for q in questions:
                if q["id"] in grouped_ids:continue
                status,score,maximum=score_item(q,*answers.get((pos,q["id"]),(None,None,None)))
                conn.execute("INSERT INTO correction_items(convocation_id,position,question_id,status,score,max_score) VALUES (%s,%s,%s,%s,%s,%s)",(cid,pos,q["id"],status,score,maximum))
        conn.execute("INSERT INTO correction_runs(convocation_id,teacher_id) VALUES (%s,%s)",(cid,user["id"]))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"correction_run:{cid}:teacher:{user['id']}",))
    return {"corrected":True,"already_exists":False}

def criterion_codes(rubric,levels):
    # No inferred level for omissions, pending corrections or legacy records.
    if not rubric or levels is None:return []
    criteria=rubric.get("criteria",[])
    if len(criteria)!=len(levels):return []
    result=[]
    for index,(criterion,level_index) in enumerate(zip(criteria,levels)):
        if not isinstance(level_index,int) or not 0<=level_index<len(criterion["levels"]):return []
        level=criterion["levels"][level_index]
        if level.get("response_code") is not None:
            result.append({"criterion_index":index,"title":criterion["title"],"level_index":level_index,"label":level["label"],"response_code":level["response_code"]})
    return result

def correction_integrity(snapshot):
    findings=[]
    missing_codes=0
    for p in snapshot["participants"]:
        for item in p["items"]+p["grouped_items"]:
            score=item["score"]
            maximum=item["max_score"]
            key=item.get("question_id",item.get("group_id"))
            status=item["status"]
            valid=maximum>0 and (score is None if status=="pending" else score is not None and 0<=score<=maximum)
            if valid and score is not None:
                valid=(status=="correct" and score==maximum) or (status in ("incorrect","omitted") and score==0) or (status=="partial" and 0<score<maximum)
            if not valid:
                findings.append({"position":p["position"],"item":key,"issue":"score_status_mismatch"})
            if item.get("response_code_missing"):missing_codes+=1
    return {"inconsistency_count":len(findings),"findings":findings[:1000],"truncated":len(findings)>1000,"missing_response_codes":missing_codes}

def validation_state(conn,cid):
    row=conn.execute("SELECT validated_by,validated_at,history_acknowledged,note FROM correction_validation WHERE convocation_id=%s",(cid,)).fetchone()
    return {"validated":bool(row),"validated_by":row[0] if row else None,"validated_at":row[1] if row else None,"history_acknowledged":row[2] if row else None,"note":row[3] if row else None}

def require_editable(conn,cid):
    if validation_state(conn,cid)["validated"]:raise HTTPException(409,"Corrección validada; solicite reapertura al gestor")

class ValidationInput(BaseModel):
    note:str=Field(min_length=10,max_length=1000)
    acknowledge_discrepancies:bool=False

@router.put("/convocations/{cid}/correction-validation")
def validate_correction(cid:int,body:ValidationInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=access(conn,cid,user,True)
        require_editable(conn,cid)
        snapshot=correction_snapshot(conn,cid,row)
        submitted=[p for p in snapshot["participants"] if p["submitted"]]
        integrity=correction_integrity(snapshot)
        if not snapshot["corrected"] or not submitted or any(not p["evaluation_complete"] for p in submitted):raise HTTPException(409,"Existen evaluaciones pendientes o no hay entregas")
        if integrity["inconsistency_count"]:raise HTTPException(409,"Existen inconsistencias de puntuación")
        count=conn.execute("""SELECT count(*) FROM correction_history WHERE convocation_id=%s AND previous_teacher_id IS NOT NULL AND previous_teacher_id<>teacher_id AND (previous_levels IS DISTINCT FROM new_levels OR previous_score IS DISTINCT FROM new_score)""",(cid,)).fetchone()[0]
        if count and not body.acknowledge_discrepancies:raise HTTPException(409,"Revise y confirme las discrepancias")
        if len(body.note.strip())<10:raise HTTPException(422,"Indique una justificación")
        conn.execute("INSERT INTO correction_validation(convocation_id,validated_by,history_acknowledged,note) VALUES (%s,%s,%s,%s)",(cid,user["id"],count,body.note.strip()))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"correction_validated:{cid}:teacher:{user['id']}",))
        return validation_state(conn,cid)

@router.post("/convocations/{cid}/correction-validation/reopen")
def reopen_correction(cid:int,body:ValidationInput,user=Depends(manager)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        access(conn,cid,user,True)
        if len(body.note.strip())<10:raise HTTPException(422,"Indique el motivo de reapertura")
        if not validation_state(conn,cid)["validated"]:raise HTTPException(409,"La corrección no está validada")
        conn.execute("DELETE FROM correction_validation WHERE convocation_id=%s",(cid,))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"correction_reopened:{cid}:teacher:{user['id']}:reason:{body.note.strip()}",))
        return validation_state(conn,cid)

@router.get("/convocations/{cid}/correction")
def results(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        row=access(conn,cid,user)
        snapshot=correction_snapshot(conn,cid,row)
        snapshot["integrity"]=correction_integrity(snapshot)
        snapshot["validation"]=validation_state(conn,cid)
        snapshot["can_validate"]="manager" in user["roles"] and bool(conn.execute("SELECT 1 FROM convocations WHERE id=%s AND created_by=%s",(cid,user["id"])).fetchone())
        return snapshot


def correction_snapshot(conn,cid,row):
    if row[1]!="closed":raise HTTPException(409,"Convocatoria no cerrada")
    content=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone() if row[2] else None
    units=content[0].get("units",[]) if content else []
    weighted=bool(units) and all("weight" in u for u in units)
    result_scale=content[0].get("result_scale") if content else None
    corrected=bool(conn.execute("SELECT 1 FROM correction_runs WHERE convocation_id=%s",(cid,)).fetchone())
    participants=conn.execute("SELECT position,submitted_at IS NOT NULL,finish_reason FROM participants WHERE convocation_id=%s ORDER BY position",(cid,)).fetchall()
    items=conn.execute("SELECT position,question_id,status,score,max_score,manual_levels FROM correction_items WHERE convocation_id=%s ORDER BY position,question_id",(cid,)).fetchall()
    grouped_items=conn.execute("SELECT position,group_id,status,score,max_score,manual_levels FROM grouped_correction_items WHERE convocation_id=%s ORDER BY position,group_id",(cid,)).fetchall()
    assigned=[r[0] for r in conn.execute("SELECT teacher_id FROM convocation_correctors WHERE convocation_id=%s ORDER BY teacher_id",(cid,)).fetchall()]
    groups={g["id"]:g for u in units for g in u.get("grouped_rubrics",[])}
    competency_group_ids={gid for gid,g in groups.items() if g.get("competency_only")}
    member_ids={qid for g in groups.values() for qid in g["question_ids"]}
    expected_questions={q["id"] for q in content[0]["questions"]}-member_ids if content else set()
    grouped_by_position={}
    for p,gid,status,score,maximum,levels in grouped_items:
        g=groups.get(gid)
        if g is None:raise HTTPException(409,"Corrección agrupada incompatible con el modelo")
        grouped_by_position.setdefault(p,[]).append({"group_id":gid,"title":g["title"],"question_ids":g["question_ids"],"status":status,"score":float(score) if score is not None else None,"max_score":float(maximum),"manual":levels is not None or status=="pending","criterion_codes":criterion_codes(g.get("rubric"),levels),**({"competency_only":True,"competency":g["rubric"]["competency"]} if gid in competency_group_ids else {})})
    question_codings={q["id"]:q.get("response_coding") for q in content[0]["questions"]} if content else {}
    question_rubrics={q["id"]:q.get("rubric") for q in content[0]["questions"]} if content else {}
    by_position={}
    for p,q,s,v,m,levels in items:
        item={"question_id":q,"status":s,"score":float(v) if v is not None else None,"max_score":float(m),"manual":levels is not None or s=="pending","criterion_codes":criterion_codes(question_rubrics.get(q),levels)}
        coding=question_codings.get(q)
        if coding is not None:
            # Codes are labels of the immutable item version, not arithmetic scores.
            item["response_code"]=coding.get(s) if s!="pending" else None
            item["response_code_missing"]=s!="pending" and item["response_code"] is None
        by_position.setdefault(p,[]).append(item)
    rows=[]
    for p,submitted,reason in participants:
        records=by_position.get(p,[])
        grouped=grouped_by_position.get(p,[])
        competency_results=[i for i in grouped if i["group_id"] in competency_group_ids]
        all_records=records+[i for i in grouped if i["group_id"] not in competency_group_ids]
        evaluation_complete=corrected and submitted and bool(records or grouped) and {i["question_id"] for i in records}==expected_questions and {i["group_id"] for i in grouped}==set(groups) and all(i["score"] is not None for i in records+grouped)
        # No global score for a model whose competency-only activities lack an approved aggregation policy.
        complete=evaluation_complete and bool(all_records) and not competency_group_ids
        unit_results=[]
        for u in units:
            expected_unit_questions=set(u["question_ids"])-member_ids
            expected_unit_groups={g["id"] for g in u.get("grouped_rubrics",[]) if not g.get("competency_only")}
            unit_has_competency=any(g.get("competency_only") for g in u.get("grouped_rubrics",[]))
            individual_subset=[i for i in records if i["question_id"] in expected_unit_questions]
            grouped_subset=[i for i in grouped if i["group_id"] in expected_unit_groups]
            subset=individual_subset+grouped_subset
            maximum=sum(Decimal(str(i["max_score"])) for i in subset)
            unit_complete={i["question_id"] for i in individual_subset}==expected_unit_questions and {i["group_id"] for i in grouped_subset}==expected_unit_groups
            earned=sum(Decimal(str(i["score"])) for i in subset) if subset and unit_complete and not unit_has_competency and all(i["score"] is not None for i in subset) else None
            contribution=(earned*Decimal(str(u["weight"]))/maximum) if weighted and earned is not None and maximum>0 else None
            unit_results.append({"id":u["id"],"title":u["title"],"weight":u.get("weight"),"score":float(earned) if earned is not None else None,"max_score":float(maximum) if subset else None,"weighted_points":float(contribution) if contribution is not None else None})
        weighted_score=sum(Decimal(str(u["weighted_points"])) for u in unit_results).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP) if weighted and complete and all(u["weighted_points"] is not None for u in unit_results) else None
        raw_max=sum(Decimal(str(i["max_score"])) for i in all_records)
        raw_score=sum(Decimal(str(i["score"])) for i in all_records) if complete else None
        ratio=weighted_score/Decimal(100) if weighted and weighted_score is not None else (raw_score/raw_max if not weighted and raw_score is not None and raw_max>0 else None)
        normalized=(ratio*Decimal(result_scale)).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP) if result_scale is not None and ratio is not None else None
        rows.append({"normalized_score":float(normalized) if normalized is not None else None,"unit_results":unit_results,"weighted_score":float(weighted_score) if weighted_score is not None else None,"position":p,"submitted":submitted,"finish_reason":reason,"items":records,"grouped_items":grouped,"competency_results":competency_results,"evaluation_complete":evaluation_complete,"global_score_blocked":bool(competency_group_ids),"score":float(raw_score) if complete else None,"max_score":float(raw_max) if all_records and not competency_group_ids else None})
    return {"result_scale":result_scale,"weighted":weighted,"corrected":corrected,"corrector_ids":assigned,"participants":rows}

# Institutional statistics expose aggregates only; never the individual correction rows.
analyst=require_roles("analysis","leadership")
MIN_AGGREGATE_SIZE=5

def aggregate_snapshot(snapshot):
    rows=snapshot["participants"]
    submitted=[r for r in rows if r["submitted"]]
    complete=[r for r in submitted if r["evaluation_complete"]]
    ratios=[]
    for r in complete:
        if r["global_score_blocked"]:continue
        if snapshot["weighted"]:
            if r["weighted_score"] is not None:ratios.append(Decimal(str(r["weighted_score"])))
        elif r["score"] is not None and r["max_score"] and r["max_score"]>0:
            ratios.append(Decimal(str(r["score"]))*100/Decimal(str(r["max_score"])))
    # Suppress the whole breakdown when a nonempty complementary cell is too small.
    cells=[len(rows)-len(submitted),len(submitted)-len(complete),len(complete)-len(ratios),len(ratios)]
    suppressed=len(rows)<MIN_AGGREGATE_SIZE or any(0<n<MIN_AGGREGATE_SIZE for n in cells)
    # Only release distributions whose nonempty bins meet the privacy threshold.
    # Withhold complementary statistics together when the distribution is unsafe.
    bands=[{"label":"0–<25","count":0},{"label":"25–<50","count":0},{"label":"50–<75","count":0},{"label":"75–100","count":0}]
    for ratio in ratios:
        bands[min(3,max(0,int(ratio//25)))]["count"]+=1
    distribution_suppressed=suppressed or any(0<b["count"]<MIN_AGGREGATE_SIZE for b in bands)
    # Median and dispersion are withheld for small cohorts even when the mean is available.
    detailed=not distribution_suppressed and len(ratios)>=2*MIN_AGGREGATE_SIZE
    median=dispersion=None
    if detailed:
        ordered=sorted(ratios)
        n=len(ordered)
        median=(ordered[(n-1)//2]+ordered[n//2])/2
        mean=sum(ordered)/n
        dispersion=(sum((x-mean)**2 for x in ordered)/n).sqrt()
    def rounded(value):
        return float(value.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)) if value is not None else None
    return {"distribution_suppressed":distribution_suppressed,
        "distribution":[{"label":b["label"],"count":None if distribution_suppressed else b["count"]} for b in bands],
        "median_percent":rounded(median),"population_sd_percent":rounded(dispersion),
        "participation_percent":rounded(Decimal(len(submitted))*100/len(rows)) if not suppressed and rows else None,
        "completion_percent":rounded(Decimal(len(complete))*100/len(submitted)) if not suppressed and submitted else None,
        "suppressed":suppressed,"minimum_cell_size":MIN_AGGREGATE_SIZE,
        "registered":None if suppressed else len(rows),
        "submitted":None if suppressed else len(submitted),
        "evaluation_complete":None if suppressed else len(complete),
        "global_score_eligible":None if suppressed else len(ratios),
        "mean_percent":None if suppressed or not ratios else float((sum(ratios)/len(ratios)).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)),
        "corrected":snapshot["corrected"],"weighted":snapshot["weighted"],
        "result_scale":snapshot["result_scale"],"reference_kind":"simulator"}

from typing import Literal
from pydantic import model_validator

class StatisticalReference(BaseModel):
    model_config={"extra":"forbid","str_strip_whitespace":True}
    schema_version:Literal[1]
    reference_key:str=Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    subject_id:int=Field(gt=0)
    scope:Literal["centre","zone","similar_isec","andalusia"]
    source_kind:Literal["official","institutional","synthetic"]
    title:str=Field(min_length=1,max_length=200)
    source:str=Field(min_length=1,max_length=1000)
    academic_year:str=Field(pattern=r"^20[0-9]{2}-20[0-9]{2}$")
    population:str=Field(min_length=1,max_length=500)
    methodology:str=Field(min_length=1,max_length=2000)
    isec_context:str|None=Field(default=None,min_length=1,max_length=500)
    scale_label:str=Field(min_length=1,max_length=100)
    scale_min:Decimal
    scale_max:Decimal
    mean:Decimal
    sample_size:int|None=Field(default=None,ge=5)
    @model_validator(mode="after")
    def validate_reference(self):
        if int(self.academic_year[5:])!=int(self.academic_year[:4])+1:
            raise ValueError("Curso académico no consecutivo")
        if not all(x.is_finite() and abs(x)<=1000000 for x in (self.scale_min,self.scale_max,self.mean)) or not self.scale_min<self.scale_max or not self.scale_min<=self.mean<=self.scale_max:
            raise ValueError("Escala o media no válida")
        if self.scope=="similar_isec" and not self.isec_context:
            raise ValueError("Documente el contexto ISEC de referencia")
        return self

class ReferenceRevision(BaseModel):
    model_config={"extra":"forbid"}
    expected_revision:int=Field(ge=0)
    reference:StatisticalReference

@router.get("/analysis/references/subjects")
def reference_subjects(response:Response,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"subjects":conn.execute("SELECT id,name,code FROM subjects WHERE active ORDER BY name").fetchall()}

@router.get("/analysis/references/{reference_key}/history")
def reference_history(reference_key:str,response:Response,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT id,reference_key,revision,subject_id,content,created_at
            FROM analysis_references WHERE reference_key=%s ORDER BY revision DESC LIMIT 200""",(reference_key,)).fetchall()
        if not rows:raise HTTPException(404,"Referente no disponible")
        return {"references":rows,"limit":200}

@router.get("/analysis/references")
def list_statistical_references(response:Response,subject_id:int|None=None,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT DISTINCT ON (reference_key) id,reference_key,revision,subject_id,content,created_at
            FROM analysis_references WHERE (%s::integer IS NULL OR subject_id=%s)
            ORDER BY reference_key,revision DESC LIMIT 200""",(subject_id,subject_id)).fetchall()
    return {"references":rows,"limit":200,"comparison_enabled":False}

@router.post("/analysis/references",status_code=201)
def create_statistical_reference(body:ReferenceRevision,user=Depends(require_roles("leadership"))):
    ref=body.reference
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",("analysis_reference:"+ref.reference_key,))
        if not conn.execute("SELECT 1 FROM subjects WHERE id=%s AND active",(ref.subject_id,)).fetchone():
            raise HTTPException(422,"Materia no disponible")
        previous=conn.execute("SELECT revision,subject_id FROM analysis_references WHERE reference_key=%s ORDER BY revision DESC LIMIT 1",(ref.reference_key,)).fetchone()
        current=previous[0] if previous else 0
        if current!=body.expected_revision:raise HTTPException(409,"Revisión de referencia desactualizada")
        if previous and previous[1]!=ref.subject_id:raise HTTPException(422,"La materia del referente no puede cambiar")
        content=ref.model_dump(mode="json")
        content["verification"]="declared_unverified"
        rid=conn.execute("""INSERT INTO analysis_references(reference_key,revision,subject_id,created_by,content)
            VALUES (%s,%s,%s,%s,%s) RETURNING id""",(ref.reference_key,current+1,ref.subject_id,user["id"],Jsonb(content))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"analysis_reference_created:{rid}:teacher:{user['id']}",))
    return {"id":rid,"revision":current+1,"verification":"declared_unverified","comparison_enabled":False}

@router.get("/analysis/convocations")
def analysis_catalog(response:Response,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        rows=conn.execute("""SELECT c.id,c.exam_version_id,c.scheduled_at,s.id AS subject_id,s.name AS subject_name,g.id AS group_id,g.name AS group_name,g.grade_code,y.start_year AS academic_start_year, EXISTS(SELECT 1 FROM correction_validation v WHERE v.convocation_id=c.id) AS validated
            FROM convocations c JOIN subjects s ON s.id=c.subject_id
            JOIN training_groups g ON g.id=c.group_id JOIN academic_years y ON y.id=g.year_id
            WHERE c.status='closed' AND c.exam_version_id IS NOT NULL
            ORDER BY c.scheduled_at DESC,c.id DESC LIMIT 200""").fetchall()
    return {"convocations":rows,"limit":200,"reference_kind":"simulator"}

@router.get("/analysis/comparison")
def analysis_comparison(response:Response,exam_version_id:int, academic_start_year:int|None=None, grade_code:str|None=None, subject_id:int|None=None, validated_only:bool=False, user=Depends(analyst)):
    """Compare only fixed exam versions; do not pool repeated attempts or incompatible scales."""
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            candidates=conn.execute("""SELECT c.id,c.status,c.exam_version_id,c.scheduled_at,g.name,s.name,g.id,y.start_year,g.grade_code,s.id
                FROM convocations c JOIN training_groups g ON g.id=c.group_id
                JOIN subjects s ON s.id=c.subject_id JOIN academic_years y ON y.id=g.year_id
                WHERE c.status='closed' AND c.exam_version_id=%s
                AND (%s::integer IS NULL OR y.start_year=%s)
                AND (%s::text IS NULL OR (%s='unclassified' AND g.grade_code IS NULL) OR g.grade_code=%s)
                AND (%s::integer IS NULL OR s.id=%s)
                AND (NOT %s OR EXISTS(SELECT 1 FROM correction_validation v WHERE v.convocation_id=c.id))
                ORDER BY c.scheduled_at DESC,c.id DESC LIMIT 51""",(exam_version_id,academic_start_year,academic_start_year,grade_code,grade_code,grade_code,subject_id,subject_id,validated_only)).fetchall()
            if not candidates:raise HTTPException(404,"Versión sin convocatorias cerradas")
            entries=[]
            for row in candidates[:50]:
                stats=aggregate_snapshot(correction_snapshot(conn,row[0],row[:3]))
                stats["validated"]=validation_state(conn,row[0])["validated"]
                entries.append({"convocation_id":row[0],"scheduled_at":row[3],"group_name":row[4],"subject_name":row[5],"group_id":row[6],"academic_start_year":row[7],"grade_code":row[8],"subject_id":row[9],"statistics":stats})
    return {"exam_version_id":exam_version_id,"convocations":entries,"truncated":len(candidates)>50,
        "reference_kind":"simulator","aggregation":"separate_convocations","pooled_result":None}

def competency_snapshot(snapshot,model):
    """Descriptive item indicators, not a calibrated competency scale."""
    dimensions=("specific_competencies","assessment_criteria","basic_knowledge","cognitive_processes","skill")
    grouped_members={qid for u in model.get("units",[]) for g in u.get("grouped_rubrics",[]) for qid in g["question_ids"]}
    mappings={}
    for q in model.get("questions",[]):
        if q["id"] in grouped_members:continue
        curriculum=q.get("curriculum") or {}
        basis=curriculum.get("mapping_basis")
        if basis not in ("teacher_estimate","documented"):continue
        for dimension in dimensions:
            values=curriculum.get(dimension) or []
            if isinstance(values,str):values=[values]
            for label in set(values):
                if label.strip():
                    key=(dimension,curriculum.get("profile") or "",basis,label)
                    mappings.setdefault(key,set()).add(q["id"])
    rows=snapshot["participants"]
    output=[]
    def indicator(dimension,profile,basis,label,ids,grouped=False):
        ratios=[]
        for participant in rows:
            if not participant["submitted"]:continue
            records=participant["competency_results"] if grouped else participant["items"]
            key="group_id" if grouped else "question_id"
            selected=[i for i in records if i[key] in ids]
            if {i[key] for i in selected}!=ids or any(i["score"] is None for i in selected):continue
            maximum=sum(Decimal(str(i["max_score"])) for i in selected)
            if maximum>0:
                ratios.append(100*sum(Decimal(str(i["score"])) for i in selected)/maximum)
        n=len(ratios)
        suppressed=len(rows)<MIN_AGGREGATE_SIZE or any(0<x<MIN_AGGREGATE_SIZE for x in (n,len(rows)-n))
        output.append({"dimension":dimension,"profile":profile,"mapping_basis":basis,"label":label,
            "item_count":len(ids),"eligible":None if suppressed else n,"suppressed":suppressed,
            "mean_percent":None if suppressed or not n else float((sum(ratios)/n).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP))})
    for (dimension,profile,basis,label),ids in sorted(mappings.items()):
        indicator(dimension,profile,basis,label,ids)
    for u in model.get("units",[]):
        for g in u.get("grouped_rubrics",[]):
            if g.get("competency_only") and g.get("rubric",{}).get("competency"):
                indicator("independent_rubric","","rubric",g["rubric"]["competency"],{g["id"]},True)
    # A withheld denominator must not be reconstructed from related indicators.
    if aggregate_snapshot(snapshot)["suppressed"] or any(i["suppressed"] for i in output):
        for i in output:i.update(suppressed=True,eligible=None,mean_percent=None)
    return {"indicators":output,"minimum_cell_size":MIN_AGGREGATE_SIZE,"reference_kind":"simulator",
        "method":"descriptive_item_percentages","grouped_items_excluded_from_curriculum":len(grouped_members)}

def item_analysis_snapshot(snapshot,model):
    """Descriptive item and unit statistics; never return participant records."""
    rows=snapshot["participants"]
    submitted=[p for p in rows if p["submitted"]]
    minimum=MIN_AGGREGATE_SIZE
    def summarise(identifier,title,records,with_status=True):
        eligible=[r for r in records if r["score"] is not None and r["max_score"] and r["max_score"]>0]
        counts={status:sum(r.get("status")==status for r in eligible) for status in ("correct","partial","incorrect","omitted")} if with_status else {}
        n=len(eligible)
        cells=[n,len(rows)-n]+list(counts.values())
        suppressed=aggregate_snapshot(snapshot)["suppressed"] or any(0<x<minimum for x in cells)
        ratios=[Decimal(str(r["score"]))*100/Decimal(str(r["max_score"])) for r in eligible]
        return {"id":identifier,"title":title,"eligible":None if suppressed else n,
            "mean_percent":None if suppressed or not ratios else float((sum(ratios)/n).quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)),
            "counts":{k:None if suppressed else v for k,v in counts.items()},"suppressed":suppressed}
    units=model.get("units",[])
    grouped_members={qid for u in units for g in u.get("grouped_rubrics",[]) for qid in g["question_ids"]}
    items=[]
    for q in model.get("questions",[]):
        if q["id"] in grouped_members:continue
        items.append({**summarise(q["id"],q["prompt"],[i for p in submitted for i in p["items"] if i["question_id"]==q["id"]]),"kind":"question","unit_id":q.get("unit_id")})
    for u in units:
        for g in u.get("grouped_rubrics",[]):
            items.append({**summarise(g["id"],g["title"],[i for p in submitted for i in p["grouped_items"] if i["group_id"]==g["id"]]),"kind":"competency" if g.get("competency_only") else "grouped","unit_id":u["id"]})
    unit_rows=[summarise(u["id"],u["title"],[i for p in submitted for i in p["unit_results"] if i["id"]==u["id"]],False) for u in units]
    # Conservative complementary suppression across all related item/unit outputs.
    if any(i["suppressed"] for i in items+unit_rows):
        for i in items+unit_rows:
            i.update(suppressed=True,eligible=None,mean_percent=None,counts={k:None for k in i["counts"]})
    return {"items":items,"units":unit_rows,"minimum_cell_size":minimum,"reference_kind":"simulator"}

@router.get("/analysis/convocations/{cid}/items")
def analysis_items(cid:int,response:Response,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row=conn.execute("SELECT id,status,exam_version_id FROM convocations WHERE id=%s AND status='closed' AND exam_version_id IS NOT NULL",(cid,)).fetchone()
            if not row:raise HTTPException(404,"Convocatoria cerrada no disponible")
            model=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]
            result=item_analysis_snapshot(correction_snapshot(conn,cid,row),model)
            result["validated"]=validation_state(conn,cid)["validated"]
            return result

@router.get("/analysis/convocations/{cid}/competencies")
def analysis_competencies(cid:int,response:Response,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row=conn.execute("SELECT id,status,exam_version_id FROM convocations WHERE id=%s AND status='closed' AND exam_version_id IS NOT NULL",(cid,)).fetchone()
            if not row:raise HTTPException(404,"Convocatoria cerrada no disponible")
            model=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]
            result=competency_snapshot(correction_snapshot(conn,cid,row),model)
            result["validated"]=validation_state(conn,cid)["validated"]
            return result

report_reader=require_roles("results","leadership")

def executive_summary(stats,competencies,sections):
    """Reuse released aggregates only; never derive from suppressed records."""
    summary={"statistics":{},"strengths":[],"priorities":[],"thresholds":{"priority_below":50,"strength_from":75,"minimum_items":2}}
    if sections.get("statistics") and not stats["suppressed"]:
        summary["statistics"]={k:stats.get(k) for k in ("registered","submitted","evaluation_complete","global_score_eligible","mean_percent","participation_percent","completion_percent")}
    if sections.get("competencies") and not stats["suppressed"]:
        eligible=[i for i in competencies["indicators"] if not i["suppressed"] and i["mean_percent"] is not None and i["eligible"] and i["item_count"]>=2]
        def public(i):
            return {k:i[k] for k in ("dimension","label","profile","mapping_basis","mean_percent","eligible","item_count")}
        summary["priorities"]=[public(i) for i in sorted(eligible,key=lambda i:i["mean_percent"]) if i["mean_percent"]<50][:5]
        summary["strengths"]=[public(i) for i in sorted(eligible,key=lambda i:-i["mean_percent"]) if i["mean_percent"]>=75][:5]
    return summary

def report_comparison_snapshot(conn,version,year,grade,subject_id,group_id):
    """Same transaction and academic scope as the report; validated applications only."""
    candidates=conn.execute("""SELECT c.id,c.status,c.exam_version_id,c.scheduled_at,g.name,g.id
        FROM convocations c JOIN training_groups g ON g.id=c.group_id
        JOIN academic_years y ON y.id=g.year_id
        WHERE c.status='closed' AND c.exam_version_id=%s AND y.start_year=%s
        AND g.grade_code=%s AND c.subject_id=%s
        AND EXISTS(SELECT 1 FROM correction_validation v WHERE v.convocation_id=c.id)
        ORDER BY c.scheduled_at DESC,c.id DESC LIMIT 51""",(version,year,grade,subject_id)).fetchall() if grade else []
    entries=[]
    for row in candidates[:50]:
        stats=aggregate_snapshot(correction_snapshot(conn,row[0],row[:3]))
        entries.append({"convocation_id":row[0],"scheduled_at":row[3],"group_name":row[4],"group_id":row[5],
            "suppressed":stats["suppressed"],"eligible":stats["global_score_eligible"],"mean_percent":stats["mean_percent"],
            "participation_percent":stats["participation_percent"],"weighted":stats["weighted"],"result_scale":stats["result_scale"]})
    history=sorted((e for e in entries if e["group_id"]==group_id),key=lambda e:(e["scheduled_at"],e["convocation_id"]))
    delta=None
    if len(history)>1 and all(not e["suppressed"] and e["mean_percent"] is not None and e["eligible"]==history[0]["eligible"] and e["weighted"]==history[0]["weighted"] and e["result_scale"]==history[0]["result_scale"] for e in history):
        delta=round(history[-1]["mean_percent"]-history[0]["mean_percent"],2)
    return {"entries":entries,"history":history,"delta_percent_points":delta,"truncated":len(candidates)>50,"classified":bool(grade)}

class ReportSections(BaseModel):
    model_config={"extra":"forbid"}
    executive_summary:bool=False
    item_analysis:bool=False
    charts:bool=False
    comparison:bool=False
    statistics:bool=True
    competencies:bool=True
    improvement_plan:bool=True

class ReportRequest(BaseModel):
    model_config={"extra":"forbid","str_strip_whitespace":True}
    convocation_id:int=Field(gt=0)
    recipient:Literal["direction","etcp","faculty","department","other"]
    recipient_detail:str|None=Field(default=None,min_length=1,max_length=150)
    purpose:str=Field(min_length=1,max_length=500)
    sections:ReportSections=Field(default_factory=ReportSections)
    @model_validator(mode="after")
    def check_recipient(self):
        if self.recipient in ("department","other") and not self.recipient_detail:
            raise ValueError("Identifique el destinatario")
        if not any(v for k,v in self.sections.model_dump().items() if k!="charts"):raise ValueError("Seleccione al menos una sección de contenido")
        return self

@router.get("/reports/convocations")
def report_catalog(response:Response,user=Depends(report_reader)):
    return analysis_catalog(response,user)

@router.post("/reports/preview")
def report_preview(body:ReportRequest,response:Response,user=Depends(report_reader)):
    from datetime import datetime,timezone
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row=conn.execute("""SELECT c.id,c.status,c.exam_version_id,c.scheduled_at,s.name,g.name,y.start_year,g.grade_code,(SELECT name FROM institution WHERE id=1),c.subject_id,c.group_id
                FROM convocations c JOIN subjects s ON s.id=c.subject_id
                JOIN training_groups g ON g.id=c.group_id JOIN academic_years y ON y.id=g.year_id
                WHERE c.id=%s AND c.status='closed' AND c.exam_version_id IS NOT NULL""",(body.convocation_id,)).fetchone()
            if not row:raise HTTPException(404,"Convocatoria cerrada no disponible")
            snapshot=correction_snapshot(conn,row[0],row[:3])
            stats=aggregate_snapshot(snapshot)
            stats["validated"]=validation_state(conn,row[0])["validated"]
            model=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]
            competencies=competency_snapshot(snapshot,model)
            item_analysis=item_analysis_snapshot(snapshot,model) if body.sections.item_analysis else None
            comparison=report_comparison_snapshot(conn,row[2],row[6],row[7],row[9],row[10]) if body.sections.comparison else None
            for indicator in competencies["indicators"]:
                if not indicator["suppressed"] and indicator["mean_percent"] is not None and indicator["eligible"] is not None:
                    indicator["evidence_token"]=evidence_token(indicator)
    return {"schema_version":1,"status":"draft","reference_kind":"simulator",
        "generated_at":datetime.now(timezone.utc).isoformat(),
        "recipient":body.recipient,"recipient_detail":body.recipient_detail,"purpose":body.purpose,
        "scope":{"convocation_id":row[0],"exam_version_id":row[2],"scheduled_at":row[3],"subject":row[4],"group":row[5],"academic_start_year":row[6],"grade_code":row[7],"center_name":row[8]},
        "statistics":stats,"competencies":competencies,"sections":body.sections.model_dump(),
        "item_analysis":item_analysis,"comparison":comparison,
        "executive_summary":executive_summary(stats,competencies,body.sections.model_dump()) if body.sections.executive_summary else None,
        "methodology":"Media de porcentajes individuales válidos, con ponderación por unidad cuando procede. Indicadores curriculares descriptivos, no escalas calibradas.",
        "limitations":["Resultados de simulación, no oficiales.","Supresión de celdas pequeñas y complementarias.","No se acredita comparabilidad externa ni causalidad.","Borrador sujeto a revisión humana; no implica envío ni concede acceso al destinatario."],
        "external_comparison_enabled":False}

class ImprovementActionInput(BaseModel):
    model_config={"extra":"forbid","str_strip_whitespace":True}
    evidence_index:int|None=Field(default=None,ge=0)
    evidence_token:str|None=Field(default=None,pattern=r"^[a-f0-9]{64}$")
    need:str=Field(default="",max_length=500)
    action:str=Field(default="",max_length=500)
    responsible:str=Field(default="",max_length=500)
    deadline:str=Field(default="",pattern=r"^(?:[0-9]{4}-[0-9]{2}-[0-9]{2})?$")
    indicator:str=Field(default="",max_length=500)
    target:str=Field(default="",max_length=500)
    review:str=Field(default="",max_length=500)
    start_date:str=Field(default="",pattern=r"^(?:[0-9]{4}-[0-9]{2}-[0-9]{2})?$")
    review_date:str=Field(default="",pattern=r"^(?:[0-9]{4}-[0-9]{2}-[0-9]{2})?$")
    baseline:str=Field(default="",max_length=500)
    followup_status:Literal["not_started","in_progress","completed","deferred"]="not_started"
    followup_notes:str=Field(default="",max_length=500)
    @model_validator(mode="after")
    def check_schedule(self):
        from datetime import date
        try:
            start,end,review=(date.fromisoformat(v) if v else None for v in (self.start_date,self.deadline,self.review_date))
        except ValueError:
            raise ValueError("Fecha de actuación no válida")
        if start and end and start>end:raise ValueError("El inicio debe ser anterior o igual al plazo previsto")
        if start and review and start>review:raise ValueError("La revisión no puede ser anterior al inicio")
        return self

class ReportDraftInput(BaseModel):
    model_config={"extra":"forbid"}
    request:ReportRequest
    actions:list[ImprovementActionInput]=Field(default_factory=list,max_length=20)

class ReportDraftRevision(ReportDraftInput):
    expected_revision:int=Field(gt=0)

def evidence_token(indicator):
    import hashlib
    return hashlib.sha256(json.dumps(indicator,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf-8")).hexdigest()

def report_draft_content(body,response,user):
    from fastapi.encoders import jsonable_encoder
    report=report_preview(body.request,response,user)
    available=[i for i in report["competencies"]["indicators"] if not i["suppressed"] and i["mean_percent"] is not None and i["eligible"] is not None]
    actions=[]
    for action in body.actions:
        item=action.model_dump(mode="json")
        if action.evidence_index is not None:
            if action.evidence_index>=len(available):raise HTTPException(422,"Evidencia no disponible")
            selected=available[action.evidence_index]
            if action.evidence_token!=selected.get("evidence_token"):
                raise HTTPException(409,"La evidencia ha cambiado. Genere y revise un nuevo borrador antes de guardar.")
            item["evidence"]=selected
        else:
            if action.evidence_token is not None:raise HTTPException(422,"Evidencia sin referencia")
            item["evidence"]=None
        actions.append(item)
    return jsonable_encoder({"request":body.request,"report":report,"actions":actions})

@router.get("/reports/drafts")
def report_drafts(response:Response,user=Depends(report_reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"drafts":conn.execute("""SELECT id,revision,updated_at,content->'report'->'scope' AS scope,
            content->'report'->>'recipient' AS recipient FROM report_drafts WHERE owner_id=%s ORDER BY updated_at DESC,id DESC LIMIT 100""",(user["id"],)).fetchall(),"limit":100}

@router.get("/reports/drafts/{did}")
def report_draft_detail(did:int,response:Response,user=Depends(report_reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT id,revision,content,updated_at FROM report_drafts WHERE id=%s AND owner_id=%s",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
    return row

@router.post("/reports/drafts",status_code=201)
def create_report_draft(body:ReportDraftInput,response:Response,user=Depends(report_reader)):
    content=report_draft_content(body,response,user)
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        rid=conn.execute("INSERT INTO report_drafts(owner_id,content) VALUES (%s,%s) RETURNING id",(user["id"],Jsonb(content))).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"report_draft_created:{rid}:teacher:{user['id']}",))
    return {"id":rid,"revision":1,"content":content}

@router.put("/reports/drafts/{did}")
def revise_report_draft(did:int,body:ReportDraftRevision,response:Response,user=Depends(report_reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("SELECT revision FROM report_drafts WHERE id=%s AND owner_id=%s FOR UPDATE",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        if row[0]!=body.expected_revision:raise HTTPException(409,"Revisión desactualizada")
        content=report_draft_content(body,response,user)
        conn.execute("UPDATE report_drafts SET revision=revision+1,content=%s,updated_at=now() WHERE id=%s",(Jsonb(content),did))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"report_draft_revised:{did}:teacher:{user['id']}",))
    return {"id":did,"revision":body.expected_revision+1,"content":content}

def report_chart_series(report):
    """Only chart released values in selected sections, from the saved revision."""
    sections=report.get("sections") or {}
    if not sections.get("charts",False):return []
    stats=report["statistics"]
    if stats["suppressed"]:return []
    series=[]
    if sections.get("statistics",True) and stats.get("distribution_suppressed") is False:
        bands=stats.get("distribution") or []
        if bands and all(b["count"] is not None for b in bands):
            series.append(("Distribución de puntuaciones",[(b["label"]+" %",b["count"]) for b in bands],max(1,max(b["count"] for b in bands))," participantes"))
    if sections.get("competencies",True):
        rows=[(i["label"],i["mean_percent"]) for i in report["competencies"]["indicators"] if not i["suppressed"] and i["mean_percent"] is not None]
        if rows:series.append(("Rendimiento curricular (primeras 20 referencias)",rows[:20],100," %"))
    if sections.get("item_analysis",False):
        rows=[(i["title"],i["mean_percent"]) for i in (report.get("item_analysis") or {}).get("units",[]) if not i["suppressed"] and i["mean_percent"] is not None]
        if rows:series.append(("Rendimiento por unidades (primeras 20)",rows[:20],100," %"))
    return series

def report_timestamp(value):
    """Render saved instants without guessing the time zone of older snapshots."""
    from datetime import datetime
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    if not value:
        return "No consta"
    try:
        stamp=datetime.fromisoformat(str(value))
    except ValueError:
        return str(value)
    if len(str(value))==10:
        return stamp.strftime("%d/%m/%Y")
    if stamp.tzinfo is None:
        return stamp.strftime("%d/%m/%Y · %H:%M (sin zona horaria)")
    try:
        return stamp.astimezone(ZoneInfo("Europe/Madrid")).strftime("%d/%m/%Y · %H:%M (Madrid)")
    except ZoneInfoNotFoundError:
        return stamp.strftime("%d/%m/%Y · %H:%M %z")

def report_basis(value):
    return {"teacher_estimate":"Estimación docente","documented":"Documentada","rubric":"Rúbrica independiente"}.get(value,"Sin clasificar")

def report_number(value):
    if isinstance(value,float):
        return str(value).removesuffix(".0").replace(".",",")
    return value

def render_report_content(draft,line,heading,output_field,chart=None):
    """Single content source for PDF and editable Word exports."""
    def field(label,value):
        output_field(label,report_number(value))
    content=draft["content"]
    report=content["report"]
    scope=report["scope"]
    stats=report["statistics"]
    recipients={"direction":"Equipo directivo","etcp":"ETCP","faculty":"Claustro","department":"Departamento didáctico","other":"Otro destinatario autorizado"}
    dimensions={"specific_competencies":"Competencias específicas","assessment_criteria":"Criterios de evaluación","basic_knowledge":"Saberes básicos","cognitive_processes":"Procesos cognitivos","skill":"Destrezas","independent_rubric":"Rúbrica independiente"}
    line("Informe de resultados del simulador","Title")
    line("BORRADOR — REVISIÓN HUMANA PENDIENTE","Heading2")
    field("Documento",f'{draft["id"]} / revisión {draft["revision"]}')
    field("Destinatario",recipients.get(report["recipient"],report["recipient"])+(" — "+report["recipient_detail"] if report["recipient_detail"] else ""))
    field("Finalidad",report["purpose"])
    field("Centro educativo",scope.get("center_name") or "No consta en la revisión guardada")
    year=scope.get("academic_start_year")
    field("Curso académico",f"{year}-{year+1}" if isinstance(year,int) else "No consta")
    grades={**{f"primary_{i}":f"{i}.º Primaria" for i in range(1,7)},**{f"eso_{i}":f"{i}.º ESO" for i in range(1,5)},**{f"bach_{i}":f"{i}.º Bachillerato" for i in range(1,3)},"other":"Otros"}
    field("Nivel educativo",grades.get(scope.get("grade_code"),"Sin clasificar"))
    field("Ámbito",f'{scope["subject"]} · {scope["group"]}')
    field("Fecha de convocatoria",report_timestamp(scope["scheduled_at"]))
    field("Convocatoria y versión",f'{scope["convocation_id"]} / {scope["exam_version_id"]}')
    field("Generado",report_timestamp(report["generated_at"]))
    field("Estado de la evaluación al generar el informe","Validada" if stats.get("validated") is True else "Provisional / no consta validación")
    sections=report.get("sections") or {}
    number=0
    if sections.get("executive_summary",False) and report.get("executive_summary") is not None:
        number+=1
        heading(f"{number}. Resumen ejecutivo")
        summary=report["executive_summary"]
        line("Síntesis descriptiva de las secciones seleccionadas. No constituye un diagnóstico individual ni una escala oficial.")
        if stats["suppressed"]:line("Datos suprimidos por privacidad.")
        else:
            for key,label in (("registered","Inscritos"),("submitted","Entregadas"),("evaluation_complete","Evaluaciones completas"),("global_score_eligible","Resultados válidos"),("mean_percent","Rendimiento medio (%)"),("participation_percent","Participación (%)"),("completion_percent","Corrección completada (%)")):
                if key in summary["statistics"]:field(label,summary["statistics"][key])
            if sections.get("competencies",True):
                line("Criterios orientativos: prioridad inferior al 50 %, fortaleza desde el 75 %, al menos dos elementos asociados. Hasta cinco referencias por categoría.")
                for key,label in (("strengths","Fortalezas observadas"),("priorities","Prioridades de mejora")):
                    line(label,"Heading3")
                    if not summary[key]:line("No hay indicadores elegibles para esta categoría.")
                    for i in summary[key]:
                        field(f'{dimensions.get(i["dimension"],i["dimension"])}: {i["label"]}',f'{report_number(i["mean_percent"])} % · n={i["eligible"]} · {report_basis(i["mapping_basis"])}')
    if sections.get("statistics",True):
        number+=1
        heading(f"{number}. Resultados agregados")
        if stats["suppressed"]:line("Datos suprimidos por privacidad.")
        else:
            for key,label in (("registered","Inscritos"),("submitted","Entregadas"),("evaluation_complete","Evaluaciones completas"),("global_score_eligible","Resultados válidos"),("mean_percent","Rendimiento medio (%)")):
                field(label,stats[key])
            line("Participación: entregadas / inscritos. Finalización: evaluaciones completas / entregadas. Media, mediana y dispersión: resultados globales elegibles.")
            for key,label in (("participation_percent","Participación (%)"),("completion_percent","Corrección completada (%)"),("median_percent","Mediana (%)"),("population_sd_percent","Desviación típica poblacional (puntos porcentuales)")):
                if key not in stats:field(label,"No consta en la revisión guardada")
                elif stats[key] is None:field(label,"No disponible (privacidad o resultados insuficientes)")
                else:field(label,stats[key])
            line("Distribución de puntuaciones","Heading3")
            if stats.get("distribution_suppressed") is True:line("Distribución suprimida por privacidad.")
            elif stats.get("distribution_suppressed") is False and stats.get("distribution") is not None:
                for band in stats["distribution"]:
                    field(band["label"]+" %",band["count"])
            else:line("Distribución no disponible en la revisión guardada.")
    if sections.get("competencies",True):
        number+=1
        heading(f"{number}. Indicadores curriculares y competenciales")
        if not report["competencies"]["indicators"]:line("No hay indicadores curriculares disponibles.")
        for i in report["competencies"]["indicators"]:
            line(f'{dimensions.get(i["dimension"],i["dimension"])}: {i["label"]}',"Heading3")
            field("Perfil y base",f'{i["profile"] or "Sin perfil"} / {report_basis(i["mapping_basis"])}')
            field("Ítems o rúbricas",i["item_count"])
            if i["suppressed"]:line("Datos suprimidos por privacidad.")
            else:
                field("Resultados válidos",i["eligible"])
                field("Media (%)",i["mean_percent"])
    if sections.get("item_analysis",False):
        number+=1
        heading(f"{number}. Resultados por preguntas y unidades")
        analysis=report.get("item_analysis")
        line("Resultados de pruebas entregadas y elementos evaluados. Las preguntas agrupadas se contabilizan una sola vez; los bloques competenciales independientes no generan una puntuación global.")
        if analysis is None:line("Análisis no disponible en la revisión guardada.")
        else:
            for key,label in (("items","Preguntas y rúbricas"),("units","Unidades de evaluación")):
                line(label,"Heading3")
                if not analysis[key]:line("No hay elementos disponibles.")
                for item in analysis[key]:
                    kind={"question":"Pregunta individual","grouped":"Rúbrica conjunta","competency":"Competencia independiente"}.get(item.get("kind"),"Unidad")
                    line(f'{kind}: {item["title"]}',"Heading3")
                    if item["suppressed"]:line("Datos suprimidos por privacidad.")
                    else:
                        field("Resultados válidos",item["eligible"])
                        field("Rendimiento medio (%)",item["mean_percent"])
                        if key=="items":
                            for status,caption in (("correct","Aciertos"),("partial","Parciales"),("incorrect","Errores"),("omitted","Omisiones")):
                                field(caption,item["counts"].get(status))
    if sections.get("improvement_plan",True):
        number+=1
        heading(f"{number}. Propuestas y plan de mejora")
        if not content["actions"]:line("No se han incorporado actuaciones.")
        for n,a in enumerate(content["actions"],1):
            line(f"Actuación {n} — pendiente de aprobación","Heading3")
            e=a.get("evidence")
            if e and not e["suppressed"]:field("Evidencia",f'{e["label"]} · {report_number(e["mean_percent"])} % (n={e["eligible"]})')
            else:line("Observación docente sin indicador asociado.")
            for key,label in (("need","Necesidad"),("action","Actuación"),("responsible","Responsable"),("start_date","Inicio previsto"),("deadline","Fecha prevista"),("baseline","Situación de partida"),("indicator","Indicador"),("target","Meta"),("review_date","Fecha de revisión"),("review","Revisión"),("followup_notes","Observaciones de seguimiento")):
                field(label,a.get(key) or "Pendiente")
            field("Estado de seguimiento declarado",{"not_started":"Sin iniciar","in_progress":"En curso","completed":"Realizada","deferred":"Aplazada"}.get(a.get("followup_status"),"No consta"))
            line("El estado declarado no acredita aprobación ni ejecución verificada.")
    if sections.get("comparison",False):
        number+=1
        heading(f"{number}. Comparación y evolución")
        line("Solo convocatorias validadas de la misma versión, curso académico, nivel y materia. Cada aplicación permanece separada. No acredita progreso individual ni causalidad.")
        comparison=report.get("comparison")
        if not comparison or not comparison["classified"]:line("Comparación no disponible: contexto académico sin clasificar o revisión histórica.")
        else:
            if comparison["truncated"]:line("Limitado a las 50 convocatorias validadas más recientes.")
            for key,title in (("entries","Comparación de convocatorias"),("history","Evolución del grupo seleccionado")):
                line(title,"Heading3")
                if not comparison[key]:line("No hay convocatorias compatibles.")
                for e in comparison[key]:
                    line(f'{e["group_name"]} · {report_timestamp(e["scheduled_at"])} · convocatoria {e["convocation_id"]}')
                    if e["suppressed"]:line("Datos suprimidos por privacidad.")
                    else:
                        field("Resultados válidos",e["eligible"])
                        field("Participación (%)",e["participation_percent"])
                        field("Rendimiento medio (%)",e["mean_percent"])
            field("Variación entre extremos visibles (puntos porcentuales)",comparison["delta_percent_points"])
            line("La variación exige resultados publicables y denominadores, escalas y ponderaciones iguales en todas las aplicaciones visibles; no acredita identidad del alumnado.")
    if sections.get("charts",False):
        number+=1
        heading(f"{number}. Representación gráfica")
        series=report_chart_series(report)
        if not series:line("No hay datos gráficos disponibles para las secciones seleccionadas.")
        for title,points,maximum,unit in series:
            line(title,"Heading3")
            field("Escala",f"0–{maximum}{unit}")
            if chart:chart(points,maximum,unit)
            else:
                for label,value in points:field(label,f"{report_number(value)}{unit}")
    heading(f"{number+1}. Metodología")
    line(report["methodology"])
    heading(f"{number+2}. Limitaciones")
    for item in report["limitations"]:line(item)


def report_pdf(draft):
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,KeepTogether
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.graphics.shapes import Drawing,Rect
    buffer=BytesIO()
    ink=colors.HexColor("#243B53")
    muted=colors.HexColor("#475569")
    pale=colors.HexColor("#F1F5F9")
    rule=colors.HexColor("#CBD5E1")
    styles=getSampleStyleSheet()
    styles["Title"].fontName="Helvetica-Bold"
    styles["Title"].fontSize=22
    styles["Title"].leading=27
    styles["Title"].textColor=ink
    styles["Title"].alignment=0
    styles["Title"].spaceAfter=12
    for name,size,leading,before,after in (("Heading2",14,18,14,7),("Heading3",11,15,9,4)):
        st=styles[name]
        st.fontName="Helvetica-Bold"
        st.fontSize=size
        st.leading=leading
        st.textColor=ink
        st.spaceBefore=before
        st.spaceAfter=after
        st.keepWithNext=1
    body=styles["BodyText"]
    body.fontName="Helvetica"
    body.fontSize=10
    body.leading=14
    body.textColor=ink
    body.spaceAfter=6
    body.splitLongWords=1
    styles.add(ParagraphStyle("FieldLabel",parent=body,fontName="Helvetica-Bold",fontSize=9,leading=12,spaceAfter=0))
    styles.add(ParagraphStyle("FieldValue",parent=body,fontSize=10,leading=14,spaceAfter=0))
    width=A4[0]-36*mm-12
    story=[]
    pending=[]
    def paragraph(value,style="BodyText"):
        return Paragraph(escape(str(value)).replace("\n","<br/>"),styles[style])
    def flush():
        if not pending:return
        # Each field is a separate table so long reports can paginate between rows.
        for label,value in pending:
            table=Table([[paragraph(label,"FieldLabel"),paragraph(value,"FieldValue")]],
                        colWidths=[width*.32,width*.68],hAlign="LEFT",splitByRow=1,splitInRow=1)
            table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,0),pale),("VALIGN",(0,0),(-1,-1),"TOP"),
                ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
                ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
                ("LINEBELOW",(0,0),(-1,-1),.35,rule)]))
            story.append(table)
        story.append(Spacer(1,5))
        pending.clear()
    def line(value,style="BodyText"):
        flush()
        story.append(paragraph(value,style))
    def heading(value):line(value,"Heading2")
    def field(label,value):pending.append((label,value if value is not None else "No calculable"))
    def chart(points,maximum,unit):
        flush()
        for label,value in points:
            bar=Drawing(width,14)
            bar.add(Rect(0,2,width,9,fillColor=rule,strokeColor=None))
            if value>0:bar.add(Rect(0,2,width*min(1,max(0,value/maximum)),9,fillColor=colors.HexColor("#426B85"),strokeColor=None))
            story.append(KeepTogether([paragraph(f"{label}: {report_number(value)}{unit}"),bar,Spacer(1,5)]))
    render_report_content(draft,line,heading,field,chart)
    flush()
    scope=draft["content"]["report"]["scope"]
    centre=scope.get("center_name") or "Centro educativo"
    year=scope.get("academic_start_year")
    context=f"Curso {year}-{year+1}" if isinstance(year,int) else "Simulador de pruebas de diagnóstico"
    def page(canvas,doc):
        canvas.saveState()
        canvas.setFillColor(ink)
        canvas.rect(18*mm,A4[1]-13*mm,3*mm,6*mm,fill=1,stroke=0)
        canvas.setFont("Helvetica-Bold",9)
        # Bound the header to the available space even for a long centre name.
        label=str(centre).replace("\n"," ").replace("\r"," ")
        while label and canvas.stringWidth(label,"Helvetica-Bold",9)>110*mm:label=label[:-1]
        canvas.drawString(24*mm,A4[1]-10.5*mm,label)
        canvas.setFont("Helvetica",8)
        canvas.drawRightString(192*mm,A4[1]-10.5*mm,context)
        canvas.setStrokeColor(rule)
        canvas.line(18*mm,A4[1]-16*mm,192*mm,A4[1]-16*mm)
        canvas.line(18*mm,17*mm,192*mm,17*mm)
        canvas.setFillColor(muted)
        canvas.drawString(18*mm,12*mm,"SIMULADOR · BORRADOR · NO OFICIAL")
        canvas.drawRightString(192*mm,12*mm,f"Página {doc.page}")
        canvas.restoreState()
    doc=SimpleDocTemplate(buffer,pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,topMargin=24*mm,bottomMargin=23*mm,title="Informe del simulador - borrador",author="Simulador")
    doc.build(story,onFirstPage=page,onLaterPages=page)
    return buffer.getvalue()


@router.get("/reports/drafts/{did}/pdf")
def export_report_pdf(did:int,response:Response,expected_revision:int,user=Depends(report_reader)):
    draft=report_draft_detail(did,response,user)
    if draft["revision"]!=expected_revision:raise HTTPException(409,"Revisión desactualizada. Actualice la lista de borradores.")
    document=report_pdf(draft)
    with psycopg.connect() as conn:
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"report_draft_exported:pdf:{did}:revision:{expected_revision}:teacher:{user['id']}",))
    return Response(content=document,media_type="application/pdf",headers={
        "Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
        "Content-Disposition":f'attachment; filename="informe-{did}-r{draft["revision"]}-borrador.pdf"'})

def report_docx(draft):
    """Build a minimal editable OOXML document without external dependencies."""
    from io import BytesIO
    from zipfile import ZipFile, ZIP_DEFLATED
    from xml.sax.saxutils import escape
    import re
    paragraphs=[]
    def line(value,style="BodyText"):
        value=re.sub(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]", "", str(value))
        runs="<w:br/>".join('<w:t xml:space="preserve">'+escape(part)+'</w:t>' for part in value.replace("\r\n","\n").replace("\r","\n").split("\n"))
        paragraphs.append(f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r>{runs}</w:r></w:p>')
    def heading(value):line(value,"Heading2")
    def field(label,value):
        def cell(text,width,shade,bold):
            clean=re.sub(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]","",str(text))
            runs="<w:br/>".join('<w:t xml:space="preserve">'+escape(p)+'</w:t>' for p in clean.replace("\r\n","\n").replace("\r","\n").split("\n"))
            emphasis="<w:b/>" if bold else ""
            return f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{shade}"/></w:tcPr><w:p><w:pPr><w:pStyle w:val="FieldText"/></w:pPr><w:r><w:rPr>{emphasis}</w:rPr>{runs}</w:r></w:p></w:tc>'
        paragraphs.append('<w:tbl><w:tblPr><w:tblW w:w="9600" w:type="dxa"/><w:tblBorders><w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/></w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid><w:gridCol w:w="3072"/><w:gridCol w:w="6528"/></w:tblGrid><w:tr>'+cell(label,3072,"F1F5F9",True)+cell(value if value is not None else "No calculable",6528,"FFFFFF",False)+'</w:tr></w:tbl>')
    def chart(points,maximum,unit):
        # Editable native Word table bars, rather than external images or linked data.
        for label,value in points:
            line(f"{label}: {report_number(value)}{unit}")
            filled=round(8000*min(1,max(0,value/maximum)))
            cells=[]
            for width,color in ((filled,"426B85"),(8000-filled,"E2E8F0")):
                if width>0:cells.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{color}"/></w:tcPr><w:p><w:pPr><w:spacing w:before="0" w:after="0"/><w:rPr><w:sz w:val="8"/></w:rPr></w:pPr></w:p></w:tc>')
            grid="".join(f'<w:gridCol w:w="{width}"/>' for width in (filled,8000-filled) if width>0)
            paragraphs.append('<w:tbl><w:tblPr><w:tblW w:w="8000" w:type="dxa"/><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>'+grid+'</w:tblGrid><w:tr>'+"".join(cells)+'</w:tr></w:tbl>')
    render_report_content(draft,line,heading,field,chart)
    ns="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    rel="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    pkg="http://schemas.openxmlformats.org/package/2006/relationships"
    ct="http://schemas.openxmlformats.org/package/2006/content-types"
    declaration='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    styles=[]
    for name,size,bold in (("Normal",20,False),("BodyText",20,False),("FieldText",20,False),("Title",44,True),("Heading2",28,True),("Heading3",22,True)):
        heading_level={"Heading2":0,"Heading3":1}.get(name)
        style_attrs=' w:default="1"' if name=="Normal" else ""
        inheritance="" if name=="Normal" else '<w:basedOn w:val="Normal"/><w:next w:val="BodyText"/>'
        keep='<w:keepNext/><w:keepLines/>' if bold else ""
        outline=f'<w:outlineLvl w:val="{heading_level}"/>' if heading_level is not None else ""
        ppr=f'<w:pPr>{keep}<w:spacing w:before="{180 if bold else 0}" w:after="120"/>{outline}</w:pPr>'
        color="243B53" if bold else "202124"
        styles.append(f'<w:style w:type="paragraph" w:styleId="{name}"{style_attrs}><w:name w:val="{name}"/>{inheritance}{ppr}<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/>'+("<w:b/>" if bold else "")+f'<w:color w:val="{color}"/><w:sz w:val="{size}"/><w:lang w:val="es-ES"/></w:rPr></w:style>')
    scope=draft["content"]["report"]["scope"]
    centre=escape(re.sub(r"[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]","",str(scope.get("center_name") or "Centro educativo")))
    year=scope.get("academic_start_year")
    context=f"Curso {year}-{year+1}" if isinstance(year,int) else "Simulador de pruebas de diagnóstico"
    parts={
        "[Content_Types].xml":f'<Types xmlns="{ct}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>',
        "_rels/.rels":f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/></Relationships>',
        "word/_rels/document.xml.rels":f'<Relationships xmlns="{pkg}"><Relationship Id="rId1" Type="{rel}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="{rel}/footer" Target="footer1.xml"/><Relationship Id="rId3" Type="{rel}/header" Target="header1.xml"/></Relationships>',
        "word/styles.xml":f'<w:styles xmlns:w="{ns}">{"".join(styles)}</w:styles>',
        "word/header1.xml":f'<w:hdr xmlns:w="{ns}"><w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="5" w:color="CBD5E1"/></w:pBdr></w:pPr><w:r><w:rPr><w:b/><w:color w:val="243B53"/><w:sz w:val="18"/></w:rPr><w:t>{centre}</w:t></w:r><w:r><w:t xml:space="preserve"> · {context}</w:t></w:r></w:p></w:hdr>',
        "word/footer1.xml":f'<w:ftr xmlns:w="{ns}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:sz w:val="18"/></w:rPr><w:t xml:space="preserve">SIMULADOR · BORRADOR · NO OFICIAL · Página </w:t></w:r><w:fldSimple w:instr="PAGE"><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>',
        "word/document.xml":f'<w:document xmlns:w="{ns}" xmlns:r="{rel}"><w:body>{"".join(paragraphs)}<w:sectPr><w:headerReference w:type="default" r:id="rId3"/><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1361" w:right="1020" w:bottom="1304" w:left="1020" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>'
    }
    buffer=BytesIO()
    with ZipFile(buffer,"w",compression=ZIP_DEFLATED) as archive:
        for path,xml in parts.items():archive.writestr(path,declaration+xml)
    return buffer.getvalue()

@router.get("/reports/drafts/{did}/docx")
def export_report_docx(did:int,response:Response,expected_revision:int,user=Depends(report_reader)):
    draft=report_draft_detail(did,response,user)
    if draft["revision"]!=expected_revision:raise HTTPException(409,"Revisión desactualizada. Actualice la lista de borradores.")
    document=report_docx(draft)
    with psycopg.connect() as conn:
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"report_draft_exported:docx:{did}:revision:{expected_revision}:teacher:{user['id']}",))
    return Response(content=document,media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",headers={
        "Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
        "Content-Disposition":f'attachment; filename="informe-{did}-r{draft["revision"]}-borrador.docx"'})

@router.delete("/reports/drafts/{did}")
def delete_report_draft(did:int,user=Depends(report_reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        row=conn.execute("DELETE FROM report_drafts WHERE id=%s AND owner_id=%s RETURNING id",(did,user["id"])).fetchone()
        if not row:raise HTTPException(404,"Borrador no disponible")
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"report_draft_deleted:{did}:teacher:{user['id']}",))
    return {"ok":True}

@router.get("/analysis/convocations/{cid}")
def analysis_convocation(cid:int,response:Response,user=Depends(analyst)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row=conn.execute("SELECT id,status,exam_version_id FROM convocations WHERE id=%s AND status='closed'",(cid,)).fetchone()
            if not row:raise HTTPException(404,"Convocatoria cerrada no disponible")
            result=aggregate_snapshot(correction_snapshot(conn,cid,row))
            result["validated"]=validation_state(conn,cid)["validated"]
            return result



from psycopg.types.json import Jsonb
from rubrics import Rubric

class ManualInput(BaseModel):
    levels:list[int]=Field(min_length=1,max_length=20)
    expected_revision:int=Field(ge=0)

def manual_question(conn,cid,pos,qid,user):
    row=access(conn,cid,user)
    if row[1]!="closed":raise HTTPException(409,"Convocatoria no cerrada")
    q=next((q for q in conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]["questions"] if q["id"]==qid),None)
    if not q or q["type"] not in ("open_text","short_text") or not q.get("rubric"):raise HTTPException(404,"Pregunta con rúbrica no disponible")
    item=conn.execute("SELECT status,manual_levels,revision FROM correction_items WHERE convocation_id=%s AND position=%s AND question_id=%s FOR UPDATE",(cid,pos,qid)).fetchone()
    if not item or item[0]=="omitted":raise HTTPException(404,"Respuesta corregible no disponible")
    answer=conn.execute("SELECT answer_text FROM student_answers WHERE convocation_id=%s AND position=%s AND question_id=%s",(cid,pos,qid)).fetchone()
    if not answer or not answer[0] or not answer[0].strip():raise HTTPException(404,"Respuesta no disponible")
    return q,item,answer[0]

@router.get("/convocations/{cid}/correction/{pos}/{qid}")
def manual_detail(cid:int,pos:int,qid:str,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        q,item,text=manual_question(conn,cid,pos,qid,user)
        content=conn.execute("SELECT v.content FROM convocations c JOIN exam_versions v ON v.id=c.exam_version_id WHERE c.id=%s",(cid,)).fetchone()[0]
        unit=next((u for u in content.get("units",[]) if u["id"]==q.get("unit_id")),None)
    return {"unit_title":unit["title"] if unit else None,"stimulus_text":q.get("stimulus_text") or (unit["stimulus"]["text"] if unit else content["stimulus"]["text"]),"max_score":q["points"],"prompt":q["prompt"],"answer":text,"rubric":q["rubric"],"levels":item[1],"revision":item[2]}

def record_correction_revision(conn,cid,pos,kind,item_id,user,levels,score):
    # Both callers already hold the convocation and correction-row locks.
    table,key=("correction_items","question_id") if kind=="individual" else ("grouped_correction_items","group_id")
    old=conn.execute(f"SELECT revision,manual_levels,score,corrected_by FROM {table} WHERE convocation_id=%s AND position=%s AND {key}=%s",(cid,pos,item_id)).fetchone()
    conn.execute("""INSERT INTO correction_history(convocation_id,position,kind,item_id,revision,teacher_id,previous_levels,new_levels,previous_score,new_score,previous_teacher_id)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(cid,pos,kind,item_id,old[0]+1,user["id"],Jsonb(old[1]) if old[1] is not None else None,Jsonb(levels),old[2],score,old[3]))

@router.get("/convocations/{cid}/correction-history")
def correction_history(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        access(conn,cid,user)
        rows=conn.execute("""SELECT position,kind,item_id,revision,teacher_id,previous_teacher_id,previous_levels,new_levels,previous_score,new_score,created_at
            FROM correction_history WHERE convocation_id=%s ORDER BY id DESC LIMIT 1001""",(cid,)).fetchall()
    return {"revisions":[{"position":p,"kind":k,"item_id":i,"revision":r,"teacher_id":t,"previous_teacher_id":pt,
        "previous_levels":pl,"new_levels":nl,"previous_score":float(ps) if ps is not None else None,"new_score":float(ns),"created_at":at,
        "discrepancy":pt is not None and pt!=t and (pl!=nl or ps!=ns)} for p,k,i,r,t,pt,pl,nl,ps,ns,at in rows[:1000]],"truncated":len(rows)>1000}

def save_manual_levels(conn,cid,pos,qid,user,q,levels):
    require_editable(conn,cid)
    rubric=Rubric.model_validate(q["rubric"])
    if len(levels)!=len(rubric.criteria) or any(not 0<=n<len(c.levels) for n,c in zip(levels,rubric.criteria)):raise HTTPException(422,"Niveles no válidos")
    score=sum(c.levels[n].points for n,c in zip(levels,rubric.criteria))
    rubric_maximum=sum(c.levels[-1].points for c in rubric.criteria)
    maximum=Decimal(str(q["points"]))
    score=(score*maximum/rubric_maximum).quantize(Decimal("0.0001"),rounding=ROUND_HALF_UP) if rubric_maximum>0 else Decimal(0)
    status="correct" if score==maximum else "incorrect" if score==0 else "partial"
    record_correction_revision(conn,cid,pos,"individual",qid,user,levels,score)
    conn.execute("UPDATE correction_items SET status=%s,score=%s,manual_levels=%s,corrected_by=%s,corrected_at=now(),revision=revision+1 WHERE convocation_id=%s AND position=%s AND question_id=%s",(status,score,Jsonb(levels),user["id"],cid,pos,qid))
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"manual_correction:{cid}:{pos}:{qid}:teacher:{user['id']}",))
    return score,maximum

@router.put("/convocations/{cid}/correction/{pos}/{qid}")
def manual_save(cid:int,pos:int,qid:str,body:ManualInput,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        q,item,_=manual_question(conn,cid,pos,qid,user)
        if item[2]!=body.expected_revision:raise HTTPException(409,"Otra corrección ha modificado la respuesta")
        score,maximum=save_manual_levels(conn,cid,pos,qid,user,q,body.levels)
    return {"score":float(score),"max_score":float(maximum),"revision":item[2]+1}


# AI proposals are restricted to assigned correctors, even for mixed-role accounts.
from pydantic import StrictInt, ConfigDict
from typing import Literal

class AiProposalInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    model:str=Field(min_length=1,max_length=160)
    reviewed_answer:str=Field(min_length=1,max_length=8000)
    privacy_reviewed:Literal[True]
    expected_revision:int=Field(ge=0)

def ai_assigned_question(conn,cid,pos,qid,user):
    actor=conn.execute("SELECT id FROM teachers WHERE id=%s AND enabled AND 'corrector'=ANY(roles) FOR UPDATE",(user["id"],)).fetchone()
    if not actor:raise HTTPException(403,"Permiso de corrección revocado")
    q,item,answer=manual_question(conn,cid,pos,qid,user)
    if not conn.execute("SELECT 1 FROM convocation_correctors WHERE convocation_id=%s AND teacher_id=%s",(cid,user["id"])).fetchone():
        raise HTTPException(404,"Convocatoria no disponible")
    return q,item,answer

@router.get("/convocations/{cid}/correction/{pos}/{qid}/ai-proposals/configuration")
def ai_correction_configuration(cid:int,pos:int,qid:str,response:Response,user=Depends(corrector)):
    import os
    from ai_provider import settings
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        ai_assigned_question(conn,cid,pos,qid,user)
    config,enabled=settings()
    if not enabled:config=None
    return {"enabled":bool(config),"models":config["models"] if config else [],"draft_only":True}

@router.post("/convocations/{cid}/correction/{pos}/{qid}/ai-proposals",status_code=201)
def create_ai_proposal(cid:int,pos:int,qid:str,body:AiProposalInput,response:Response,user=Depends(corrector)):
    from ai_provider import propose_correction
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        q,item,_=ai_assigned_question(conn,cid,pos,qid,user)
        require_editable(conn,cid)
        if item[2]!=body.expected_revision:raise HTTPException(409,"Otra corrección ha modificado la respuesta")
    # Never send the stored original answer automatically. The reviewer supplies
    # a separately inspected text; no database lock is held during inference.
    draft=propose_correction(body.model,q["prompt"],body.reviewed_answer,q["rubric"],q["points"])
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        _,current,_=ai_assigned_question(conn,cid,pos,qid,user)
        require_editable(conn,cid)
        if current[2]!=body.expected_revision:raise HTTPException(409,"La corrección cambió durante la generación")
        pid=conn.execute("""INSERT INTO ai_correction_proposals
            (convocation_id,position,question_id,teacher_id,source_revision,model,levels,justification,suggested_score,max_score)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",
            (cid,pos,qid,user["id"],current[2],body.model,Jsonb(draft["levels"]),draft["justification"],draft["suggested_score"],draft["max_score"])).fetchone()[0]
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"ai_proposal_created:{pid}:teacher:{user['id']}",))
    return {**draft,"id":pid,"source_revision":body.expected_revision,"state":"pending"}

@router.get("/convocations/{cid}/correction/{pos}/{qid}/ai-proposals")
def list_ai_proposals(cid:int,pos:int,qid:str,response:Response,user=Depends(corrector)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        ai_assigned_question(conn,cid,pos,qid,user)
        with conn.cursor(row_factory=dict_row) as cur:
            rows=cur.execute("""SELECT id,teacher_id,source_revision,model,levels,justification,suggested_score,max_score,
                state,reviewed_by,reviewed_at,reviewed_levels,result_revision,created_at
                FROM ai_correction_proposals WHERE convocation_id=%s AND position=%s AND question_id=%s
                ORDER BY id DESC LIMIT 100""",(cid,pos,qid)).fetchall()
    return {"proposals":rows}

class AiReviewInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    decision:Literal["accepted","modified","rejected"]
    expected_revision:int=Field(ge=0)
    levels:list[StrictInt]|None=Field(default=None,min_length=1,max_length=20)

@router.put("/convocations/{cid}/correction/{pos}/{qid}/ai-proposals/{pid}/review")
def review_ai_proposal(cid:int,pos:int,qid:str,pid:int,body:AiReviewInput,response:Response,user=Depends(corrector)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        q,item,_=ai_assigned_question(conn,cid,pos,qid,user)
        proposal=conn.execute("""SELECT state,source_revision,levels FROM ai_correction_proposals
            WHERE id=%s AND convocation_id=%s AND position=%s AND question_id=%s FOR UPDATE""",(pid,cid,pos,qid)).fetchone()
        if not proposal:raise HTTPException(404,"Propuesta no disponible")
        if proposal[0]!="pending":raise HTTPException(409,"Propuesta ya revisada")
        if item[2]!=body.expected_revision:raise HTTPException(409,"Otra corrección ha modificado la respuesta")
        if body.decision=="rejected":
            if body.levels is not None:raise HTTPException(422,"El rechazo no admite niveles")
            score=None
            revision=item[2]
            reviewed_levels=None
            result_revision=None
        else:
            if proposal[1]!=item[2]:raise HTTPException(409,"Propuesta desactualizada")
            if body.decision=="accepted":
                if body.levels is not None:raise HTTPException(422,"La aceptación usa los niveles originales")
                levels=proposal[2]
            else:
                if body.levels is None or body.levels==proposal[2]:raise HTTPException(422,"Indique niveles modificados")
                levels=body.levels
            score,_=save_manual_levels(conn,cid,pos,qid,user,q,levels)
            revision=item[2]+1
            reviewed_levels=Jsonb(levels)
            result_revision=revision
        conn.execute("""UPDATE ai_correction_proposals SET state=%s,reviewed_by=%s,reviewed_at=now(),
            reviewed_levels=%s,result_revision=%s WHERE id=%s""",
            (body.decision,user["id"],reviewed_levels,result_revision,pid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"ai_proposal_{body.decision}:{pid}:teacher:{user['id']}",))
    return {"id":pid,"state":body.decision,"score":float(score) if score is not None else None,"revision":revision}

def grouped_question(conn,cid,pos,gid,user):
    row=access(conn,cid,user)
    if row[1]!="closed" or not row[2]:raise HTTPException(409,"Convocatoria no cerrada")
    content=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]
    unit=next((u for u in content.get("units",[]) if any(g["id"]==gid for g in u.get("grouped_rubrics",[]))),None)
    if unit is None:raise HTTPException(404,"Grupo de corrección no disponible")
    group=next(g for g in unit["grouped_rubrics"] if g["id"]==gid)
    item=conn.execute("SELECT status,manual_levels,revision,max_score,score FROM grouped_correction_items WHERE convocation_id=%s AND position=%s AND group_id=%s FOR UPDATE",(cid,pos,gid)).fetchone()
    if not item:raise HTTPException(404,"Corrección conjunta no disponible")
    texts=dict(conn.execute("SELECT question_id,answer_text FROM student_answers WHERE convocation_id=%s AND position=%s AND question_id=ANY(%s)",(cid,pos,group["question_ids"])).fetchall())
    questions={q["id"]:q for q in content["questions"]}
    responses=[{"question_id":qid,"prompt":questions[qid]["prompt"],"stimulus_text":questions[qid].get("stimulus_text") or unit.get("stimulus",{}).get("text",""),"answer":texts.get(qid) or ""} for qid in group["question_ids"]]
    return group,item,responses

@router.get("/convocations/{cid}/grouped-correction/{pos}/{gid}")
def grouped_detail(cid:int,pos:int,gid:str,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        group,item,responses=grouped_question(conn,cid,pos,gid,user)
    return {"group_id":gid,"title":group["title"],"responses":responses,"rubric":group["rubric"],"competency_only":bool(group.get("competency_only")),"status":item[0],"levels":item[1],"revision":item[2],"max_score":float(item[3]),"score":float(item[4]) if item[4] is not None else None}

@router.put("/convocations/{cid}/grouped-correction/{pos}/{gid}")
def grouped_save(cid:int,pos:int,gid:str,body:ManualInput,user=Depends(reader)):
    with psycopg.connect() as conn:
        recheck_teacher_write(conn,user)
        group,item,responses=grouped_question(conn,cid,pos,gid,user)
        require_editable(conn,cid)
        if item[0]=="omitted":raise HTTPException(409,"Bloque completamente omitido")
        if item[2]!=body.expected_revision:raise HTTPException(409,"Otra corrección ha modificado el grupo")
        rubric=Rubric.model_validate(group["rubric"])
        if len(body.levels)!=len(rubric.criteria) or any(not 0<=n<len(c.levels) for n,c in zip(body.levels,rubric.criteria)):raise HTTPException(422,"Niveles no válidos")
        maximum=sum(c.levels[-1].points for c in rubric.criteria)
        if maximum!=item[3]:raise HTTPException(409,"Puntuación máxima incoherente")
        score=sum(c.levels[n].points for n,c in zip(body.levels,rubric.criteria))
        status="correct" if score==maximum else "incorrect" if score==0 else "partial"
        record_correction_revision(conn,cid,pos,"grouped",gid,user,body.levels,score)
        conn.execute("UPDATE grouped_correction_items SET status=%s,score=%s,manual_levels=%s,corrected_by=%s,corrected_at=now(),revision=revision+1 WHERE convocation_id=%s AND position=%s AND group_id=%s",(status,score,Jsonb(body.levels),user["id"],cid,pos,gid))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"grouped_correction:{cid}:{pos}:{gid}:teacher:{user['id']}",))
    return {"score":float(score),"max_score":float(maximum),"revision":item[2]+1,"status":status}
