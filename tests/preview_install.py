"""Only run on an empty, disposable database migrated to the current head."""
import json
from pathlib import Path
import teachers
import os
import runpy
import secrets
from unittest.mock import patch

import psycopg
import exams
from security import verify


def counts():
    tables = ("teachers", "training_groups", "academic_years", "exam_drafts",
              "bank_questions", "teacher_sessions", "admin_credentials", "convocations",
              "bank_media", "bank_stimuli", "rubrics", "security_audit")
    with psycopg.connect() as c:
        return {t: c.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in tables}


def install():
    runpy.run_path(os.environ["PREVIEW_SCRIPT"], run_name="__main__")


baseline = counts()
assert not baseline["teachers"] and not baseline["admin_credentials"]
os.environ.pop("PPDD_SAMPLE_MODE", None)
try:
    install()
except SystemExit as exc:
    assert "Solo para el proyecto" in str(exc)
else:
    raise AssertionError("Preview isolation flag required")

os.environ["PPDD_SAMPLE_MODE"] = "isolated-local-preview"
key = secrets.token_urlsafe(24)
real_load = exams.load_starter


def interrupted(body, user, **kwargs):
    result = real_load(body, user, **kwargs)
    if body.collection == "fra":
        raise InterruptedError("synthetic: after collection four")
    return result


with patch("getpass.getpass", return_value=key), patch.object(exams, "load_starter", interrupted):
    try:
        install()
    except InterruptedError:
        pass
    else:
        raise AssertionError("Interruption missing")
assert counts() == baseline, "Partial installation was committed"
print("Interrupted preview rolled back")

with patch("getpass.getpass", return_value=key) as prompt:
    install()
    first = counts()
    install()
    assert counts() == first and prompt.call_count == 2

with psycopg.connect() as c:
    row = c.execute("SELECT password_hash FROM teachers WHERE idea_id='docente'").fetchone()
    assert row and verify(row[0], key)
    assert c.execute("SELECT count(*) FROM security_audit WHERE event='local_teacher_preview_v1'").fetchone()[0] == 1
for table, total in [("teachers",1),("training_groups",2),("exam_drafts",5),("bank_questions",100),
                     ("teacher_sessions",0),("admin_credentials",0),("convocations",0)]:
    assert first[table] == total, table
print("Preview retry and repeated startup passed")

# Two parts must commit together and a lost response must be safe to repeat.
with psycopg.connect(autocommit=True) as c:
 uid=c.execute("SELECT id FROM teachers").fetchone()[0]
 token=secrets.token_hex(32)
 c.execute("INSERT INTO teacher_sessions VALUES (%s,%s,now()+interval '5 minutes')",(token,uid))
 user=teachers.TeacherPrincipal(dict(id=uid,roles=['manager']),token)
 a=json.loads(Path(exams.__file__).with_name('starter_mat.json').read_text(encoding='utf-8'))
 a.update(duration_minutes=30,mode='faithful',grade_code='eso_2')
 batch=exams.GuidedParts.model_validate({'parts':[dict(a,code='G-P1'),dict(a,code='G-P2')]})
 revision=exams.save_workspace("guide",exams.WorkspaceSave(revision=0,content={"items":[{}]}),user)["revision"]
 def batch_counts():return c.execute("select (select count(*) from bank_questions),(select count(*) from exam_drafts),(select revision from teacher_workspace where area='guide')").fetchone()
 before=batch_counts()
 real=exams.persist_package
 def broken(*args,**kwargs):
  if args[0].code=="G-P2":raise RuntimeError('interrupted')
  return real(*args,**kwargs)
 try:
  with patch.object(exams,'persist_package',broken):exams.finish_parts(revision,batch,user)
 except RuntimeError as err:assert str(err)=='interrupted'
 else:raise AssertionError()
 assert batch_counts()==before
 saved=exams.finish_parts(revision,batch,user)
 replay=exams.finish_parts(revision,batch,user)
 assert replay["ids"]==saved["ids"] and replay["recovered"] and batch_counts()==(140,7,2)
 print("batch rollback/retry/replay passed",flush=True)
 from fastapi import Response,HTTPException
 catalog=exams.session_sources(Response(),user)["sources"]
 assert len(catalog)==5
 def pick(*codes,visual="modern"):
  chosen=[next(x for x in catalog if x["code"].startswith(code)) for code in codes]
  return exams.SessionSelection(sources=chosen,visual=visual)
 plan=pick("ENG","MAT","LEN")
 preview=exams.session_plan("preview",plan,user)["parts"]
 assert len(preview)==6 and all(item["mapped"]==10 for item in preview)
 assert [p["audio"] for p in preview]==[True,False,False,False,True,False]
 assert sum(p["rubrics"] for p in preview)==13
 assert batch_counts()==(140,7,2)
 stale=plan.model_copy(deep=True)
 stale.sources[0].revision+=1
 try:exams.session_plan("create",stale,user)
 except HTTPException as error:assert error.status_code==409
 else:raise AssertionError("Stale revision accepted")
 original_reserve=exams.reserve_draft_slot
 def interrupt_pair(conn,owner):
  original_reserve(conn,owner)
  if conn.execute("SELECT count(*) FROM exam_drafts").fetchone()[0]==8:raise InterruptedError
 with patch.object(exams,"reserve_draft_slot",interrupt_pair):
  try:exams.session_plan("create",plan,user)
  except InterruptedError:pass
  else:raise AssertionError("Missing interruption")
 assert batch_counts()==(140,7,2)
 for choice in (plan,pick("FRA","MAT-ESO2-COSTA","LEN",visual="classic")):
  parts=exams.session_plan("create",choice,user)["parts"]
  again=exams.session_plan("create",choice,user)["parts"]
  assert [p["id"] for p in parts]==[p["id"] for p in again] and all(p["existing"] for p in again)
  seen=set()
  for part in parts:
   payload=c.execute("SELECT payload FROM exam_drafts WHERE id=%s",(part["id"],)).fetchone()[0]
   assert payload["visual_template"]==choice.visual and payload["evaluation"]["duration_minutes"]==30
   assert payload["evaluation"]["mode"]=="faithful"
   ids=[q for u in payload["units"] for q in u["question_version_ids"]]
   assert len(ids)==10 and not seen.intersection(ids)
   seen.update(ids)
   assert all(u["listening"]["mode"]=="collective" for u in payload["units"] if u.get("listening"))
  assert len(seen)==60
 assert batch_counts()==(140,19,2)
 print("Session plans: both languages, both maths models, 120 references, rollback and replay passed")
 # Two language tracks, one mixed class and a class without French.
 import campaigns,convocations
 versions=exams.session_plan("create",pick("LEN","MAT","ENG","FRA"),user)["parts"]
 assert len(versions)==8
 groups=[v[0] for v in c.execute("SELECT id FROM training_groups ORDER BY id")]
 ids=dict(c.execute("SELECT code,id FROM subjects").fetchall())
 schedule=[]
 for i,part in enumerate(versions):
  day=min(3,1+i//2)
  version=exams.finalize_working_draft(part["id"],1,user)
  schedule.append(dict(day_number=day,part_number=1+i%2,exam_version_id=version["version_id"],
   groups=[dict(group_id=g,scheduled_at=f"2027-03-{14+day}T{10+i%2}:00:00+01:00") for g in groups]))
 distribution=[dict(group_id=g,total=2,counts={ids["ENG"]:1+i,ids["FRA"]:1-i}) for i,g in enumerate(groups)]
 mixed=campaigns.DiagnosticSeries(title="Mixed language test",purpose="technical",minimum_break_minutes=15,
    parts=schedule,distribution=distribution)
 for bad in ("total","missing","time","capacity"):
  case=mixed.model_copy(deep=True)
  if bad=="total":case.distribution[0].total=3
  if bad=="missing":case.distribution=[]
  if bad=="time":case.parts[7].groups[0].scheduled_at=case.parts[6].groups[0].scheduled_at
  if bad=="capacity":
   case.distribution[0].total=31
   case.distribution[0].counts[ids["ENG"]]=30
  try:campaigns.create_diagnostic_series(case,user)
  except HTTPException as error:assert error.status_code==422
  else:raise AssertionError(bad)
 assert c.execute("SELECT count(*) FROM diagnostic_series").fetchone()[0]==0
 series=campaigns.create_diagnostic_series(mixed,user)
 assert sum(len(p["convocation_ids"]) for p in series["parts"])==14
 sid=series["id"]
 for g in groups:
  matrix=campaigns.roster_matrix(sid,g,Response(),user)
  for pos in (1,2):
   assert sum(a["position"]==pos and a["attendance"]=="not_prepared" for a in matrix["attendance"])==6
 french=c.execute("""SELECT c.id FROM convocations c JOIN subjects s ON s.id=c.subject_id
     WHERE c.group_id=%s AND s.code='FRA'""",(groups[0],)).fetchall()
 assert len(french)==2
 for cid, in french:
  try:convocations.credentials(cid,convocations.Generate(count=2),user)
  except HTTPException as error:assert error.status_code==409
  else:raise AssertionError("Wrong language seat count accepted")
  convocations.credentials(cid,convocations.Generate(count=1),user)
  assert c.execute("SELECT position FROM participants WHERE convocation_id=%s",(cid,)).fetchall()==[(2,)]
 assert c.execute("SELECT count(distinct roster_pseudonym) FROM participants").fetchone()[0]==1
 print("Parallel languages, capacity, schedule, zero seats and stable pseudonyms passed")
 c.execute("DELETE FROM teacher_sessions WHERE token_hash=%s",(token,))
