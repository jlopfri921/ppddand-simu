from decimal import Decimal
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,Field
from teachers import require_roles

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

@router.put("/convocations/{cid}/correctors")
def assign(cid:int,body:Assignment,user=Depends(manager)):
    with psycopg.connect() as conn:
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
        return {"convocations":conn.execute("""SELECT c.id,c.title,c.status,g.name AS group_name,s.name AS subject_name
          FROM convocations c JOIN training_groups g ON g.id=c.group_id JOIN subjects s ON s.id=c.subject_id
          WHERE c.status='closed' AND ((%s AND c.created_by=%s) OR (%s AND EXISTS
          (SELECT 1 FROM convocation_correctors a WHERE a.convocation_id=c.id AND a.teacher_id=%s))) ORDER BY c.id DESC""",
          ("manager" in user["roles"],user["id"],"corrector" in user["roles"],user["id"])).fetchall()}

def score_item(q,choice,text=None):
    maximum=Decimal(str(q["points"]))
    if q["type"] in ("open_text","short_text"):
        return ("pending",None,maximum) if text and text.strip() else ("omitted",Decimal(0),maximum)
    if q["type"]!="single_choice":return "pending",None,maximum
    if choice is None:return "omitted",Decimal(0),maximum
    if choice==q["correct_index"]:return "correct",maximum,maximum
    return "incorrect",Decimal(0),maximum

@router.post("/convocations/{cid}/correction/run")
def run(cid:int,user=Depends(reader)):
    with psycopg.connect() as conn:
        row=access(conn,cid,user)
        if row[1]!="closed" or not row[2]:raise HTTPException(409,"Cierre la convocatoria antes de corregir")
        if conn.execute("SELECT 1 FROM correction_runs WHERE convocation_id=%s",(cid,)).fetchone():
            return {"corrected":True,"already_exists":True}
        questions=conn.execute("SELECT content FROM exam_versions WHERE id=%s",(row[2],)).fetchone()[0]["questions"]
        positions=conn.execute("SELECT position FROM participants WHERE convocation_id=%s AND submitted_at IS NOT NULL",(cid,)).fetchall()
        answers={(p,q):(a,t) for p,q,a,t in conn.execute("SELECT position,question_id,choice,answer_text FROM student_answers WHERE convocation_id=%s",(cid,)).fetchall()}
        for (pos,) in positions:
            for q in questions:
                status,score,maximum=score_item(q,*answers.get((pos,q["id"]),(None,None)))
                conn.execute("INSERT INTO correction_items(convocation_id,position,question_id,status,score,max_score) VALUES (%s,%s,%s,%s,%s,%s)",(cid,pos,q["id"],status,score,maximum))
        conn.execute("INSERT INTO correction_runs(convocation_id,teacher_id) VALUES (%s,%s)",(cid,user["id"]))
        conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"correction_run:{cid}:teacher:{user['id']}",))
    return {"corrected":True,"already_exists":False}

@router.get("/convocations/{cid}/correction")
def results(cid:int,response:Response,user=Depends(reader)):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect() as conn:
        row=access(conn,cid,user)
        if row[1]!="closed":raise HTTPException(409,"Convocatoria no cerrada")
        corrected=bool(conn.execute("SELECT 1 FROM correction_runs WHERE convocation_id=%s",(cid,)).fetchone())
        participants=conn.execute("SELECT position,submitted_at IS NOT NULL,finish_reason FROM participants WHERE convocation_id=%s ORDER BY position",(cid,)).fetchall()
        items=conn.execute("SELECT position,question_id,status,score,max_score FROM correction_items WHERE convocation_id=%s ORDER BY position,question_id",(cid,)).fetchall()
        assigned=[r[0] for r in conn.execute("SELECT teacher_id FROM convocation_correctors WHERE convocation_id=%s ORDER BY teacher_id",(cid,)).fetchall()]
    by_position={}
    for p,q,s,v,m in items:
        by_position.setdefault(p,[]).append({"question_id":q,"status":s,"score":float(v) if v is not None else None,"max_score":float(m)})
    rows=[]
    for p,submitted,reason in participants:
        records=by_position.get(p,[])
        complete=corrected and submitted and bool(records) and all(i["score"] is not None for i in records)
        rows.append({"position":p,"submitted":submitted,"finish_reason":reason,"items":records,"score":sum(i["score"] for i in records) if complete else None,"max_score":sum(i["max_score"] for i in records) if records else None})
    return {"corrected":corrected,"corrector_ids":assigned,"participants":rows}
