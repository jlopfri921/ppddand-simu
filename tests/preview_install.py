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
 c.execute("DELETE FROM teacher_sessions WHERE token_hash=%s",(token,))
