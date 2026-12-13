"""Positive template round trips and late-failure rollback in disposable CI."""
import secrets
from unittest.mock import patch
import psycopg
from fastapi import HTTPException
from security import digest
from teachers import TeacherPrincipal
import exams

suffix=secrets.token_hex(8)
token=digest(secrets.token_urlsafe(32))
with psycopg.connect() as c:
    tid=c.execute("INSERT INTO teachers(idea_id,email,roles) VALUES (%s,%s,ARRAY['manager']) RETURNING id",("ci_import_"+suffix,suffix+"@example.invalid")).fetchone()[0]
    c.execute("INSERT INTO teacher_sessions VALUES (%s,%s,now()+interval '2 hours')",(token,tid))
user=TeacherPrincipal({"id":tid,"roles":["manager"]},token)
tables=("bank_questions","bank_question_versions","bank_stimuli","bank_stimulus_versions","bank_media","rubrics","rubric_versions","exam_drafts","security_audit")
def counts():
    with psycopg.connect() as c:
        return {t:c.execute("SELECT count(*) FROM "+t).fetchone()[0] for t in tables}
try:
    before=counts()
    doc=exams.decode_exam_docx(exams.exam_docx_template("LEN",user).body)
    sheet=exams.decode_exam_xlsx(exams.exam_xlsx_template("LEN",user).body)
    for model in (doc,sheet):
        assert model.package.questions and model.units
        decoded=exams.decode_portable_zip(exams.encode_portable_zip(model))
        assert decoded.model_dump(mode="json")==model.model_dump(mode="json")
        exams.inspect_exam_package(decoded)
    assert counts()==before
    # compose_units is reached only after linked content has been inserted.
    with patch.object(exams,"compose_units",side_effect=HTTPException(422,"Synthetic late failure")) as late:
        try:
            exams.import_exam_package(doc,user)
        except HTTPException as e:
            assert e.status_code==422
        else:
            raise AssertionError("Late failure not propagated")
        assert late.called
    assert counts()==before,"Partial import persisted"
finally:
    with psycopg.connect() as c:
        c.execute("DELETE FROM teachers WHERE id=%s",(tid,))
print("Office and ZIP roundtrip, read-only validation and late rollback passed")
