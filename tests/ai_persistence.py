"""Exercise real PostgreSQL transactions with deterministic inference, inside disposable CI."""
from unittest.mock import patch
import psycopg
from fastapi import HTTPException,Response
import ai_provider as ai
import bank
from teachers import TeacherPrincipal, recheck_teacher_write
from security import digest
import secrets

def rejects(code,fn):
    try:fn()
    except HTTPException as e:assert e.status_code==code,(e.status_code,code)
    else:raise AssertionError("Expected HTTP rejection")

with psycopg.connect() as c:
    actor=c.execute("SELECT id FROM teachers WHERE idea_id='ci_teacher'").fetchone()[0]
    other=c.execute("SELECT id FROM teachers WHERE idea_id='ci_reviewer'").fetchone()[0]
    # The HTTPS flow disables ci_teacher at its end; use the still-active reviewer.
    subject=c.execute("SELECT id FROM subjects WHERE code='LEN'").fetchone()[0]
# Use actual synthetic sessions for direct calls to authenticated write handlers.
with psycopg.connect() as c:
    token=digest(secrets.token_urlsafe(32))
    c.execute("INSERT INTO teacher_sessions VALUES (%s,%s,now()+interval '2 hours')",(token,other))
user=TeacherPrincipal({"id":other,"roles":["manager"]},token)
stranger={"id":actor}
# A revoked exact session cannot be reused even if the actor remains enabled.
with psycopg.connect() as c:
    revoked=digest(secrets.token_urlsafe(32))
    c.execute("INSERT INTO teacher_sessions VALUES (%s,%s,now()+interval '2 hours')",(revoked,other))
    c.execute("DELETE FROM teacher_sessions WHERE token_hash=%s",(revoked,))
with psycopg.connect() as c:
    rejects(401,lambda:recheck_teacher_write(c,TeacherPrincipal({"id":other,"roles":["manager"]},revoked)))
template=ai.get_template(subject,Response(),user)
version=template["version"]
item={"subject_id":subject,"model":"ci-fake","kind":"single_choice","topic":"Contexto original CI IA","expected_template_version":version}
q={"title":"Pregunta IA CI","prompt":"Enunciado exclusivo IA CI 001","type":"single_choice","options":["Uno","Dos"],"correct_index":1}
config={"provider":"ollama","models":["ci-fake"],"url":"http://localhost:11434"}
with patch.object(ai,"configuration",return_value=config),patch.object(ai,"generate_json",return_value=q):
    plan=ai.create_batch(ai.BatchPlan(title="Lote CI IA",items=[item,{**item,"topic":"Segundo contexto"}]),user)
    bid=plan["id"]
    batch=ai.get_batch(bid,Response(),user)
    first,second=batch["items"]
    rejects(404,lambda:ai.get_batch(bid,Response(),stranger))
    rejects(401,lambda:ai.run_batch_item(bid,first["id"],TeacherPrincipal({"id":actor},digest(secrets.token_urlsafe(32)))))
    result=ai.run_batch_item(bid,first["id"],user)
    assert result["status"]=="done"
    assert ai.run_batch_item(bid,first["id"],user)["already_completed"]
    rejects(409,lambda:ai.run_batch_item(bid,second["id"],user))
    state=ai.get_batch(bid,Response(),user)["items"]
    assert state[0]["status"]=="done" and state[1]["status"]=="failed"
    with psycopg.connect() as c:
        c.execute("UPDATE ai_batch_items SET status='running' WHERE id=%s",(second["id"],))
    with patch.object(ai,"generate_json",return_value={**q,"prompt":"Enunciado exclusivo IA CI 002"}):
        assert ai.run_batch_item(bid,second["id"],user)["status"]=="done"
    state=ai.get_batch(bid,Response(),user)["items"]
    assert state[1]["attempts"]==2 and all(i["status"]=="done" for i in state)
    hist=bank.history(result["question_id"],Response(),user)["versions"]
    assert hist[0]["review_status"]=="draft"
    assert hist[0]["content"]["ai_generation"]["model"]=="ci-fake"
    revised=bank.revise(result["question_id"],bank.Revise(**q,expected_version=1),user)
    hist=bank.history(result["question_id"],Response(),user)["versions"]
    assert hist[0]["content"]["provenance"]=="ai_assisted_revised"
    assert hist[0]["content"]["revision_of"]==hist[1]["id"]
    assert hist[1]["content"]["provenance"]=="ai_assisted_draft"
print("AI persistence checks passed")
