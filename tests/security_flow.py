"""Integration tests against a disposable CI deployment. No real users."""
import json
import ssl
import http.cookiejar
import urllib.request
import urllib.error
import sys
import secrets
import subprocess
import os
import time

base=sys.argv[1]
context=ssl.create_default_context(cafile=sys.argv[2])
def client():
    jar=http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=context),urllib.request.HTTPCookieProcessor(jar))
def call(c,path,method="GET",body=None,expected=200):
    data=None if body is None else json.dumps(body).encode()
    req=urllib.request.Request(base+path,data=data,method=method,headers={"Content-Type":"application/json"})
    try:
        with c.open(req,timeout=15) as r:
            status=r.status
            result=json.load(r)
    except urllib.error.HTTPError as e:
        status=e.code
        try:
            result=json.load(e)
        except (ValueError, UnicodeError):
            raise AssertionError(f"{method} {path}: HTTP {status}, respuesta no JSON") from None
    assert status==expected,(path,status,expected)
    return result

admin=client()
teacher=client()
anonymous=client()
pw=sys.argv[3]
call(admin,"/api/admin/login","POST",{"username":"admin","password":pw})
call(admin,"/api/admin/me")
call(admin,"/api/admin/institution","PUT",{"name":"Centro ficticio CI","code":"","locality":"","province":"","contact_email":""})
assert call(admin,"/api/admin/institution")["institution"]["name"]=="Centro ficticio CI"
created=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_teacher","email":"ci@example.invalid","roles":["corrector"]},201)
teacher_id=created["id"]
password=secrets.token_urlsafe(24)
activation={"code":created["activation_code"],"password":password}
call(teacher,"/api/teacher/activate","POST",activation)
call(anonymous,"/api/teacher/activate","POST",activation,400)
call(teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password})
assert call(teacher,"/api/teacher/me")["roles"]==["corrector"]
call(teacher,"/api/teacher/spaces/corrector")
call(teacher,"/api/teacher/spaces/manager",expected=403)
call(teacher,"/api/admin/institution",expected=401)
call(admin,f"/api/admin/teachers/{teacher_id}/permissions","PUT",{"enabled":True,"roles":["manager"]})
call(teacher,"/api/teacher/me",expected=401)
call(teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password})
call(teacher,"/api/teacher/spaces/manager")
call(teacher,"/api/teacher/spaces/corrector",expected=403)
# AUTH02: account isolation, unknown identity throttling and existing session preservation.
limited=client()
limited_pw=secrets.token_urlsafe(24)
limited_account=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_limited","email":"limited@example.invalid","roles":["corrector"]},201)
# AUTH04: unknown codes have a bounded guard independent of valid activations.
# Isolate this threshold test from earlier CI smoke requests (disposable DB only).
subprocess.run(["docker","compose","exec","-T","db","psql","-U","ppdd","-d","ppdd","-v","ON_ERROR_STOP=1","-c","UPDATE invalid_auth_guard SET failures=0,blocked_until=NULL WHERE scope='activation'"],check=True,timeout=30)
for _ in range(30):
    call(anonymous,"/api/teacher/activate","POST",{"code":secrets.token_urlsafe(32),"password":limited_pw},400)
call(anonymous,"/api/teacher/activate","POST",{"code":secrets.token_urlsafe(32),"password":limited_pw},429)
call(limited,"/api/teacher/activate","POST",{"code":limited_account["activation_code"],"password":limited_pw})
subprocess.run(["docker","compose","exec","-T","db","psql","-U","ppdd","-d","ppdd","-v","ON_ERROR_STOP=1","-c","UPDATE invalid_auth_guard SET blocked_until=now()-interval '1 second' WHERE scope='activation'"],check=True,timeout=30)
call(anonymous,"/api/teacher/activate","POST",{"code":secrets.token_urlsafe(32),"password":limited_pw},400)
print("AUTH04 invalid activation guard and valid activation isolation passed",flush=True)
call(limited,"/api/teacher/login","POST",{"idea_id":"ci_limited","password":limited_pw})
for _ in range(10):
    call(anonymous,"/api/teacher/login","POST",{"idea_id":"CI_LIMITED","password":"invalid-test-password"},401)
call(anonymous,"/api/teacher/login","POST",{"idea_id":"ci_limited","password":limited_pw},429)
call(limited,"/api/teacher/me")
# Earlier smoke requests use this same singleton; reset only the disposable fixture.
subprocess.run(["docker","compose","exec","-T","db","psql","-U","ppdd","-d","ppdd","-v","ON_ERROR_STOP=1","-c","UPDATE teacher_login_guard SET failures=0,blocked_until=NULL WHERE id=1"],check=True,timeout=30)
for i in range(10):
    call(anonymous,"/api/teacher/login","POST",{"idea_id":f"ci_unknown_{i}","password":"invalid-test-password"},401)
call(anonymous,"/api/teacher/login","POST",{"idea_id":"ci_unknown_extra","password":"invalid-test-password"},429)
call(teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password})
# Advance only synthetic CI guard timestamps to exercise expiry without sleeping.
subprocess.run(["docker","compose","exec","-T","db","sh","-ec",'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "UPDATE teachers SET login_blocked_until=now()-interval \'1 second\' WHERE idea_id=\'ci_limited\'; UPDATE teacher_login_guard SET blocked_until=now()-interval \'1 second\' WHERE id=1;"'],check=True,timeout=30)
call(limited,"/api/teacher/login","POST",{"idea_id":"ci_limited","password":limited_pw})
call(anonymous,"/api/teacher/login","POST",{"idea_id":"ci_unknown_extra","password":"invalid-test-password"},401)
print("AUTH02 account isolation and expiry passed",flush=True)
year=call(admin,"/api/admin/institution/years","POST",{"start_year":2026},201)["id"]
call(admin,f"/api/admin/institution/years/{year}/activate","PUT")

# Maintenance diagnostics are admin-only, bounded and contain only explicit fields.
maintenance_path="/api/admin/institution/maintenance"
call(anonymous,maintenance_path,expected=401)
call(teacher,maintenance_path,expected=401)
retention_path="/api/admin/institution/retention-inventory"
call(anonymous,retention_path,expected=401)
call(teacher,retention_path,expected=401)
inventory=call(admin,retention_path)
assert set(inventory)=={"read_only","policy_configured","deletion_enabled","years","counts"}
assert inventory["read_only"] is True and inventory["policy_configured"] is False and inventory["deletion_enabled"] is False
assert all(set(y)=={"start_year","active","open_convocations","closed_convocations","draft_convocations","cancelled_convocations","participants"} for y in inventory["years"])
assert all(isinstance(n,int) and n>=0 for n in inventory["counts"].values())
with admin.open(base+retention_path,timeout=15) as response:
    assert response.headers.get("Cache-Control")=="no-store"
before_maintenance=call(admin,"/api/admin/institution")
diagnostics=call(admin,maintenance_path)
assert set(diagnostics)=={"database","schema_revisions","database_bytes","open_convocations","active_academic_years","backup_status","restore_method","read_only"}
assert diagnostics["database"]=="available" and diagnostics["read_only"] is True
assert diagnostics["schema_revisions"] and diagnostics["database_bytes"]>0
assert diagnostics["active_academic_years"]==1 and diagnostics["open_convocations"]==0
assert diagnostics["backup_status"]=="not_verified" and diagnostics["restore_method"]=="server_console"
with admin.open(base+maintenance_path,timeout=15) as response:
    assert response.headers.get("Cache-Control")=="no-store"
call(admin,maintenance_path,"POST",{},405)
assert call(admin,"/api/admin/institution")==before_maintenance
print("Maintenance diagnostics permissions, response minimization and read-only contract passed",flush=True)

group=call(admin,"/api/admin/institution/groups","POST",{"year_id":year,"name":"2 ESO CI","capacity":33},201)["id"]
catalog=call(teacher,"/api/teacher/convocations/catalog")
subject=catalog["subjects"][0]["id"]
rubric={"title":"Rúbrica ficticia CI","criteria":[{"title":"Comprensión","levels":[{"label":"Inicial","descriptor":"No responde","points":"0"},{"label":"Completo","descriptor":"Respuesta adecuada","points":"2"}]}]}
rub=call(teacher,"/api/teacher/rubrics","POST",{**rubric,"subject_id":subject},201)
call(anonymous,"/api/teacher/rubrics",expected=401)
call(teacher,f"/api/teacher/rubrics/{rub['id']}/versions","POST",{**rubric,"title":"Revisión CI","expected_version":1},201)
call(teacher,f"/api/teacher/rubrics/{rub['id']}/versions","POST",{**rubric,"expected_version":1},409)
versions=call(teacher,f"/api/teacher/rubrics/{rub['id']}/versions")["versions"]
assert len(versions)==2 and versions[1]["content"]["title"]=="Rúbrica ficticia CI"
bankpath="/api/teacher/bank/questions"
bankq={"title":"Lectura CI","prompt":"¿Qué actividad se menciona?","stimulus":"La biblioteca organiza una lectura.","type":"single_choice","options":["Lectura","Carrera"],"correct_index":0,"points":"1","competency":"Comprensión escrita","difficulty":"basic"}
call(anonymous,bankpath,expected=401)
bq=call(teacher,bankpath,"POST",{**bankq,"subject_id":subject},201)
call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"correct_index":9},422)
assert call(teacher,bankpath+"?difficulty=basic&search=Lectura")["questions"][0]["id"]==bq["id"]
call(teacher,bankpath+f"/{bq['id']}/versions","POST",{**bankq,"title":"Lectura revisada","expected_version":1},201)
call(teacher,bankpath+f"/{bq['id']}/versions","POST",{**bankq,"expected_version":1},409)
history=call(teacher,bankpath+f"/{bq['id']}/versions")["versions"]
assert len(history)==2 and history[1]["content"]["title"]=="Lectura CI"
stimpath="/api/teacher/bank/stimuli"
stim={"title":"Biblioteca CI","text":"Texto original de prueba","language":"es","source_note":"Original CI"}
call(anonymous,stimpath,expected=401)
st=call(teacher,stimpath,"POST",{**stim,"subject_id":subject},201)
linked=call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"stimulus_version_id":st["version_id"]},201)
linked2=call(teacher,bankpath,"POST",{**bankq,"title":"Segunda pregunta CI","subject_id":subject,"stimulus_version_id":st["version_id"]},201)
call(teacher,stimpath+f"/{st['id']}/versions","POST",{**stim,"text":"Texto revisado","expected_version":1},201)
call(teacher,stimpath+f"/{st['id']}/versions","POST",{**stim,"expected_version":1},409)
assert call(teacher,stimpath+f"/{st['id']}/versions")["versions"][1]["content"]["text"]=="Texto original de prueba"
for linked_id in (linked["id"],linked2["id"]):
    version=call(teacher,bankpath+f"/{linked_id}/versions")["versions"][0]["content"]
    assert version["stimulus"]=="Texto original de prueba" and version["stimulus_version_id"]==st["version_id"]
assert call(teacher,stimpath+f"?subject_id={subject}")["stimuli"][0]["version"]==2
import base64,io,wave
media_path="/api/teacher/bank/media"
audio=io.BytesIO()
with wave.open(audio,"wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b"\x00\x00"*800)
media_body={"subject_id":subject,"title":"Audio de prueba CI","data_base64":base64.b64encode(audio.getvalue()).decode(),"description":"Silencio técnico","transcript":"Silencio de prueba","source_note":"Generado para CI"}
call(anonymous,media_path,expected=401)
call(teacher,media_path,"POST",{**media_body,"data_base64":"bm90IG1lZGlh"},422)
call(teacher,media_path,"POST",{**media_body,"transcript":""},422)
asset=call(teacher,media_path,"POST",media_body,201)
assert asset["mime_type"]=="audio/wav"
assert call(teacher,media_path)["media"][0]["id"]==asset["id"]
with teacher.open(base+media_path+f"/{asset['id']}/content",timeout=15) as result:
    assert result.headers.get_content_type()=="audio/wav" and result.read().startswith(b"RIFF")
# Compressed audio and image fixtures generated inside the disposable deployment.
for fmt,codec,mime in (("mp3","libmp3lame","audio/mpeg"),("ogg","libvorbis","audio/ogg")):
    compressed=subprocess.check_output(["docker","compose","exec","-T","backend","ffmpeg","-v","error","-f","lavfi","-i","anullsrc=r=24000:cl=mono","-t","0.2","-c:a",codec,"-f",fmt,"pipe:1"],timeout=30)
    uploaded=call(teacher,media_path,"POST",{**media_body,"title":"Audio "+fmt+" CI","data_base64":base64.b64encode(compressed).decode()},201)
    assert uploaded["mime_type"]==mime
    with teacher.open(base+media_path+f"/{uploaded['id']}/content",timeout=15) as result:
        assert result.headers.get_content_type()==mime and len(result.read())>0
png=subprocess.check_output(["docker","compose","exec","-T","backend","python","-c","from PIL import Image; import sys; Image.new('RGB',(16,16),'white').save(sys.stdout.buffer,format='PNG')"],timeout=30)
image_asset=call(teacher,media_path,"POST",{**media_body,"title":"Imagen CI","description":"Cuadrado blanco","transcript":"","data_base64":base64.b64encode(png).decode()},201)
assert image_asset["mime_type"]=="image/png"
payload={"group_id":group,"subject_id":subject,"title":"Simulacro ficticio CI","part":"Parte 1","scheduled_at":"2027-01-15T10:00:00+01:00","duration_minutes":60}
call(anonymous,"/api/teacher/convocations","POST",payload,401)
cid=call(teacher,"/api/teacher/convocations","POST",payload,201)["id"]
assert call(teacher,"/api/teacher/convocations")["convocations"][0]["id"]==cid
call(teacher,f"/api/teacher/convocations/{cid}","PUT",{**payload,"duration_minutes":75})
models=call(teacher,"/api/teacher/exam-models")["models"]
assert len(models)==4
model=next(m for m in models if m["subject_id"]==subject)
other=next(m for m in models if m["subject_id"]!=subject)
call(anonymous,"/api/teacher/exam-models",expected=401)
call(teacher,f"/api/teacher/convocations/{cid}/exam-version","PUT",{"exam_version_id":other["version_id"]},422)
call(teacher,f"/api/teacher/convocations/{cid}/exam-version","PUT",{"exam_version_id":model["version_id"]})
assert call(teacher,"/api/teacher/convocations")["convocations"][0]["exam_version_id"]==model["version_id"]
assert len(call(teacher,f"/api/teacher/exam-models/versions/{model['version_id']}")["content"]["questions"])==2
template_path=f"/api/teacher/convocations/{cid}/visual-template"
assert call(teacher,"/api/teacher/convocations")["convocations"][0]["visual_template"]=="modern"
call(anonymous,template_path,"PUT",{"visual_template":"classic"},401)
call(teacher,template_path,"PUT",{"visual_template":"invalid"},422)
call(teacher,template_path,"PUT",{"visual_template":"classic"})
configured=next(x for x in call(teacher,"/api/teacher/convocations")["convocations"] if x["id"]==cid)
assert configured["visual_template"]=="classic" and configured["exam_version_id"]==model["version_id"]

# Generate cards through the authenticated HTTPS client without logging secrets.
req=urllib.request.Request(base+f"/api/teacher/convocations/{cid}/credentials",data=b'{"count":33}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    assert result.headers.get_content_type()=="application/pdf"
    pdf=result.read()
    assert pdf.startswith(b"%PDF")
# Exercise distribution sheet download before requiring its audit event.
with teacher.open(base+f"/api/teacher/convocations/{cid}/distribution-sheet",timeout=30) as distribution:
    assert distribution.status==200
    assert distribution.headers.get("Cache-Control")=="no-store"
    assert distribution.read().startswith(b"%PDF")
# Parse the actual generated PDF in CI, never print the credentials.
from io import BytesIO
from pypdf import PdfReader
import re
reader=PdfReader(BytesIO(pdf))
assert len(reader.pages)==5
card_text=reader.pages[0].extract_text()
student_password=re.search(r"Clave: ([A-Za-z0-9_-]+)",card_text).group(1)
student_login={"convocation":f"SIM-{cid}","username":f"SIM{cid}-01","password":student_password}
assert len(call(teacher,f"/api/teacher/convocations/{cid}/participants")["participants"])==33
call(teacher,f"/api/teacher/convocations/{cid}/participants/1/distributed","PUT",{"distributed":True})
batch_path=f"/api/teacher/convocations/{cid}/participants/distribution-batch"
call(anonymous,batch_path,"PUT",{"positions":[2,3],"distributed":True},401)
call(teacher,batch_path,"PUT",{"positions":[2,2],"distributed":True},422)
call(teacher,batch_path,"PUT",{"positions":[2,999999],"distributed":True},404)
assert not next(p for p in call(teacher,f"/api/teacher/convocations/{cid}/participants")["participants"] if p["position"]==2)["distributed"]
assert call(teacher,batch_path,"PUT",{"positions":[2,3],"distributed":True})["changed"]==2
assert call(teacher,batch_path,"PUT",{"positions":[2,3],"distributed":True})["changed"]==0
assert call(teacher,batch_path,"PUT",{"positions":[2,3],"distributed":False})["changed"]==2

call(teacher,f"/api/teacher/convocations/{cid}/credentials","POST",{"count":33},409)
call(anonymous,f"/api/teacher/convocations/{cid}/participants",expected=401)
call(teacher,f"/api/teacher/convocations/{cid}/open","POST",{},409)
applicator=client()
app_pw=secrets.token_urlsafe(24)
app=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_applicator","email":"app@example.invalid","roles":["applicator"]},201)
call(applicator,"/api/teacher/activate","POST",{"code":app["activation_code"],"password":app_pw})
call(applicator,"/api/teacher/login","POST",{"idea_id":"ci_applicator","password":app_pw})
call(applicator,f"/api/teacher/convocations/{cid}/participants",expected=404)
call(teacher,f"/api/teacher/convocations/{cid}/applicators","PUT",{"teacher_ids":[app["id"]]})
assert len(call(applicator,f"/api/teacher/convocations/{cid}/participants")["participants"])==33
call(applicator,template_path,"PUT",{"visual_template":"modern"},403)
# Mixed-role teachers must see only assigned exams in the applicator workspace.
conv_path="/api/teacher/convocations"
assert {c["id"] for c in call(applicator,conv_path+"?assigned_only=true")["convocations"]}=={cid}
assert call(teacher,conv_path+"?assigned_only=true")["convocations"]==[]
call(anonymous,conv_path+"?assigned_only=true",expected=401)
call(applicator,"/api/teacher/spaces/manager",expected=403)
call(applicator,"/api/teacher/spaces/corrector",expected=403)
call(applicator,"/api/admin/teachers",expected=401)
call(admin,"/api/teacher/me",expected=401)
call(admin,f"/api/admin/teachers/{app['id']}/permissions","PUT",{"enabled":True,"roles":["manager","applicator"]})
call(applicator,"/api/teacher/me",expected=401)
call(applicator,"/api/teacher/login","POST",{"idea_id":"ci_applicator","password":app_pw})
call(applicator,"/api/teacher/spaces/manager")
call(applicator,"/api/teacher/spaces/applicator")
own_unassigned=call(applicator,conv_path,"POST",{**payload,"title":"Convocatoria propia no asignada CI"},201)["id"]
assert {c["id"] for c in call(applicator,conv_path)["convocations"]}=={cid,own_unassigned}
assert {c["id"] for c in call(applicator,conv_path+"?assigned_only=true")["convocations"]}=={cid}
# Distinct managers: shared role does not confer ownership of private convocations.
foreign_path=conv_path+f"/{own_unassigned}"
call(teacher,foreign_path+"/participants",expected=404)
call(teacher,foreign_path,"PUT",payload,404)
call(teacher,foreign_path+"/cancel","POST",{},404)
call(teacher,foreign_path+"/visual-template","PUT",{"visual_template":"classic"},404)
assert next(x for x in call(applicator,conv_path)["convocations"] if x["id"]==own_unassigned)["status"]=="draft"
call(applicator,conv_path+f"/{own_unassigned}/cancel","POST",{})
call(admin,f"/api/admin/teachers/{app['id']}/permissions","PUT",{"enabled":True,"roles":["applicator"]})
call(applicator,"/api/teacher/me",expected=401)
call(applicator,"/api/teacher/login","POST",{"idea_id":"ci_applicator","password":app_pw})
call(applicator,"/api/teacher/spaces/manager",expected=403)
assert {c["id"] for c in call(applicator,conv_path)["convocations"]}=={cid}
print("Staff profiles, mixed-role assigned-only listing and revocation passed",flush=True)
call(applicator,f"/api/teacher/convocations/{cid}/open","POST",{})
call(teacher,template_path,"PUT",{"visual_template":"modern"},404)

call(anonymous,"/api/student/login","POST",{"convocation":f"SIM-{cid}","username":f"SIM{cid}-01","password":"invalid-credential-123"},401)
call(anonymous,"/api/student/me",expected=401)
# AUTH03: ten bad passwords affect only the targeted participant.
for _ in range(9):
    call(anonymous,"/api/student/login","POST",{**student_login,"password":"invalid-credential-123"},401)
call(anonymous,"/api/student/login","POST",student_login,429)
# Another participant can enter through the same gateway while position one is throttled.
other_student=client()
other_key=re.findall(r"Clave: ([A-Za-z0-9_-]+)",card_text)[2]
call(other_student,"/api/student/login","POST",{"convocation":f"SIM-{cid}","username":f"SIM{cid}-03","password":other_key})
call(other_student,"/api/student/logout","POST",{})
# Restore the synthetic third participant's initial state for later admission tests.
subprocess.run(["docker","compose","exec","-T","db","psql","-U","ppdd","-d","ppdd","-v","ON_ERROR_STOP=1","-c",f"UPDATE participants SET started_at=NULL,last_seen=NULL,effective_deadline=NULL WHERE convocation_id={int(cid)} AND position=3; UPDATE participants SET login_blocked_until=now()-interval '1 second' WHERE convocation_id={int(cid)} AND position=1"],check=True,timeout=30)
student=client()
call(student,"/api/student/login","POST",student_login)
print("AUTH03 participant isolation and expiry passed",flush=True)
assert call(student,"/api/student/me")["visual_template"]=="classic"
call(student,template_path,"PUT",{"visual_template":"modern"},401)
exam=call(student,"/api/student/exam")
assert len(exam["questions"])==2 and all(set(q)=={"id","type","prompt","options"} for q in exam["questions"])
qid=exam["questions"][0]["id"]
call(student,"/api/student/answers/"+qid,"PUT",{"choice":0,"review":True})
call(student,"/api/student/answers/"+qid,"PUT",{"choice":99,"review":False},422)
call(student,"/api/student/heartbeat","POST",{})
stats=call(applicator,f"/api/teacher/convocations/{cid}/supervision")
assert stats["participants"][0]["answered"]==1 and stats["participants"][0]["recent_activity"]
call(applicator,f"/api/teacher/convocations/{cid}/participants/1/lock","PUT",{"locked":True})
call(student,"/api/student/exam",expected=401)
call(student,"/api/student/login","POST",student_login,401)
call(applicator,f"/api/teacher/convocations/{cid}/participants/1/lock","PUT",{"locked":False})
call(student,"/api/student/login","POST",student_login)
assert call(student,"/api/student/exam")["answers"][qid]=={"choice":0,"review":True}
incident=call(applicator,f"/api/teacher/convocations/{cid}/incidents","POST",{"position":1,"category":"connection"},201)["id"]
call(applicator,f"/api/teacher/convocations/{cid}/incidents/{incident}/resolve","POST",{})
call(student,"/api/student/submit","POST",{})
call(student,"/api/student/answers/"+qid,"PUT",{"choice":1},409)
assert call(applicator,f"/api/teacher/convocations/{cid}/supervision")["participants"][0]["finish_reason"]=="voluntary"
# Start a second actual participant; accelerate database time only in disposable CI.
second_password=re.findall(r"Clave: ([A-Za-z0-9_-]+)",card_text)[1]
second=client()
call(second,"/api/student/login","POST",{"convocation":f"SIM-{cid}","username":f"SIM{cid}-02","password":second_password})
call(second,"/api/student/answers/"+qid,"PUT",{"choice":1})
# Individual clock and interruption regression, using real authenticated endpoints.
timing_path=f"/api/teacher/convocations/{cid}"
before=call(applicator,timing_path+"/supervision")["participants"][1]
assert before["started_at"] and before["effective_deadline"]
from datetime import datetime
def iso_time(value):
    return datetime.fromisoformat(value.replace("Z","+00:00"))
assert abs((iso_time(before["effective_deadline"])-iso_time(before["started_at"])).total_seconds()-before["assigned_seconds"])<1
call(second,"/api/student/logout","POST",{})
second_login={"convocation":f"SIM-{cid}","username":f"SIM{cid}-02","password":second_password}
call(second,"/api/student/login","POST",second_login)
assert call(applicator,timing_path+"/supervision")["participants"][1]["effective_deadline"]==before["effective_deadline"]
paused=call(applicator,timing_path+"/participants/2/pause","POST",{"reason":"computer"})
assert paused["remaining_seconds"]>0
call(second,"/api/student/exam",expected=401)
call(second,"/api/student/login","POST",second_login,409)
call(applicator,timing_path+"/participants/2/pause","POST",{"reason":"computer"},409)
resume_body={"interruption_id":paused["interruption_id"],"compensation_seconds":0}
resumed=call(applicator,timing_path+"/participants/2/resume","POST",resume_body)
assert resumed["awaiting_reconnection"] and resumed["expires_at"] is None
reserved=call(applicator,timing_path+"/supervision")["participants"][1]
assert reserved["resume_remaining_seconds"]==paused["remaining_seconds"]
call(applicator,timing_path+"/participants/2/resume","POST",resume_body,409)
call(applicator,timing_path+"/close","POST",{},409)
call(applicator,timing_path+"/admission/close","POST",{})
call(second,"/api/student/login","POST",second_login)
after=call(applicator,timing_path+"/supervision")["participants"][1]
assert after["resume_remaining_seconds"] is None
assert after["started_at"]==before["started_at"]
assert call(second,"/api/student/exam")["answers"][qid]["choice"]==1
third=client()
call(third,"/api/student/login","POST",{"convocation":f"SIM-{cid}","username":f"SIM{cid}-03","password":re.findall(r"Clave: ([A-Za-z0-9_-]+)",card_text)[2]},401)

subprocess.run(["docker","compose","exec","-T","db","psql","-U","ppdd","-d","ppdd","-v","ON_ERROR_STOP=1","-c",f"UPDATE participants SET effective_deadline=clock_timestamp()-interval '1 second' WHERE convocation_id={int(cid)} AND position=2"],check=True,env={**os.environ,"POSTGRES_PASSWORD":"ci-only-ephemeral-password"})
for _ in range(20):
    stats=call(applicator,f"/api/teacher/convocations/{cid}/supervision")
    if stats["participants"][1]["finish_reason"]=="timeout":break
    time.sleep(1)
assert stats["status"]=="open"
assert stats["participants"][1]["finish_reason"]=="timeout"
assert stats["participants"][1]["answered"]==1
assert not stats["participants"][2]["submitted"]
call(second,"/api/student/exam",expected=401)
late_path=timing_path+"/participants/3/late-admission"
late_reason={"justification":"Incorporación excepcional autorizada en CI"}
call(applicator,timing_path+"/participants/3/attendance","PUT",{"absent":True})
call(applicator,late_path,"POST",late_reason,409)
call(applicator,timing_path+"/participants/3/attendance","PUT",{"absent":False})
call(applicator,late_path,"POST",late_reason,201)
call(applicator,late_path,"POST",late_reason,409)
call(applicator,timing_path+"/close","POST",{},409)
call(applicator,late_path,"DELETE")
call(applicator,late_path,"DELETE",expected=409)
call(third,"/api/student/login","POST",{"convocation":f"SIM-{cid}","username":f"SIM{cid}-03","password":re.findall(r"Clave: ([A-Za-z0-9_-]+)",card_text)[2]},401)
call(applicator,timing_path+"/participants/3/attendance","PUT",{"absent":True})
call(applicator,timing_path+"/close","POST",{})
assert call(applicator,timing_path+"/supervision")["status"]=="closed"
call(teacher,template_path,"PUT",{"visual_template":"modern"},404)
assert next(x for x in call(teacher,"/api/teacher/convocations")["convocations"] if x["id"]==cid)["visual_template"]=="classic"
# A second draft using the identical exam version must have independent presentation.
other_template_id=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Aislamiento visual CI"},201)["id"]
other_template_path=f"/api/teacher/convocations/{other_template_id}"
call(teacher,other_template_path+"/exam-version","PUT",{"exam_version_id":model["version_id"]})
call(teacher,other_template_path+"/visual-template","PUT",{"visual_template":"modern"})
by_id={x["id"]:x for x in call(teacher,"/api/teacher/convocations")["convocations"]}
assert by_id[cid]["visual_template"]=="classic" and by_id[other_template_id]["visual_template"]=="modern"
assert by_id[cid]["exam_version_id"]==by_id[other_template_id]["exam_version_id"]==model["version_id"]
call(teacher,other_template_path+"/cancel","POST",{})

# Real browser integration is optional for non-browser recovery workflows.
# Credentials travel only through stdin, never through argv or a saved artifact.
if os.environ.get("CI_STUDENT_BROWSER")=="1":
    for template in ("classic","modern"):
        browser_id=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Navegador CI "+template},201)["id"]
        browser_path=f"/api/teacher/convocations/{browser_id}"
        call(teacher,browser_path+"/exam-version","PUT",{"exam_version_id":model["version_id"]})
        call(teacher,browser_path+"/visual-template","PUT",{"visual_template":template})
        call(teacher,browser_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
        req=urllib.request.Request(base+browser_path+"/credentials",data=b'{"count":1}',method="POST",headers={"Content-Type":"application/json"})
        with teacher.open(req,timeout=30) as response:
            key=re.search(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(response.read())).pages[0].extract_text()).group(1)
        call(applicator,browser_path+"/open","POST",{})
        fixture={"convocation":f"SIM-{browser_id}","username":f"SIM{browser_id}-01","password":key,"template":template}
        subprocess.run(["node","tests/browser_student.mjs"],input=json.dumps(fixture),text=True,check=True,timeout=120)
        supervised=call(applicator,browser_path+"/supervision")["participants"]
        assert len(supervised)==1 and supervised[0]["submitted"] and supervised[0]["answered"]==2
        assert supervised[0]["finish_reason"]=="voluntary"
        call(applicator,browser_path+"/close","POST",{})
    print("Real student browser sessions and supervision passed for both templates",flush=True)


corrector=client()
cor_pw=secrets.token_urlsafe(24)
cor=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_corrector","email":"cor@example.invalid","roles":["corrector"]},201)
call(corrector,"/api/teacher/activate","POST",{"code":cor["activation_code"],"password":cor_pw})
call(corrector,"/api/teacher/login","POST",{"idea_id":"ci_corrector","password":cor_pw})
call(corrector,f"/api/teacher/convocations/{cid}/correction",expected=404)
call(teacher,f"/api/teacher/convocations/{cid}/correctors","PUT",{"teacher_ids":[cor["id"]]})
assert call(teacher,f"/api/teacher/convocations/{cid}/correctors")["teacher_ids"]==[cor["id"]]
call(corrector,f"/api/teacher/convocations/{cid}/correctors",expected=403)
assert call(corrector,"/api/teacher/spaces/corrector")["available"]
call(applicator,f"/api/teacher/convocations/{cid}/correction",expected=403)
assert call(corrector,"/api/teacher/correction/convocations")["convocations"][0]["id"]==cid
call(corrector,f"/api/teacher/convocations/{cid}/correction/run","POST",{})
result=call(corrector,f"/api/teacher/convocations/{cid}/correction")
assert result["corrected"]
assert result["participants"][0]["score"]==1
assert result["participants"][1]["score"]==0
assert result["participants"][2]["score"] is None
assert {i["status"] for i in result["participants"][0]["items"]}=={"correct","omitted"}
assert {i["status"] for i in result["participants"][1]["items"]}=={"incorrect","omitted"}
assert call(corrector,f"/api/teacher/convocations/{cid}/correction/run","POST",{})["already_exists"]
call(teacher,f"/api/teacher/convocations/{cid}/cancel","POST",{},404)
call(teacher,f"/api/teacher/convocations/{cid}","PUT",payload,404)
# Second full workflow: open response, immutable rubric snapshot and manual scoring.
open_rubric={"title":"Expresión escrita CI","criteria":[{"title":"Adecuación","levels":[{"label":"Inicial","descriptor":"Insuficiente","points":"0"},{"label":"Parcial","descriptor":"Desarrollo parcial","points":"1.5"},{"label":"Completo","descriptor":"Desarrollo completo","points":"3"}]},{"title":"Claridad","levels":[{"label":"Inicial","descriptor":"No se entiende","points":"0"},{"label":"Completo","descriptor":"Se entiende","points":"2"}]}]}
# Codes deliberately differ from points and can repeat between distinct criteria.
for criterion in open_rubric["criteria"]:
    for index,level in enumerate(criterion["levels"]):
        level["response_code"]="C"+str(index)
for invalid_codes in (["C0","C0","C2"],["C0",None,"C2"],["C0"," ","C2"]):
    invalid=json.loads(json.dumps(open_rubric))
    for level,code in zip(invalid["criteria"][0]["levels"],invalid_codes):
        level["response_code"]=code
    call(teacher,"/api/teacher/rubrics","POST",{**invalid,"subject_id":subject},422)
rb=call(teacher,"/api/teacher/rubrics","POST",{**open_rubric,"subject_id":subject},201)
model_body={"subject_id":subject,"code":"CI-OPEN","title":"Actividad escrita CI","stimulus":"Una biblioteca de una localidad ficticia organiza actividades.","prompt":"Explica dos ventajas de la lectura.","rubric_version_id":rb["version_id"],"question_type":"open_text"}
call(anonymous,"/api/teacher/exam-models/open","POST",model_body,401)
call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"subject_id":other["subject_id"]},422)
policy={"mode":"collective","repetitions":2,"reading_seconds":60,"pause_seconds":30,"media_ids":[asset["id"]]}
call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"listening":{**policy,"repetitions":0}},422)
call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"listening":{**policy,"media_ids":[2147483647]}},422)
profile=call(teacher,"/api/teacher/evaluation-profiles")["profiles"][0]
assert profile["duration_minutes"]==60
assert profile["allowed_duration_minutes"]==[30,60]
assert profile["part_duration_minutes"]==30 and profile["complete_duration_minutes"]==60
for invalid_duration in (5,29,31,45,59,61,75,240):
    call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"evaluation":{"mode":"faithful","duration_minutes":invalid_duration}},422)
for invalid_warnings in ([30],[31],[5,5],[0]):
    call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"evaluation":{"mode":"faithful","duration_minutes":30,"warning_minutes":invalid_warnings}},422)
call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"listening":{**policy,"mode":"individual"}},422)
training=call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"code":"CI-TRAINING","evaluation":{"mode":"training","duration_minutes":45},"listening":{**policy,"mode":"individual"}},201)
assert call(teacher,f"/api/teacher/exam-models/versions/{training['version_id']}")["content"]["evaluation"]["duration_minutes"]==45
resources={"image_ids":[image_asset["id"]],"tables":[{"caption":"Datos CI","headers":["A","B"],"rows":[["1","2"]]}],"charts":[{"title":"Gráfico CI","kind":"bar","unit":"m","labels":["A","B"],"values":[-2,3]}],"geometries":[{"title":"Rectángulo CI","kind":"rectangle","a":6,"b":4,"c":1,"unit":"cm","show_dimensions":True,"alt":"Rectángulo"}],"expressions":[{"kind":"fraction","a":"3","b":"4"}]}
for invalid in ({"image_ids":[asset["id"]]},{"tables":[{"caption":"Inválida","headers":["A","B"],"rows":[["1"]]}]},{"charts":[{"title":"Inválido","kind":"pie","labels":["A","B"],"values":[-1,2]}]},{"geometries":[{"title":"Inválida","kind":"circle","a":0,"alt":"Círculo"}]},{"expressions":[{"kind":"fraction","a":"1","b":""}]}):
    call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,**invalid},422)
written_model=call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,**resources,"listening":policy},201)

# Real browser recovery of a written response, isolated from other fixtures.
if os.environ.get("CI_STUDENT_BROWSER")=="1":
    recovery_id=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Recuperación navegador CI"},201)["id"]
    recovery_path=f"/api/teacher/convocations/{recovery_id}"
    call(teacher,recovery_path+"/exam-version","PUT",{"exam_version_id":written_model["version_id"]})
    call(teacher,recovery_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
    req=urllib.request.Request(base+recovery_path+"/credentials",data=b'{"count":1}',method="POST",headers={"Content-Type":"application/json"})
    with teacher.open(req,timeout=30) as response:
        key=re.search(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(response.read())).pages[0].extract_text()).group(1)
    call(applicator,recovery_path+"/open","POST",{})
    fixture={"convocation":f"SIM-{recovery_id}","username":f"SIM{recovery_id}-01","password":key}
    subprocess.run(["node","tests/browser_student_recovery.mjs"],input=json.dumps(fixture),text=True,check=True,timeout=120)
    supervised=call(applicator,recovery_path+"/supervision")["participants"]
    assert len(supervised)==1 and supervised[0]["submitted"] and supervised[0]["answered"]==1
    assert supervised[0]["finish_reason"]=="voluntary"
    call(applicator,recovery_path+"/close","POST",{})
    print("Real browser written response recovery and supervision passed",flush=True)

stimulus_snapshot=call(teacher,f"/api/teacher/exam-models/versions/{written_model['version_id']}")["content"]["stimulus"]
for key in ("tables","charts","geometries","expressions"):
    assert stimulus_snapshot[key]==resources[key]
assert stimulus_snapshot["images"]==[{"id":image_asset["id"],"alt":"Cuadrado blanco"}]
assert call(teacher,f"/api/teacher/exam-models/versions/{written_model['version_id']}")["content"]["evaluation"]["mode"]=="faithful"
campaign_body={"title":"Campaña ficticia CI","exam_version_id":written_model["version_id"],"groups":[{"group_id":group,"scheduled_at":"2027-01-15T10:00:00+01:00"}]}
call(anonymous,"/api/teacher/campaigns",expected=401)
call(teacher,"/api/teacher/campaigns","POST",{**campaign_body,"groups":campaign_body["groups"]*2},422)
campaign=call(teacher,"/api/teacher/campaigns","POST",campaign_body,201)
assert campaign["duration_minutes"]==60 and campaign["mode"]=="faithful"
campaign_detail=call(teacher,f"/api/teacher/campaigns/{campaign['id']}")
ccid=campaign["convocation_ids"][0]
assert campaign_detail["convocations"][0]["exam_version_id"]==written_model["version_id"]
call(teacher,f"/api/teacher/convocations/{ccid}/exam-version","PUT",{"exam_version_id":training["version_id"]},409)
call(teacher,f"/api/teacher/convocations/{ccid}","PUT",{**payload,"duration_minutes":45},409)

assert call(teacher,f"/api/teacher/exam-models/versions/{written_model['version_id']}")["content"]["listening"]==policy
call(teacher,"/api/teacher/exam-models/open","POST",model_body,409)
call(teacher,f"/api/teacher/rubrics/{rb['id']}/versions","POST",{**open_rubric,"title":"Versión posterior","expected_version":1},201)
snapshot=call(teacher,f"/api/teacher/exam-models/versions/{written_model['version_id']}")["content"]["questions"][0]
assert snapshot["rubric"]["title"]=="Expresión escrita CI" and snapshot["points"]==5
wid=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Simulacro escrito CI"},201)["id"]
wpath=f"/api/teacher/convocations/{wid}"
call(teacher,wpath+"/exam-version","PUT",{"exam_version_id":written_model["version_id"]})
call(teacher,wpath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,wpath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+wpath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    passwords=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
assert len(passwords)==3
call(applicator,wpath+"/open","POST",{})
listenpath=wpath+"/listening/"
assert call(applicator,listenpath+"status")["items"][0]["remaining"]==2
call(applicator,listenpath+str(asset["id"])+"/content","POST",{},409)
call(anonymous,listenpath+"status",expected=401)
call(corrector,listenpath+"status",expected=403)
call(applicator,listenpath+"recover","POST",{"incident_id":2147483647,"play_id":2147483647},404)
# Advance the clock only in the CI database, not in production.
def ci_sql(sql):
    return subprocess.check_output(["docker","compose","exec","-T","db","psql","-U","ppdd","-d","ppdd","-v","ON_ERROR_STOP=1","-At","-c",sql],env={**os.environ,"POSTGRES_PASSWORD":"ci-only-ephemeral-password"},timeout=30).decode().strip()
ci_sql(f"UPDATE convocations SET opened_at=now()-interval '2 minutes' WHERE id={int(wid)}")
play_url=base+listenpath+str(asset["id"])+"/content"
with applicator.open(urllib.request.Request(play_url,method="POST"),timeout=15) as result:
    assert result.headers.get_content_type()=="audio/wav" and result.read().startswith(b"RIFF")
assert call(applicator,listenpath+"status")["items"][0]["remaining"]==1
call(applicator,listenpath+str(asset["id"])+"/content","POST",{},409)
play=call(applicator,listenpath+"recoverable")["plays"][0]
incident_audio=call(applicator,wpath+"/incidents","POST",{"position":None,"category":"audio"},201)["id"]
call(applicator,listenpath+"recover","POST",{"incident_id":incident_audio,"play_id":play["id"]},201)
assert call(applicator,listenpath+"status")["items"][0]["remaining"]==2
assert call(applicator,listenpath+"status")["items"][0]["wait_seconds"]>0
call(applicator,listenpath+"recover","POST",{"incident_id":incident_audio,"play_id":play["id"]},422)
ci_sql(f"UPDATE listening_plays SET next_allowed_at=now()-interval '1 second' WHERE id={int(play['id'])}")
with applicator.open(urllib.request.Request(play_url,method="POST"),timeout=15) as result:
    assert result.read().startswith(b"RIFF")
assert call(applicator,listenpath+"status")["items"][0]["remaining"]==1


call(corrector,wpath+"/correction/run","POST",{},409)
written=client()
written_login={"convocation":f"SIM-{wid}","username":f"SIM{wid}-01","password":passwords[0]}
call(written,"/api/student/login","POST",written_login)
wexam=call(written,"/api/student/exam")
assert wexam["stimulus"]==stimulus_snapshot
assert "media_ids" not in wexam["listening"]
call(written,"/api/student/listening/status",expected=404)
call(written,"/api/student/images/"+str(asset["id"])+"/content",expected=404)
call(anonymous,"/api/student/images/"+str(image_asset["id"])+"/content",expected=401)
with written.open(base+"/api/student/images/"+str(image_asset["id"])+"/content",timeout=15) as result:
    assert result.headers.get_content_type()=="image/png" and result.read().startswith(bytes.fromhex("89504e470d0a1a0a"))

assert len(wexam["questions"])==1
wq=wexam["questions"][0]
assert set(wq)=={"id","type","prompt","options"} and wq["type"]=="open_text"
qid2=wq["id"]
text_answer="Leer permite aprender palabras nuevas y conocer otras formas de vida."
call(written,"/api/student/answers/"+qid2,"PUT",{"choice":0},422)
call(written,"/api/student/answers/"+qid2,"PUT",{"text":"x"*8001},422)
call(written,"/api/student/answers/"+qid2,"PUT",{"text":text_answer,"review":True})
call(written,"/api/student/logout","POST",{})
call(written,"/api/student/login","POST",written_login)
assert call(written,"/api/student/exam")["answers"][qid2]["text"]==text_answer
assert call(applicator,wpath+"/supervision")["participants"][0]["answered"]==1
# Separate fixture preserves the absent-pupil assertions of the written test.
tid=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Incidencias colectivas CI"},201)["id"]
tpath=f"/api/teacher/convocations/{tid}"
call(teacher,tpath+"/exam-version","PUT",{"exam_version_id":written_model["version_id"]})
call(teacher,tpath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
req=urllib.request.Request(base+tpath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    tpw=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
call(teacher,tpath+"/timing","PUT",{"positions":[2],"custom_minutes":90})
call(applicator,tpath+"/open","POST",{})
pupils=[client(),client()]
logins=[{"convocation":f"SIM-{tid}","username":f"SIM{tid}-{p:02d}","password":tpw[p-1]} for p in (1,2)]
for pupil,login_data in zip(pupils,logins):
    call(pupil,"/api/student/login","POST",login_data)
call(pupils[0],"/api/student/answers/"+qid2,"PUT",{"text":text_answer})
timing_stats=call(applicator,tpath+"/supervision")["participants"]
assert timing_stats[1]["assigned_seconds"]==5400
for p in timing_stats[:2]:
    assert abs((iso_time(p["effective_deadline"])-iso_time(p["started_at"])).total_seconds()-p["assigned_seconds"])<1
assert iso_time(timing_stats[1]["started_at"])>iso_time(timing_stats[0]["started_at"])
# Restart actual services in the disposable integration environment.
saved_deadline=timing_stats[0]["effective_deadline"]
def restart_ci_service(service):
    subprocess.run(["docker","compose","-f","compose.yml","-f","compose.https.yml","restart",service],check=True,timeout=60,env={**os.environ,"POSTGRES_PASSWORD":"ci-only-ephemeral-password"})
    for _ in range(60):
        try:
            if call(anonymous,"/api/health")["database"]=="postgresql":return
        except (OSError,AssertionError,ValueError):
            pass
        time.sleep(1)
    raise AssertionError("Service did not recover: "+service)
for service in ("backend","db"):
    restart_ci_service(service)
    call(pupils[0],"/api/student/login","POST",logins[0])
    assert call(pupils[0],"/api/student/exam")["answers"][qid2]["text"]==text_answer
    assert call(applicator,tpath+"/supervision")["participants"][0]["effective_deadline"]==saved_deadline

call(applicator,tpath+"/participants/pause-batch","POST",{"positions":[1,1],"reason":"connection"},422)
call(applicator,tpath+"/participants/pause-batch","POST",{"positions":[1,999999],"reason":"connection"},404)
assert call(applicator,tpath+"/supervision")["participants"][0]["paused_at"] is None
# VT05: distinguish missing recent communication from suspension or expiry.
ci_sql(f"UPDATE participants SET last_seen=clock_timestamp()-interval '45 seconds' WHERE convocation_id={tid} AND position=2")
offline=call(applicator,tpath+"/supervision")["participants"][1]
assert offline["started"] and not offline["recent_activity"] and not offline["submitted"]
assert offline["paused_at"] is None and offline["resume_remaining_seconds"] is None
call(pupils[1],"/api/student/heartbeat","POST",{})
online=call(applicator,tpath+"/supervision")["participants"][1]
assert online["recent_activity"] and online["effective_deadline"]==offline["effective_deadline"]
# Deterministic evidence of a communication gap in the disposable database.
ci_sql(f"UPDATE participants SET last_seen=clock_timestamp()-interval '10 seconds' WHERE convocation_id={tid} AND position=2")
batch=call(applicator,tpath+"/participants/pause-batch","POST",{"positions":[1,2],"reason":"connection"})["participants"]
assert len(batch)==2 and batch[0]["paused_at"]==batch[1]["paused_at"]
for pupil in pupils:
    call(pupil,"/api/student/exam",expected=401)
entries=[{"position":p["position"],"interruption_id":p["interruption_id"],"compensation_seconds":0} for p in batch]
call(applicator,tpath+"/participants/resume-batch","POST",{"entries":[entries[0],{**entries[1],"compensation_seconds":14400}]},422)
assert all(p["paused_at"] for p in call(applicator,tpath+"/supervision")["participants"][:2])
entries[1]["compensation_seconds"]=5
call(applicator,tpath+"/participants/resume-batch","POST",{"entries":entries})
call(applicator,tpath+"/participants/resume-batch","POST",{"entries":entries},409)
stats=call(applicator,tpath+"/supervision")
assert stats["participants"][1]["resume_remaining_seconds"]==batch[1]["remaining_seconds"]+5
restart_ci_service("backend")
persisted=call(applicator,tpath+"/supervision")
for index,entry in enumerate(entries):
    assert persisted["participants"][index]["resume_remaining_seconds"]==batch[index]["remaining_seconds"]+entry["compensation_seconds"]
assert any(i["id"]==entries[1]["interruption_id"] and i["compensated_seconds"]==5 for i in persisted["interruptions"])

for pupil,login_data in zip(pupils,logins):
    call(pupil,"/api/student/login","POST",login_data)
assert call(pupils[0],"/api/student/exam")["answers"][qid2]["text"]==text_answer
call(pupils[1],"/api/student/submit","POST",{})
recovery={"reason":"computer","justification":"Fallo del equipo comprobado en CI","recovery_seconds":10}
call(applicator,tpath+"/participants/2/recover-expired","POST",recovery,409)
ci_sql(f"UPDATE participants SET effective_deadline=clock_timestamp()-interval '1 second',last_seen=clock_timestamp()-interval '120 seconds',started_at=LEAST(started_at,clock_timestamp()-interval '180 seconds') WHERE convocation_id={tid} AND position=1")
# Keep the admission open until the incident has been resolved.
for _ in range(20):
    stats=call(applicator,tpath+"/supervision")
    if stats["participants"][0]["finish_reason"]=="timeout":break
    time.sleep(1)
assert stats["participants"][0]["finish_reason"]=="timeout"
call(applicator,tpath+"/participants/1/recover-expired","POST",{**recovery,"recovery_seconds":14400},422)
# Last saved answer can be more recent than simulated last_seen. Age both in CI.
ci_sql(f"UPDATE student_answers SET updated_at=clock_timestamp()-interval '120 seconds' WHERE convocation_id={tid} AND position=1")
# Regression for varchar(100) audit truncation: retain a full 500-character explanation.
recovery["justification"]=("Incidencia técnica acreditada por el aplicador. "*20)[:500]
recovered=call(applicator,tpath+"/participants/1/recover-expired","POST",recovery)
assert recovered["remaining_seconds"]==10
history=call(applicator,tpath+"/supervision")["interruptions"]
event=next(i for i in history if i["id"]==recovered["interruption_id"])
assert event["justification"]==recovery["justification"].strip()
assert len(event["justification"])>100
call(applicator,tpath+"/participants/1/recover-expired","POST",recovery,409)
call(applicator,tpath+"/participants/1/resume","POST",{"interruption_id":recovered["interruption_id"],"compensation_seconds":1},422)
call(applicator,tpath+"/participants/1/resume","POST",{"interruption_id":recovered["interruption_id"],"compensation_seconds":0})
call(pupils[0],"/api/student/login","POST",logins[0])
assert call(pupils[0],"/api/student/exam")["answers"][qid2]["text"]==text_answer
call(pupils[0],"/api/student/submit","POST",{})
# Effective late admission, isolated from the correction fixture with an absent pupil.
late_student=client()
late_login={"convocation":f"SIM-{tid}","username":f"SIM{tid}-03","password":tpw[2]}
late_endpoint=tpath+"/participants/3/late-admission"
call(applicator,tpath+"/participants/3/attendance","PUT",{"absent":True})
assert call(applicator,tpath+"/supervision")["participants"][2]["absent"]
call(late_student,"/api/student/login","POST",late_login,409)
call(applicator,tpath+"/participants/3/attendance","PUT",{"absent":False})
call(applicator,tpath+"/admission/close","POST",{})
call(late_student,"/api/student/login","POST",late_login,401)
reason={"justification":"Acceso tardío efectivo comprobado en integración CI"}
call(anonymous,late_endpoint,"POST",reason,401)
permission=call(applicator,late_endpoint,"POST",reason,201)
snapshot=call(applicator,tpath+"/supervision")
assert snapshot["participants"][2]["started_at"] is None
record=next(a for a in snapshot["late_admissions"] if a["id"]==permission["id"])
assert record["consumed_at"] is None and record["revoked_at"] is None
assert record["justification"]==reason["justification"]
call(late_student,"/api/student/login","POST",late_login)
snapshot=call(applicator,tpath+"/supervision")
late_attempt=snapshot["participants"][2]
assert late_attempt["started_at"] and not late_attempt["absent"]
assert abs((iso_time(late_attempt["effective_deadline"])-iso_time(late_attempt["started_at"])).total_seconds()-late_attempt["assigned_seconds"])<1
record=next(a for a in snapshot["late_admissions"] if a["id"]==permission["id"])
assert record["consumed_at"] and not record["revoked_at"]
assert iso_time(record["consumed_at"])==iso_time(late_attempt["started_at"])
call(applicator,late_endpoint,"DELETE",expected=409)
call(applicator,late_endpoint,"POST",reason,409)
call(applicator,tpath+"/participants/3/attendance","PUT",{"absent":True},409)
call(applicator,tpath+"/close","POST",{},409)
call(late_student,"/api/student/answers/"+qid2,"PUT",{"text":"Respuesta del acceso tardío CI"})
call(late_student,"/api/student/logout","POST",{})
call(late_student,"/api/student/login","POST",late_login)
snapshot=call(applicator,tpath+"/supervision")
assert snapshot["participants"][2]["effective_deadline"]==late_attempt["effective_deadline"]
assert snapshot["participants"][2]["started_at"]==late_attempt["started_at"]
assert call(late_student,"/api/student/exam")["answers"][qid2]["text"]=="Respuesta del acceso tardío CI"
call(late_student,"/api/student/submit","POST",{})
call(applicator,tpath+"/close","POST",{})
# Closed application: scoped audit and aggregate PDF.
call(anonymous,tpath+"/application-history",expected=401)
call(anonymous,tpath+"/application-summary.pdf",expected=401)
audit_data=call(applicator,tpath+"/application-history")
assert any(h["position"]==2 and h["new_seconds"]==5400 for h in audit_data["time_changes"])
with applicator.open(base+tpath+"/application-summary.pdf",timeout=30) as result:
    assert result.headers.get_content_type()=="application/pdf"
    assert result.headers.get("Cache-Control")=="no-store"
    application_pdf=result.read()
assert application_pdf.startswith(b"%PDF")
from pypdf import PdfReader as ApplicationPdfReader
from io import BytesIO as ApplicationBytesIO
application_text=" ".join(page.extract_text() for page in ApplicationPdfReader(ApplicationBytesIO(application_pdf)).pages)
assert "Acta final de aplicación" in application_text and "Documento interno no oficial" in application_text

# Capacity and concurrent authenticated traffic in independent CI fixtures.
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from statistics import median
for count in (30,33,35):
    group_body={"year_id":year,"name":f"2 ESO CARGA {count}","capacity":count}
    if count>33:
        call(admin,"/api/admin/institution/groups","POST",group_body,422)
        group_body["capacity_reason"]="singularity"
    load_group=call(admin,"/api/admin/institution/groups","POST",group_body,201)["id"]
    lid=call(teacher,"/api/teacher/convocations","POST",{**payload,"group_id":load_group,"title":f"Carga CI {count}"},201)["id"]
    lpath=f"/api/teacher/convocations/{lid}"
    call(teacher,lpath+"/exam-version","PUT",{"exam_version_id":written_model["version_id"]})
    call(teacher,lpath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
    request=urllib.request.Request(base+lpath+"/credentials",data=json.dumps({"count":count}).encode(),method="POST",headers={"Content-Type":"application/json"})
    with teacher.open(request,timeout=60) as result:
        cards="\n".join(page.extract_text() for page in PdfReader(BytesIO(result.read())).pages)
    keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)",cards)
    assert len(keys)==count and len(set(keys))==count
    call(applicator,lpath+"/open","POST",{})
    def load_pupil(pos):
        pupil=client()
        start=perf_counter()
        call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{lid}","username":f"SIM{lid}-{pos:02d}","password":keys[pos-1]})
        login_elapsed=perf_counter()-start
        start=perf_counter()
        call(pupil,"/api/student/answers/"+qid2,"PUT",{"text":f"Respuesta CI {pos}"})
        save_elapsed=perf_counter()-start
        call(pupil,"/api/student/heartbeat","POST",{})
        assert call(pupil,"/api/student/exam")["answers"][qid2]["text"]==f"Respuesta CI {pos}"
        return pupil,login_elapsed,save_elapsed
    with ThreadPoolExecutor(max_workers=count) as pool:
        results=list(pool.map(load_pupil,range(1,count+1)))
    snapshot=call(applicator,lpath+"/supervision")
    assert len(snapshot["participants"])==count
    assert all(p["started"] and p["answered"]==1 and not p["submitted"] for p in snapshot["participants"])
    print(f"LOAD CI n={count}: login median={median(r[1] for r in results):.3f}s max={max(r[1] for r in results):.3f}s; save median={median(r[2] for r in results):.3f}s max={max(r[2] for r in results):.3f}s",flush=True)
    for pupil,_,_ in results:
        call(pupil,"/api/student/submit","POST",{})
    call(applicator,lpath+"/close","POST",{})

# Concurrent classrooms: separate credentials and answers, with bounded client workers.
# This is a short burst test, not a sustained examination benchmark.
for classroom_count in (2,4,6,10):
    fixtures=[]
    for classroom in range(classroom_count):
        g=call(admin,"/api/admin/institution/groups","POST",{"year_id":year,"name":f"2 ESO MULTI {classroom_count}-{classroom+1}","capacity":30},201)["id"]
        multi_id=call(teacher,"/api/teacher/convocations","POST",{**payload,"group_id":g,"title":f"Carga multicurso CI {classroom_count}-{classroom+1}"},201)["id"]
        multi_path=f"/api/teacher/convocations/{multi_id}"
        call(teacher,multi_path+"/exam-version","PUT",{"exam_version_id":written_model["version_id"]})
        call(teacher,multi_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
        req=urllib.request.Request(base+multi_path+"/credentials",data=b'{"count":30}',method="POST",headers={"Content-Type":"application/json"})
        with teacher.open(req,timeout=60) as result:
            multi_keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(page.extract_text() for page in PdfReader(BytesIO(result.read())).pages))
        assert len(multi_keys)==30 and len(set(multi_keys))==30
        fixtures.append((multi_id,multi_path,multi_keys))
    for _,path,_ in fixtures:
        call(applicator,path+"/open","POST",{})
    # Interleave classrooms so each burst actually spans different convocations.
    tasks=[(mid,pos,keys[pos-1]) for pos in range(1,31) for mid,_,keys in fixtures]
    def multi_pupil(task):
        mid,pos,key=task
        pupil=client()
        start=perf_counter()
        call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{mid}","username":f"SIM{mid}-{pos:02d}","password":key})
        login_elapsed=perf_counter()-start
        return (mid,pos,pupil,login_elapsed)
    start=perf_counter()
    # Bound simultaneous requests to avoid exceeding default PostgreSQL connections.
    workers=min(60,len(tasks))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        active=list(pool.map(multi_pupil,tasks))
        def multi_save(entry):
            mid,pos,pupil,_=entry
            value=f"CI multicurso {mid}-{pos}"
            start_save=perf_counter()
            call(pupil,"/api/student/answers/"+qid2,"PUT",{"text":value})
            elapsed=perf_counter()-start_save
            call(pupil,"/api/student/heartbeat","POST",{})
            assert call(pupil,"/api/student/exam")["answers"][qid2]["text"]==value
            return elapsed
        saves=list(pool.map(multi_save,active))
    elapsed=perf_counter()-start
    # Accelerated sustained-load scenario on the largest existing fixture.
    # 20 total answer/heartbeat cycles per participant (including the first).
    # Bounded parallelism, no production data, no artificial deadline changes.
    if classroom_count==10 and os.environ.get("CI_STUDENT_BROWSER")=="1":
        sustained_start=perf_counter()
        all_save_times=list(saves)
        heartbeat_times=[]
        read_times=[]
        for cycle in range(2,21):
            def sustained_write(entry):
                mid,pos,pupil,_=entry
                value=f"CI sostenida {mid}-{pos}-{cycle}"
                t=perf_counter()
                call(pupil,"/api/student/answers/"+qid2,"PUT",{"text":value})
                save_time=perf_counter()-t
                t=perf_counter()
                heartbeat=call(pupil,"/api/student/heartbeat","POST",{})
                heartbeat_time=perf_counter()-t
                assert heartbeat["expires_at"] and heartbeat["server_now"]
                t=perf_counter()
                observed=call(pupil,"/api/student/exam")
                read_time=perf_counter()-t
                assert observed["answers"][qid2]["text"]==value
                assert not observed["submitted"]
                return save_time,heartbeat_time,read_time
            with ThreadPoolExecutor(max_workers=workers) as pool:
                # A separate staff client for polling, never share a cookie
                # jar concurrently with another thread.
                pending=[pool.submit(sustained_write,entry) for entry in active]
                for _,staff_path,_ in fixtures:
                    observed=call(applicator,staff_path+"/supervision")
                    assert len(observed["participants"])==30
                    assert all(p["started"] and p["answered"]==1 and not p["submitted"] for p in observed["participants"])
                for future in pending:
                    sustained_save_time,sustained_heartbeat_time,sustained_read_time=future.result()
                    all_save_times.append(sustained_save_time)
                    heartbeat_times.append(sustained_heartbeat_time)
                    read_times.append(sustained_read_time)
            print(f"SUSTAINED CI cycle={cycle}/20 students={len(active)}",flush=True)
            if cycle<20:
                time.sleep(2)
        assert len(all_save_times)==6000
        assert len(heartbeat_times)==len(read_times)==5700
        def latency_summary(values):
            ordered=sorted(values)
            return {"count":len(ordered),"median_ms":round(median(ordered)*1000,1),"p95_ms":round(ordered[(95*len(ordered)+99)//100-1]*1000,1),"max_ms":round(ordered[-1]*1000,1)}
        print("SUSTAINED CI metrics:",json.dumps({"students":300,"classrooms":10,"workers":workers,"cycles":20,"elapsed_seconds":round(perf_counter()-sustained_start,2),"saves":latency_summary(all_save_times),"additional_heartbeats":latency_summary(heartbeat_times),"additional_reads":latency_summary(read_times),"errors":0}),flush=True)
    for _,path,_ in fixtures:
        snapshot=call(applicator,path+"/supervision")
        assert len(snapshot["participants"])==30
        assert all(p["started"] and p["answered"]==1 and not p["submitted"] for p in snapshot["participants"])
    print(f"MULTI LOAD CI classrooms={classroom_count} n={len(active)} workers={workers} elapsed={elapsed:.3f}s login median={median(e[3] for e in active):.3f}s max={max(e[3] for e in active):.3f}s save median={median(saves):.3f}s max={max(saves):.3f}s",flush=True)
    if classroom_count==6:
        # Keep the other scenarios simultaneous. Here every room has both
        # submitted and active participants during the first two waves.
        submission_times=[]
        for wave in range(3):
            def staggered(entry):
                mid,pos,pupil,_=entry
                cohort=(pos-1)%3
                if cohort<wave:return None
                if cohort>wave:
                    call(pupil,"/api/student/heartbeat","POST",{})
                    return None
                started=perf_counter()
                assert call(pupil,"/api/student/submit","POST",{})["submitted"]
                duration=perf_counter()-started
                if pos<=3:
                    assert call(pupil,"/api/student/submit","POST",{})["submitted"]
                    call(pupil,"/api/student/answers/"+qid2,"PUT",{"text":"Tardía"},409)
                return duration
            with ThreadPoolExecutor(max_workers=workers) as pool:
                submission_times.extend(t for t in pool.map(staggered,active) if t is not None)
                def reconcile(entry):
                    mid,pos,pupil,_=entry
                    state=call(pupil,"/api/student/exam")
                    assert state["submitted"]==((pos-1)%3<=wave)
                    assert state["answers"][qid2]["text"]==f"CI multicurso {mid}-{pos}"
                list(pool.map(reconcile,active))
            for _,path,_ in fixtures:
                observed=call(applicator,path+"/supervision")["participants"]
                assert len(observed)==30 and sum(bool(p["submitted"]) for p in observed)==10*(wave+1)
        assert len(submission_times)==180
        print("Staggered submission and isolation passed",json.dumps({
            "classrooms":6,"waves":3,"participants":180,"reads":540,
            "median_ms":round(median(submission_times)*1000,1),
            "p95_ms":round(sorted(submission_times)[170]*1000,1),
            "max_ms":round(max(submission_times)*1000,1)}),flush=True)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(lambda entry:call(entry[2],"/api/student/submit","POST",{}),active))
    for _,path,_ in fixtures:
        assert all(p["submitted"] for p in call(applicator,path+"/supervision")["participants"])
        call(applicator,path+"/close","POST",{})

call(written,"/api/student/submit","POST",{})
call(written,"/api/student/images/"+str(image_asset["id"])+"/content",expected=404)
call(written,"/api/student/answers/"+qid2,"PUT",{"text":"Cambio posterior"},409)
blank=client()
call(blank,"/api/student/login","POST",{"convocation":f"SIM-{wid}","username":f"SIM{wid}-02","password":passwords[1]})
call(blank,"/api/student/answers/"+qid2,"PUT",{"text":"   "})
call(blank,"/api/student/submit","POST",{})
call(applicator,wpath+"/close","POST",{})
call(corrector,wpath+"/correction/run","POST",{})
# Task distribution and validation permissions on the existing written fixture.
task_other=client()
task_other_account=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_task_other","email":"task-other@example.invalid","roles":["manager"]},201)
task_other_password=secrets.token_urlsafe(24)
call(task_other,"/api/teacher/activate","POST",{"code":task_other_account["activation_code"],"password":task_other_password})
call(task_other,"/api/teacher/login","POST",{"idea_id":"ci_task_other","password":task_other_password})
task_path=wpath+"/correctors/tasks"
validation_path=wpath+"/correction-validation"
validation_body={"note":"Validación sintética de integración CI","acknowledge_discrepancies":True}
call(anonymous,task_path,expected=401)
call(corrector,task_path,"PUT",{"mode":"participant"},403)
call(task_other,task_path,"PUT",{"mode":"participant"},404)
assert call(teacher,task_path,"PUT",{"mode":"participant"})["assigned_count"]==1
allocated=call(corrector,task_path)
assert allocated["tasks"]==[{"position":1,"kind":"individual","item_id":qid2,"teacher_id":cor["id"]}]
call(teacher,validation_path,"PUT",validation_body,409)
call(corrector,validation_path,"PUT",validation_body,403)
call(task_other,validation_path,"PUT",validation_body,404)
rows=call(corrector,wpath+"/correction")["participants"]
assert rows[0]["items"][0]["status"]=="pending" and rows[0]["score"] is None
assert rows[1]["items"][0]["status"]=="omitted" and rows[1]["score"]==0
assert not rows[2]["submitted"] and rows[2]["score"] is None
detail_path=wpath+"/correction/1/"+qid2
call(anonymous,detail_path,expected=401)
call(applicator,detail_path,expected=403)
detail=call(corrector,detail_path)
assert detail["answer"]==text_answer and detail["rubric"]["title"]=="Expresión escrita CI"
assert detail["revision"]==0 and detail["levels"] is None
call(corrector,detail_path,"PUT",{"levels":[99,1],"expected_revision":0},422)
call(corrector,detail_path,"PUT",{"levels":[1],"expected_revision":0},422)
partial=call(corrector,detail_path,"PUT",{"levels":[1,1],"expected_revision":0})
assert partial["score"]==3.5 and partial["max_score"]==5 and partial["revision"]==1
call(corrector,detail_path,"PUT",{"levels":[2,1],"expected_revision":0},409)
rows=call(corrector,wpath+"/correction")["participants"]
assert rows[0]["score"]==3.5 and rows[0]["items"][0]["status"]=="partial"
assert call(corrector,detail_path)["levels"]==[1,1]
assert call(corrector,wpath+"/correction/run","POST",{})["already_exists"]
assert call(corrector,detail_path)["revision"]==1
call(corrector,wpath+"/correction/2/"+qid2,expected=404)
call(corrector,detail_path,"PUT",{"levels":[2,1],"expected_revision":1})
assert call(corrector,wpath+"/correction")["participants"][0]["score"]==5
assert not call(corrector,task_path)["tasks"]
history_path=wpath+"/correction-history"
call(anonymous,history_path,expected=401)
call(task_other,history_path,expected=404)
history_rows=call(corrector,history_path)["revisions"]
assert len(history_rows)==2 and history_rows[0]["revision"]==2
assert history_rows[0]["previous_score"]==3.5 and history_rows[0]["new_score"]==5
assert history_rows[0]["previous_levels"]==[1,1] and history_rows[0]["new_levels"]==[2,1]
assert not history_rows[0]["discrepancy"]
assert call(teacher,validation_path,"PUT",validation_body)["validated"]
assert call(corrector,wpath+"/correction")["validation"]["validated"]
call(corrector,detail_path,"PUT",{"levels":[1,1],"expected_revision":2},409)
call(corrector,validation_path+"/reopen","POST",validation_body,403)
assert not call(teacher,validation_path+"/reopen","POST",validation_body)["validated"]
assert call(corrector,detail_path)["revision"]==2
assert call(teacher,task_path,"PUT",{"mode":"shared"})["assigned_count"]==0
print("Task distribution, correction history, validation and reopening integration passed",flush=True)
call(teacher,wpath+"/correctors","PUT",{"teacher_ids":[]})
call(corrector,detail_path,expected=404)
# Composite assessment: verify version snapshots, custom points, weighting and normalization.
open_bank=call(teacher,bankpath,"POST",{"subject_id":subject,"title":"Respuesta ponderada CI","prompt":"Explica dos ventajas de la lectura.","type":"open_text","rubric_version_id":rb["version_id"]},201)
closed_coding={"correct":"1","incorrect":"0","omitted":"9","reference":"Guía sintética CI"}
closed_coded=call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"title":"Codificación cerrada CI","response_coding":closed_coding},201)
closed_vid=closed_coded["version_id"]
for invalid in ({**closed_coding,"correct":"0"},{**closed_coding,"omitted":" "},{**closed_coding,"partial":"9"}):
    call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"response_coding":invalid},422)
# Add a teacher-only reference through the normal revision API.
open_revision=call(teacher,bankpath+f"/{open_bank['id']}/versions","POST",{"title":"Respuesta ponderada CI","prompt":"Explica dos ventajas de la lectura.","type":"open_text","rubric_version_id":rb["version_id"],"expected_version":1,"revised_reference_answer":"CI_PRIVATE_REFERENCE_7391","response_coding":{"correct":"2","incorrect":"0","omitted":"9","partial":"1"}},201)
open_vid=open_revision["version_id"]
composite_path="/api/teacher/exam-models/composite"
units=[{"title":"Comprensión","question_version_ids":[closed_vid],"weight":"25","points_override":{str(closed_vid):"2"}},{"title":"Expresión","question_version_ids":[open_vid],"weight":"75","points_override":{str(open_vid):"10"}}]
composite_body={"subject_id":subject,"code":"CI-WEIGHTED","title":"Prueba ponderada CI","units":units,"result_scale":500}
call(anonymous,composite_path,"POST",composite_body,401)
call(teacher,composite_path,"POST",{**composite_body,"units":[{**units[0],"weight":"20"},units[1]]},422)
call(teacher,composite_path,"POST",{**composite_body,"units":[{**units[0],"weight":None},units[1]]},422)
call(teacher,composite_path,"POST",{**composite_body,"units":[{**units[0],"points_override":{str(closed_vid):"0"}},units[1]]},422)
call(teacher,composite_path,"POST",{**composite_body,"units":[{**units[0],"points_override":{str(closed_vid):"1.001"}},units[1]]},422)
call(teacher,composite_path,"POST",{**composite_body,"result_scale":42},422)
composite=call(teacher,composite_path,"POST",composite_body,201)
assert composite["unit_count"]==2 and composite["question_count"]==2
comp_snapshot=call(teacher,f"/api/teacher/exam-models/versions/{composite['version_id']}")["content"]
assert [q["points"] for q in comp_snapshot["questions"]]==[2,10]
assert comp_snapshot["questions"][0]["response_coding"]["correct"]=="1"
assert comp_snapshot["questions"][1]["response_coding"]["correct"]=="2"
call(teacher,bankpath+f"/{closed_coded['id']}/versions","POST",{**bankq,"expected_version":1,"response_coding":{**closed_coding,"correct":"NEW"}},201)
assert comp_snapshot["questions"][1]["reference_answer"]=="CI_PRIVATE_REFERENCE_7391"
assert [q["original_points"] for q in comp_snapshot["questions"]]==[1,5]
assert [u["weight"] for u in comp_snapshot["units"]]==[25,75]
assert comp_snapshot["result_scale"]==500
pcid=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Simulacro ponderado CI"},201)["id"]
ppath=f"/api/teacher/convocations/{pcid}"
call(teacher,ppath+"/exam-version","PUT",{"exam_version_id":composite["version_id"]})
call(teacher,ppath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,ppath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+ppath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    ppw=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
call(applicator,ppath+"/open","POST",{})
for pos in (1,2):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{pcid}","username":f"SIM{pcid}-{pos:02d}","password":ppw[pos-1]})
    px=call(pupil,"/api/student/exam")
    assert len(px["units"])==2 and len(px["questions"])==2
    assert "CI_PRIVATE_REFERENCE_7391" not in json.dumps(px)
    assert all("response_coding" not in q for q in px["questions"])
    assert all("reference_answer" not in q and "previous_reference_answer" not in q and "ai_generation" not in q for q in px["questions"])
    call(pupil,"/api/teacher/ai/configuration",expected=401)
    call(pupil,bankpath+f"/{open_bank['id']}/versions",expected=401)
    assert all("weight" not in u for u in px["units"])
    assert all("points" not in q and "correct_index" not in q and "rubric" not in q for q in px["questions"])
    if pos==1:
        call(pupil,"/api/student/answers/q1","PUT",{"choice":0})
        call(pupil,"/api/student/answers/q2","PUT",{"text":text_answer})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,ppath+"/close","POST",{})
call(corrector,ppath+"/correction/run","POST",{})
pr=call(corrector,ppath+"/correction")
assert pr["weighted"] and pr["result_scale"]==500
assert pr["participants"][0]["score"] is None and pr["participants"][0]["normalized_score"] is None
assert pr["participants"][1]["score"]==0 and pr["participants"][1]["normalized_score"]==0
assert pr["participants"][2]["normalized_score"] is None
assert {i["question_id"]:i["response_code"] for i in pr["participants"][0]["items"]}=={"q1":"1","q2":None}
assert all(i["response_code"]=="9" for i in pr["participants"][1]["items"])
assert not any(i["response_code_missing"] for p in pr["participants"] for i in p["items"])
pdetail=ppath+"/correction/1/q2"
assert call(corrector,pdetail)["max_score"]==10
assert call(corrector,pdetail,"PUT",{"levels":[1,1],"expected_revision":0})["score"]==7
pr=call(corrector,ppath+"/correction")["participants"][0]
assert pr["score"]==9 and pr["max_score"]==12
assert [x["response_code"] for x in next(i for i in pr["items"] if i["question_id"]=="q2")["criterion_codes"]]==["C1","C1"]
assert {i["question_id"]:i["response_code"] for i in pr["items"]}=={"q1":"1","q2":"1"}
assert pr["weighted_score"]==77.5 and pr["normalized_score"]==387.5
assert [u["weighted_points"] for u in pr["unit_results"]]==[25,52.5]
call(corrector,pdetail,"PUT",{"levels":[2,1],"expected_revision":1})
pr=call(corrector,ppath+"/correction")["participants"][0]
assert pr["score"]==12 and pr["weighted_score"]==100 and pr["normalized_score"]==500
assert [x["response_code"] for x in next(i for i in pr["items"] if i["question_id"]=="q2")["criterion_codes"]]==["C2","C1"]
assert {i["question_id"]:i["response_code"] for i in pr["items"]}=={"q1":"1","q2":"2"}
print("Item-specific response codes, manual revision and historical isolation passed",flush=True)
# Option images: independent synthetic asset, mixed text/image choices and shape checks.
option_png=subprocess.check_output(["docker","compose","exec","-T","backend","python","-c","from PIL import Image; import sys; Image.new('RGB',(16,16),'blue').save(sys.stdout.buffer,format='PNG')"],timeout=30)
option_asset=call(teacher,media_path,"POST",{**media_body,"title":"Alternativa azul CI","description":"Cuadrado azul","transcript":"","data_base64":base64.b64encode(option_png).decode()},201)
option_question={"subject_id":subject,"title":"Alternativas gráficas CI","prompt":"Seleccione una figura","type":"single_choice","options":["A","B"],"correct_index":1,"points":"4"}
for invalid_images in ([option_asset["id"]],[option_asset["id"],option_asset["id"]],[None,None],[asset["id"],None],[0,None]):
    call(teacher,bankpath,"POST",{**option_question,"option_image_ids":invalid_images},422)
# All newly implemented objective question types: actual API and PostgreSQL round trip.
fixtures=[
    ({"type":"single_choice","options":["A","B"],"correct_index":1,"option_image_ids":[option_asset["id"],image_asset["id"]]},{"choice":1},{"choice":2},4),
    ({"type":"multiple_choice","options":["A","B","C"],"correct_indices":[0,2],"option_image_ids":[None,option_asset["id"],image_asset["id"]]},{"choices":[0,2]},{"choices":[0,0]},4),
    ({"type":"multiple_choice","options":["A","B","C"],"correct_indices":[0,2],"scoring":"partial"},{"choices":[0]},{"choices":[0,0]},2),
    ({"type":"true_false","correct_index":1},{"choice":1},{"choice":2},4),
    ({"type":"matching","left_items":["Uno","Dos"],"options":["Deux","Un"],"correct_indices":[1,0],"scoring":"partial"},{"choices":[1,-1]},{"choices":[1,1]},2),
    ({"type":"ordering","options":["Segundo","Primero"],"correct_indices":[1,0]},{"choices":[1,0]},{"choices":[0,2]},4),
    ({"type":"cloze","prompt":"Je suis ___ et tu es ___.","gaps":[["ici"],["là","la"]],"scoring":"partial"},{"gaps":["ICI","ailleurs"]},{"gaps":["ici"]},2),
    ({"type":"numeric","numeric_value":"2.5","numeric_tolerance":"0.1"},{"text":"2,6"},{"text":"NaN"},4),
    ({"type":"hotspot","image_id":image_asset["id"],"zones":[{"label":"A","x":0,"y":0,"width":40,"height":40},{"label":"B","x":50,"y":50,"width":40,"height":40}],"correct_index":1},{"choice":1},{"choice":2},4),
    ({"type":"table_fill","table_headers":["A","B"],"table_rows":[[{"answers":["Paris"]},{"numeric_value":"2.5","tolerance":"0.1"}]],"scoring":"partial"},{"gaps":["paris","3"]},{"gaps":["Paris","NaN"]},2),
]
versions=[]
for i,(spec,valid,invalid,score) in enumerate(fixtures):
    question={"subject_id":subject,"title":f"Actividad objetiva CI {i}","prompt":"Responde a la actividad.","points":"4",**spec}
    versions.append(call(teacher,bankpath,"POST",question,201)["version_id"])
model=call(teacher,composite_path,"POST",{"subject_id":subject,"code":"CI-OBJECTIVE","title":"Tipos objetivos CI","units":[{"title":"Actividades","question_version_ids":versions}],"result_scale":100},201)
ocid=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Simulacro objetivo CI"},201)["id"]
opath=f"/api/teacher/convocations/{ocid}"
call(teacher,opath+"/exam-version","PUT",{"exam_version_id":model["version_id"]})
call(teacher,opath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,opath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+opath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    opw=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
call(applicator,opath+"/open","POST",{})
objective=client()
ologin={"convocation":f"SIM-{ocid}","username":f"SIM{ocid}-01","password":opw[0]}
call(objective,"/api/student/login","POST",ologin)
# Check structural fields recursively, including nested answer option metadata.
def assert_public_exam_fields(value):
    private_fields={"correct_index","correct_indices","numeric_value","numeric_tolerance","accepted_answers","short_text_policy","rubric","grouped_rubrics","selection_score_rules","scoring","points","provenance","released_source"}
    if isinstance(value,dict):
        assert not (private_fields & value.keys()),"Private assessment field in student payload"
        for child in value.values():
            assert_public_exam_fields(child)
    elif isinstance(value,list):
        for child in value:
            assert_public_exam_fields(child)

ox=call(objective,"/api/student/exam")
assert_public_exam_fields(ox)
assert len(ox["questions"])==len(fixtures)
for q,(spec,valid,invalid,score) in zip(ox["questions"],fixtures):
    assert q["type"]==spec["type"]
    assert not ({"correct_index","correct_indices","numeric_value","numeric_tolerance","gaps","scoring","points","rubric"} & set(q))
    if q["type"]=="table_fill":
        assert all(set(c)=={"text","editable","numeric"} for r in q["table_rows"] for c in r)
    if spec.get("option_image_ids"):
        assert [i["id"] if i else None for i in q["option_images"]]==spec["option_image_ids"]
        assert all(i is None or set(i)=={"id","alt"} for i in q["option_images"])
        for i in q["option_images"]:
            if i:
                with objective.open(base+"/api/student/images/"+str(i["id"])+"/content",timeout=15) as result:
                    assert result.headers.get_content_type()=="image/png"
                    assert result.headers["Cache-Control"]=="no-store"
                    assert result.read().startswith(bytes.fromhex("89504e470d0a1a0a"))
        call(anonymous,"/api/student/images/"+str(option_asset["id"])+"/content",expected=401)
        call(objective,"/api/student/images/"+str(asset["id"])+"/content",expected=404)
    if q["type"]=="hotspot":
        with objective.open(base+"/api/student/images/"+str(q["image_id"])+"/content",timeout=15) as result:
            assert result.headers.get_content_type()=="image/png"
    answerpath="/api/student/answers/"+q["id"]
    call(objective,answerpath,"PUT",invalid,422)
    call(objective,answerpath,"PUT",{**valid,"review":True})
call(objective,"/api/student/logout","POST",{})
call(objective,"/api/student/login","POST",ologin)
ox2=call(objective,"/api/student/exam")
assert_public_exam_fields(ox2)
for q,(_,valid,_,_) in zip(ox2["questions"],fixtures):
    saved=ox2["answers"][q["id"]]
    assert saved["review"]
    for k,v in valid.items():assert saved[k]==v,(q["type"],saved,k,v)
assert call(applicator,opath+"/supervision")["participants"][0]["answered"]==len(fixtures)
call(objective,"/api/student/submit","POST",{})
call(objective,"/api/student/images/"+str(option_asset["id"])+"/content",expected=404)
call(applicator,opath+"/close","POST",{})
call(corrector,opath+"/correction/run","POST",{})
ores=call(corrector,opath+"/correction")["participants"][0]
assert ores["score"]==sum(f[3] for f in fixtures)
assert ores["max_score"]==4*len(fixtures)
assert ores["normalized_score"]==80
assert {i["question_id"]:i["score"] for i in ores["items"]}=={q["id"]:f[3] for q,f in zip(ox2["questions"],fixtures)}
# Unit listening isolation, authorized MP3 and offline package exports.
from zipfile import ZipFile
lp={"mode":"collective","repetitions":2,"reading_seconds":0,"pause_seconds":30,"media_ids":[asset["id"]]}
mu=[{"title":"Escucha uno","question_version_ids":[versions[0]],"listening":lp,"image_ids":[image_asset["id"]],"tables":resources["tables"]},{"title":"Escucha dos","question_version_ids":[versions[1]],"listening":lp}]
mb={"subject_id":subject,"code":"CI-UNIT-AUDIO","title":"Multimedia por unidad CI","units":mu}
call(teacher,composite_path,"POST",{**mb,"units":[{**mu[0],"listening":{**lp,"mode":"individual"}},mu[1]]},422)
call(teacher,composite_path,"POST",{**mb,"units":[{**mu[0],"listening":{**lp,"media_ids":[image_asset["id"]]}},mu[1]]},422)
mm=call(teacher,composite_path,"POST",mb,201)
mcid=call(teacher,"/api/teacher/convocations","POST",{**payload,"title":"Multimedia CI"},201)["id"]
mpath=f"/api/teacher/convocations/{mcid}"
call(teacher,mpath+"/exam-version","PUT",{"exam_version_id":mm["version_id"]})
call(teacher,mpath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
downloads=mpath+"/audio-downloads"
call(anonymous,downloads,expected=401)
call(corrector,downloads,expected=403)
assert len(call(applicator,downloads)["items"])==2
mid=asset["id"]
call(applicator,downloads+"/u9/"+str(mid)+"/mp3",expected=404)
with applicator.open(base+downloads+"/u1/"+str(mid)+"/mp3",timeout=30) as result:
    assert result.headers.get_content_type()=="audio/mpeg"
    assert "attachment" in result.headers["Content-Disposition"]
    assert len(result.read())>0
with applicator.open(base+downloads+"/zip?application=true",timeout=60) as result:
    with ZipFile(BytesIO(result.read())) as z:
        names=z.namelist()
        assert len(names)==3 and "00_Hoja_de_aplicacion.pdf" in names
        assert sum(n.endswith(".mp3") for n in names)==2
        assert any(n.startswith("01_unidad/") for n in names)
        assert any(n.startswith("02_unidad/") for n in names)
        assert "SIM-"+str(mcid) in PdfReader(BytesIO(z.read("00_Hoja_de_aplicacion.pdf"))).pages[0].extract_text()
with applicator.open(base+downloads+"/zip?unit_id=u2",timeout=30) as result:
    with ZipFile(BytesIO(result.read())) as z:
        assert len(z.namelist())==1 and z.namelist()[0].startswith("02_unidad/")
req=urllib.request.Request(base+mpath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    mpw=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
call(applicator,mpath+"/open","POST",{})
unit1=mpath+"/units/u1/listening/"
unit2=mpath+"/units/u2/listening/"
assert call(applicator,unit1+"status")["items"][0]["remaining"]==2
assert call(applicator,unit2+"status")["items"][0]["remaining"]==2
ms=call(applicator,mpath+"/supervision")
assert len(ms["listening_units"])==2
assert "questions" not in ms
student_media=client()
call(student_media,"/api/student/login","POST",{"convocation":f"SIM-{mcid}","username":f"SIM{mcid}-01","password":mpw[0]})
mx=call(student_media,"/api/student/exam")
assert mx["units"][0]["stimulus"]["tables"]==resources["tables"]
assert "media_ids" not in mx["units"][0]["listening"]
call(student_media,downloads,expected=401)
call(student_media,"/api/student/units/u1/listening/status",expected=404)
# Collective audio is never available through the individual student delivery routes.
call(student_media,"/api/student/units/u1/listening/"+str(mid)+"/content","POST",expected=404)
call(student_media,"/api/student/units/u2/listening/"+str(mid)+"/content","POST",expected=404)
call(student_media,"/api/student/units/nonexistent/listening/"+str(mid)+"/content","POST",expected=404)
assert call(applicator,unit1+"status")["items"][0]["remaining"]==2
assert call(applicator,unit2+"status")["items"][0]["remaining"]==2
with student_media.open(base+"/api/student/images/"+str(image_asset["id"])+"/content",timeout=15) as result:
    assert result.headers.get_content_type()=="image/png"
started=call(applicator,unit1+str(mid)+"/external","POST",{},201)["play_id"]
assert call(applicator,unit1+"status")["items"][0]["remaining"]==1
otherstate=call(applicator,unit2+"status")
assert otherstate["items"][0]["remaining"]==2 and otherstate["external_pending"]["id"]==started
call(applicator,unit2+str(mid)+"/external","POST",{},409)
finish=mpath+"/listening/external/"+str(started)+"/finish"
call(applicator,finish,"POST",{})
call(applicator,finish,"POST",{},404)
assert call(applicator,unit2+"status")["items"][0]["wait_seconds"]>0
call(applicator,unit2+str(mid)+"/external","POST",{},409)
ci_sql(f"UPDATE listening_plays SET next_allowed_at=now()-interval '1 second' WHERE id={int(started)}")
with applicator.open(urllib.request.Request(base+unit2+str(mid)+"/content",method="POST"),timeout=15) as result:
    assert result.read().startswith(b"RIFF")
assert call(applicator,unit2+"status")["items"][0]["remaining"]==1
assert call(applicator,unit1+"status")["items"][0]["remaining"]==1
inc=call(applicator,mpath+"/incidents","POST",{"position":None,"category":"audio"},201)["id"]
call(applicator,mpath+"/listening/recover","POST",{"incident_id":inc,"play_id":started},201)
assert call(applicator,unit1+"status")["items"][0]["remaining"]==2
assert call(applicator,unit2+"status")["items"][0]["remaining"]==1
call(student_media,"/api/student/submit","POST",{})
call(student_media,"/api/student/images/"+str(image_asset["id"])+"/content",expected=404)
call(applicator,mpath+"/close","POST",{})
# Persistent incomplete drafts, optimistic concurrency and immutable model versions.
dp="/api/teacher/exam-drafts"
doc={"subject_id":subject,"title":"Borrador CI","payload":{"subject_id":subject,"code":"CI-DRAFT-VERSION","title":"Versionado CI","units":[]}}
draft=call(teacher,dp,"POST",doc,201)
did=draft["id"]
assert draft["revision"]==1
path=dp+"/"+str(did)
call(anonymous,path,expected=401)
call(corrector,path,expected=403)
# Another authorized manager has no access to this private draft.
assert all(d["id"]!=did for d in call(task_other,dp)["drafts"])
before_private_draft=call(teacher,path)
call(task_other,path,expected=404)
call(task_other,path,"PUT",{**doc,"expected_revision":1},404)
call(task_other,path+"/export-package?expected_revision=1",expected=404)
call(task_other,path+"/publish?expected_revision=1","POST",{},404)
call(task_other,path+"?expected_revision=1","DELETE",expected=404)
assert call(teacher,path)==before_private_draft
assert any(d["id"]==did for d in call(teacher,dp)["drafts"])
assert call(teacher,path)["payload"]==doc["payload"]
call(teacher,path+"/publish?expected_revision=1","POST",{},422)
complete={**doc["payload"],"instructions":"Instrucciones originales","units":[{"title":"Unidad CI","question_version_ids":[versions[0]]}]}
updated=call(teacher,path,"PUT",{**doc,"payload":complete,"expected_revision":1})
assert updated["revision"]==2
call(teacher,path,"PUT",{**doc,"expected_revision":1},409)
call(teacher,path+"/publish?expected_revision=1","POST",{},409)
assert call(teacher,path)["payload"]==complete
model=call(teacher,path+"/publish?expected_revision=2","POST",{},201)
model_id=model["id"]
v1=model["version_id"]
vp="/api/teacher/exam-models/versions/"
first=call(teacher,vp+str(v1))
history="/api/teacher/exam-models/"+str(model_id)+"/versions"
assert call(teacher,history)["versions"][0]["version"]==1
next_body={**complete,"instructions":"Instrucciones revisadas","expected_version":1}
v2=call(teacher,history,"POST",next_body,201)
assert v2["version"]==2 and v2["version_id"]!=v1
call(teacher,history,"POST",next_body,409)
assert call(teacher,vp+str(v1))==first
assert call(teacher,vp+str(v2["version_id"]))["content"]["stimulus"]["text"]=="Instrucciones revisadas"
assert [v["version"] for v in call(teacher,history)["versions"]]==[2,1]
call(teacher,history,"POST",{**next_body,"expected_version":2,"title":"Título distinto"},422)
duplicate=call(teacher,composite_path,"POST",{**complete,"code":"CI-DRAFT-COPY","title":"Copia CI"},201)
assert duplicate["id"]!=model_id
assert call(teacher,vp+str(duplicate["version_id"]))["content"]["questions"]==first["content"]["questions"]
call(teacher,path+"?expected_revision=1","DELETE",expected=409)
call(teacher,path+"?expected_revision=2","DELETE")
call(teacher,path,expected=404)
assert call(teacher,vp+str(v1))==first
# Independent pedagogical review, assigned reviewer and publication lifecycle.
rev_user=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_reviewer","email":"review@example.invalid","roles":["manager"]},201)
reviewer=client()
call(reviewer,"/api/teacher/activate","POST",{"code":rev_user["activation_code"],"password":password})
call(reviewer,"/api/teacher/login","POST",{"idea_id":"ci_reviewer","password":password})
qvid=versions[0]
qr=f"/api/teacher/bank/questions/versions/{qvid}/review"
call(anonymous,qr,expected=401)
call(corrector,qr,expected=403)
initial=call(teacher,qr)
assert initial["version"]["review_status"]=="draft"
call(teacher,qr,"POST",{"expected_status":"draft","next_status":"in_review","note":"Revisión CI"})
checks={k:"pass" for k in initial["criteria"]}
approval={"expected_status":"in_review","next_status":"validated","note":"Comprobación independiente CI","checklist":checks}
call(teacher,qr,"POST",approval,403)
assignment=f"/api/teacher/bank/questions/versions/{qvid}/reviewer"
assert rev_user["id"] in [r["id"] for r in call(teacher,assignment+"s")["reviewers"]]
call(teacher,assignment,"PUT",{"reviewer_id":teacher_id},422)
call(teacher,assignment,"PUT",{"reviewer_id":rev_user["id"]})
call(teacher,assignment,"PUT",{"reviewer_id":rev_user["id"]},409)
queue="/api/teacher/bank/questions/review-queue"
assert any(q["version_id"]==qvid for q in call(reviewer,queue)["questions"])
assert not any(q["version_id"]==qvid for q in call(teacher,queue)["questions"])
assert call(reviewer,qr)["assignment"]["reviewer_id"]==rev_user["id"]
call(reviewer,qr,"POST",{**approval,"checklist":{}},422)
call(reviewer,qr,"POST",{**approval,"checklist":{**checks,"clarity":"fail"}},422)
call(reviewer,qr,"POST",{**approval,"checklist":{**checks,"curriculum":"na"}},422)
call(reviewer,qr,"POST",approval)
assert call(reviewer,qr)["events"][0]["checklist"]==checks
assert not any(q["version_id"]==qvid for q in call(reviewer,queue)["questions"])
call(reviewer,qr,"POST",approval,409)
# An option image is independently subject to publication review.
option_pub=call(teacher,composite_path,"POST",{**complete,"code":"CI-OPTION-REVIEW","title":"Revisión gráfica CI","units":[{"title":"Alternativas","question_version_ids":[qvid]}]},201)
option_pubpath=vp+str(option_pub["version_id"])+"/publication"
assert "Recurso "+str(option_asset["id"])+" sin validación vigente" in call(teacher,option_pubpath)["blockers"]
# Review the exact audio and image resources independently.
for media_id in (asset["id"],image_asset["id"],option_asset["id"]):
    mr=f"/api/teacher/bank/media/{media_id}/review"
    ms=call(reviewer,mr)
    mc={k:"pass" for k in ms["criteria"]}
    decision={"decision":"validated","checklist":mc,"note":"Revisión multimedia CI"}
    call(teacher,mr,"POST",decision,403)
    call(reviewer,mr,"POST",{**decision,"checklist":{}},422)
    event=call(reviewer,mr,"POST",decision,201)
    call(reviewer,mr,"POST",decision,409)
    assert call(reviewer,mr)["events"][0]["id"]==event["id"]
# Publish a model that references reviewed questions and multimedia.
pubbody={**complete,"code":"CI-PUBLISH","title":"Publicación CI","units":[{"title":"Unidad revisada","question_version_ids":[qvid],"image_ids":[image_asset["id"]],"listening":lp}]}
pubmodel=call(teacher,composite_path,"POST",pubbody,201)
pubvid=pubmodel["version_id"]
pubpath=vp+str(pubvid)+"/publication"
publication_checks=call(teacher,pubpath)["blockers"]
assert publication_checks==[],publication_checks
def pub(c,status,expected_event_id=None,expected=201):
    return call(c,pubpath,"POST",{"status":status,"note":"Decisión CI","expected_event_id":expected_event_id},expected)
submitted=pub(teacher,"in_review")
pub(teacher,"approved",submitted["id"],403)
approved=pub(reviewer,"approved",submitted["id"])
pub(reviewer,"published",submitted["id"],409)
published=pub(teacher,"published",approved["id"])
catalog="/api/teacher/exam-models?published_only=true"
assert any(m["version_id"]==pubvid for m in call(teacher,catalog)["models"])
assert call(teacher,pubpath)["status"]=="published"
snapshot=call(teacher,vp+str(pubvid))
pub(teacher,"archived",published["id"])
assert not any(m["version_id"]==pubvid for m in call(teacher,catalog)["models"])
assert call(teacher,vp+str(pubvid))==snapshot
# Reject approval of a model with an unreviewed question.
blockedpath=vp+str(v2["version_id"])+"/publication"
# Existing version may share the now-validated question; use another version.
blocked=call(teacher,composite_path,"POST",{**complete,"code":"CI-PUB-BLOCKED","title":"Pendiente CI","units":[{"title":"Sin revisar","question_version_ids":[versions[1]]}]},201)
blockedpath=vp+str(blocked["version_id"])+"/publication"
assert call(teacher,blockedpath)["blockers"]
be=call(teacher,blockedpath,"POST",{"status":"in_review","note":"CI"},201)
call(reviewer,blockedpath,"POST",{"status":"approved","note":"CI","expected_event_id":be["id"]},422)
# AI endpoints remain protected and disabled by default.
call(anonymous,"/api/teacher/ai/configuration",expected=401)
call(corrector,"/api/teacher/ai/configuration",expected=403)
assert call(teacher,"/api/teacher/ai/configuration")["enabled"] is False
call(teacher,"/api/teacher/ai/connection",expected=503)
call(anonymous,"/api/teacher/ai/batches",expected=401)
# VI01–VI15: six-part series, stable roster and advisory-only rest.
subject_codes=dict(line.split("|") for line in ci_sql("SELECT code,id FROM subjects WHERE code IN ('LEN','MAT','ENG')").splitlines())
series_parts=[]
for day,code in enumerate(("LEN","MAT","ENG"),1):
    sub=int(subject_codes[code])
    rubric=call(teacher,"/api/teacher/rubrics","POST",{**open_rubric,"title":f"Rúbrica serie {code}","subject_id":sub},201)
    for part in (1,2):
        model=call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"subject_id":sub,"rubric_version_id":rubric["version_id"],"code":f"CI-SERIES-{code}-{part}","title":f"Serie CI {code} parte {part}"},201)
        series_parts.append({"day_number":day,"part_number":part,"exam_version_id":model["version_id"],"groups":[{"group_id":group,"scheduled_at":f"2027-01-{14+day:02d}T09:{(part-1)*15:02d}:00+01:00"}]})
series_path="/api/teacher/campaigns/diagnostic-series"
series_body={"title":"Serie integral CI","minimum_break_minutes":15,"parts":series_parts}
call(anonymous,series_path,"POST",series_body,401)
call(teacher,series_path,"POST",{**series_body,"parts":series_parts[:5]},422)
call(teacher,series_path,"POST",{**series_body,"parts":[*series_parts[:5],{**series_parts[5],"exam_version_id":series_parts[0]["exam_version_id"]}]},422)
# Independent 30-minute parts: preserve the legacy 60-minute fixture below.
short_parts=[]
for p in series_parts:
    code=("LEN","MAT","ENG")[p["day_number"]-1]
    sub=int(subject_codes[code])
    original=call(teacher,f"/api/teacher/exam-models/versions/{p['exam_version_id']}")["content"]
    # Reuse the subject-specific rubric created for the legacy series.
    rubric30=call(teacher,"/api/teacher/rubrics","POST",{**open_rubric,"title":f"Rúbrica temporal {code} {p['part_number']}","subject_id":sub},201)
    model30=call(teacher,"/api/teacher/exam-models/open","POST",{**model_body,"subject_id":sub,"rubric_version_id":rubric30["version_id"],"code":f"CI-TIME30-{code}-{p['part_number']}","title":f"Parte temporal {code} {p['part_number']}","evaluation":{"mode":"faithful","duration_minutes":30}},201)
    assert original["evaluation"]["duration_minutes"]==60
    assert call(teacher,f"/api/teacher/exam-models/versions/{model30['version_id']}")["content"]["evaluation"]["duration_minutes"]==30
    short_parts.append({**p,"exam_version_id":model30["version_id"],"groups":[{"group_id":group,"scheduled_at":f"2027-01-{20+p['day_number']:02d}T09:{(p['part_number']-1)*45:02d}:00+01:00"}]})
# A partial programme must be explicit, complete and ordered.
for count in (1,2):
    partial={**series_body,"title":f"Programa de {count} jornadas","day_count":count,"parts":short_parts[:2*count]}
    created_partial=call(teacher,series_path,"POST",partial,201)
    assert len(created_partial["parts"])==count*2
    call(teacher,series_path,"POST",{**partial,"parts":partial["parts"][:-1]},422)
call(teacher,series_path,"POST",{**partial,"parts":short_parts[:3]+[short_parts[5]]},422)
call(teacher,series_path,"POST",{**partial,"parts":short_parts[:2]+short_parts[4:]},422)
# Two-part PDFs are additive. A technical copy must never unlock the source series.
def session_cards(cid,mode,count=2):
    req=urllib.request.Request(base+f"/api/teacher/convocations/{cid}/credentials",
        data=json.dumps({"mode":mode,"count":count}).encode(),method="POST",
        headers={"Content-Type":"application/json"})
    with teacher.open(req,timeout=30) as resp:
        assert resp.headers["Cache-Control"]=="no-store"
        page_ids=[int(x) for x in resp.headers["X-Card-Ids"].split(",")]
        pages=PdfReader(BytesIO(resp.read())).pages
        assert len(pages)==len(page_ids)
        for page,number in zip(pages,page_ids):
            assert page.extract_text().count(f"Convocatoria: SIM-{number}")==count
        return page_ids
day_ids=[part["convocation_ids"][0] for part in created_partial["parts"]]
assert session_cards(day_ids[1],"pair")==day_ids[:2]
prefix="/api/teacher/convocations/"
call(teacher,prefix+str(day_ids[0])+"/credentials","POST",{"mode":"pair","count":2},409)
assert session_cards(day_ids[3],"single")==[day_ids[3]]
call(teacher,prefix+str(day_ids[3])+"/open","POST",{},409)
assert session_cards(day_ids[3],"pair")==[day_ids[2]]
assert session_cards(day_ids[3],"standalone",1)[0] not in day_ids
short_series=call(teacher,series_path,"POST",{**series_body,"title":"Serie temporal CI 30 minutos","parts":short_parts},201)
short_detail=call(teacher,series_path+"/"+str(short_series["id"]))
assert len(short_detail["parts"])==6
# Prepare independent 30-minute sessions with the existing series workflow.
short_sid=short_series["id"]
assert call(teacher,series_path+"/"+str(short_sid)+f"/groups/{group}/roster","PUT",{"count":2})["created"]
short_fixtures=[]
for part in short_series["parts"][:2]:
    mid=part["convocation_ids"][0]
    path=f"/api/teacher/convocations/{mid}"
    call(teacher,path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
    request=urllib.request.Request(base+path+"/credentials",data=b'{"count":2}',method="POST",headers={"Content-Type":"application/json"})
    with teacher.open(request,timeout=30) as result:
        keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(page.extract_text() for page in PdfReader(BytesIO(result.read())).pages))
    assert len(keys)==2
    short_fixtures.append((mid,path,keys))
call(teacher,short_fixtures[0][1]+"/timing","PUT",{"positions":[2],"custom_minutes":45})
for _,path,_ in short_fixtures:
    call(applicator,path+"/open","POST",{})
def short_login(index,pos):
    mid,_,keys=short_fixtures[index]
    return {"convocation":f"SIM-{mid}","username":f"SIM{mid}-{pos:02d}","password":keys[pos-1]}
ordinary30,adapted30,next30=client(),client(),client()
call(ordinary30,"/api/student/login","POST",short_login(0,1))
call(adapted30,"/api/student/login","POST",short_login(0,2))
call(next30,"/api/student/login","POST",short_login(1,1),409)
first30,path30,_=short_fixtures[0]
stats30=call(applicator,path30+"/supervision")["participants"]
for p,seconds in zip(stats30,(1800,2700)):
    assert p["assigned_seconds"]==seconds
    assert abs((iso_time(p["effective_deadline"])-iso_time(p["started_at"])).total_seconds()-seconds)<1
call(ordinary30,"/api/student/me")
call(ordinary30,"/api/student/exam")
assert call(applicator,path30+"/supervision")["participants"][0]["effective_deadline"]==stats30[0]["effective_deadline"]
ci_sql(f"UPDATE participants SET effective_deadline=clock_timestamp()-interval '1 second' WHERE convocation_id={first30} AND position=1")
for _ in range(20):
    after30=call(applicator,path30+"/supervision")["participants"]
    if after30[0]["finish_reason"]=="timeout":break
    time.sleep(1)
assert after30[0]["finish_reason"]=="timeout"
assert after30[1]["effective_deadline"]==stats30[1]["effective_deadline"]
call(next30,"/api/student/login","POST",short_login(1,1))
assert call(next30,"/api/student/exam")["answers"]=={}
assert call(applicator,short_fixtures[1][1]+"/supervision")["participants"][0]["assigned_seconds"]==1800
part2path=short_fixtures[1][1]
before_extra=call(applicator,part2path+"/supervision")["participants"][0]
extra_adjustment={"positions":[1],"extra_minutes":10,"reason":"authorized_adjustment"}
call(applicator,part2path+"/timing/extend","POST",extra_adjustment)
after_extra=call(applicator,part2path+"/supervision")["participants"][0]
assert after_extra["assigned_seconds"]==2400
assert (iso_time(after_extra["effective_deadline"])-iso_time(before_extra["effective_deadline"])).total_seconds()==600
call(next30,"/api/student/submit","POST",{})
call(applicator,part2path+"/timing/extend","POST",extra_adjustment,409)
# A disconnected adapted participant keeps the deadline until an authorized pause.
question30=call(adapted30,"/api/student/exam")["questions"][0]["id"]
call(adapted30,"/api/student/answers/"+question30,"PUT",{"text":"Respuesta conservada tras incidencia temporal CI"})
ci_sql(f"UPDATE participants SET last_seen=clock_timestamp()-interval '45 seconds' WHERE convocation_id={first30} AND position=2")
offline30=call(applicator,path30+"/supervision")["participants"][1]
assert not offline30["recent_activity"] and offline30["paused_at"] is None
assert offline30["effective_deadline"]==stats30[1]["effective_deadline"]
call(adapted30,"/api/student/heartbeat","POST",{})
assert call(applicator,path30+"/supervision")["participants"][1]["effective_deadline"]==offline30["effective_deadline"]
paused30=call(applicator,path30+"/participants/2/pause","POST",{"reason":"connection"})
assert 0<paused30["remaining_seconds"]<=2700
call(adapted30,"/api/student/exam",expected=401)
call(adapted30,"/api/student/login","POST",short_login(0,2),409)
resume30={"interruption_id":paused30["interruption_id"],"compensation_seconds":0}
resumed30=call(applicator,path30+"/participants/2/resume","POST",resume30)
assert resumed30["awaiting_reconnection"] and resumed30["expires_at"] is None
assert call(applicator,path30+"/supervision")["participants"][1]["resume_remaining_seconds"]==paused30["remaining_seconds"]
call(adapted30,"/api/student/login","POST",short_login(0,2))
reconnected30=call(applicator,path30+"/supervision")["participants"][1]
assert reconnected30["started_at"]==stats30[1]["started_at"]
assert reconnected30["resume_remaining_seconds"] is None
assert reconnected30["assigned_seconds"]==2700
assert call(adapted30,"/api/student/exam")["answers"][question30]["text"]=="Respuesta conservada tras incidencia temporal CI"
call(adapted30,"/api/student/submit","POST",{})
for _,path,_ in short_fixtures:
    call(applicator,path+"/close","POST",{})
assert all(p["duration_minutes"]==30 for p in short_detail["parts"])
assert ci_sql(f"SELECT count(*) FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id WHERE e.series_id={short_series['id']} AND c.duration_minutes=30")=="6"
series=call(teacher,series_path,"POST",series_body,201)
sid=series["id"]
assert len(series["parts"])==6
assert all(p["duration_minutes"]==60 for p in call(teacher,series_path+"/"+str(sid))["parts"])
assert ci_sql(f"SELECT count(*) FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id WHERE e.series_id={sid} AND c.duration_minutes=60")=="6"
spath=series_path+"/"+str(sid)
assert any(x["id"]==sid for x in call(teacher,series_path)["series"])
call(reviewer,spath,expected=404)
roster_path=spath+f"/groups/{group}/roster"
req=urllib.request.Request(base+roster_path,data=b'{"count":3}',method="PUT",headers={"Content-Type":"application/json"})
assert call(teacher,roster_path,"PUT",{"count":3})["created"]
assert not call(teacher,roster_path,"PUT",{"count":3})["created"]
call(teacher,roster_path,"PUT",{"count":2},409)
matrix=call(teacher,roster_path)
assert len(matrix["attendance"])==18 and len(matrix["parts"])==6
assert all(x["attendance"]=="not_prepared" for x in matrix["attendance"])
fixtures=[]
for part in series["parts"]:
    mid=part["convocation_ids"][0]
    path=f"/api/teacher/convocations/{mid}"
    call(teacher,path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
    request=urllib.request.Request(base+path+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
    with teacher.open(request,timeout=30) as result:
        keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(page.extract_text() for page in PdfReader(BytesIO(result.read())).pages))
    assert len(keys)==3
    fixtures.append((mid,path,keys))
assert len({k for _,_,keys in fixtures for k in keys})==18
assert ci_sql(f"SELECT count(*) FROM (SELECT p.roster_pseudonym FROM participants p JOIN convocations c ON c.id=p.convocation_id JOIN evaluation_campaigns e ON e.id=c.campaign_id WHERE e.series_id={sid} GROUP BY p.roster_pseudonym HAVING count(*)=6) x")=="3"
call(teacher,fixtures[0][1]+"/timing","PUT",{"positions":[1],"custom_minutes":90})
def series_login(index,pos):
    mid,_,keys=fixtures[index]
    return {"convocation":f"SIM-{mid}","username":f"SIM{mid}-{pos:02d}","password":keys[pos-1]}
p1,p2=client(),client()
call(applicator,fixtures[0][1]+"/open","POST",{})
call(applicator,fixtures[1][1]+"/open","POST",{})
call(p1,"/api/student/login","POST",series_login(0,1))
call(p2,"/api/student/login","POST",series_login(1,1),409)
call(applicator,fixtures[0][1]+"/participants/2/attendance","PUT",{"absent":True})
assert call(applicator,fixtures[0][1]+"/supervision")["participants"][0]["assigned_seconds"]==5400
question=call(p1,"/api/student/exam")["questions"][0]["id"]
call(p1,"/api/student/answers/"+question,"PUT",{"text":"Primera parte CI"})
call(p1,"/api/student/submit","POST",{})
# A 15-minute reference must never impose a login delay.
before=call(applicator,fixtures[1][1]+"/supervision")
assert next(r for r in before["rest_status"] if r["position"]==1)["state"]=="resting"
call(p2,"/api/student/login","POST",series_login(1,1))
after=call(applicator,fixtures[1][1]+"/supervision")
rest=next(r for r in after["rest_status"] if r["position"]==1)
assert rest["second_started_at"] and rest["elapsed_seconds"]<900
assert call(p2,"/api/student/exam")["answers"]=={}
# VI13: an expired first-part attempt must not reopen after part two starts.
# Use another censused pupil; manipulate time only in disposable CI PostgreSQL.
recovery_pupil=client()
next_pupil=client()
call(recovery_pupil,"/api/student/login","POST",series_login(0,3))
call(recovery_pupil,"/api/student/answers/"+question,"PUT",{"text":"Respuesta previa a incidencia CI"})
first_id=fixtures[0][0]
ci_sql(f"UPDATE participants SET started_at=clock_timestamp()-interval '180 seconds',last_seen=clock_timestamp()-interval '120 seconds',effective_deadline=clock_timestamp()-interval '1 second' WHERE convocation_id={first_id} AND position=3")
ci_sql(f"UPDATE student_answers SET updated_at=clock_timestamp()-interval '120 seconds' WHERE convocation_id={first_id} AND position=3")
for _ in range(20):
    first_stats=call(applicator,fixtures[0][1]+"/supervision")
    if first_stats["participants"][2]["finish_reason"]=="timeout":break
    time.sleep(1)
assert first_stats["participants"][2]["finish_reason"]=="timeout"
assert first_stats["status"]=="open"
call(next_pupil,"/api/student/login","POST",series_login(1,3))
second_before=call(applicator,fixtures[1][1]+"/supervision")["participants"][2]
call(applicator,fixtures[0][1]+"/participants/3/recover-expired","POST",{"reason":"computer","justification":"Recuperación incompatible con segunda parte iniciada CI","recovery_seconds":10},409)
first_after=call(applicator,fixtures[0][1]+"/supervision")["participants"][2]
assert first_after["finish_reason"]=="timeout" and first_after["answered"]==1 and first_after["paused_at"] is None
second_after=call(applicator,fixtures[1][1]+"/supervision")["participants"][2]
assert second_after["effective_deadline"]==second_before["effective_deadline"]
assert call(next_pupil,"/api/student/exam")["answers"]=={}
call(next_pupil,"/api/student/submit","POST",{})
call(p2,"/api/student/submit","POST",{})
call(applicator,fixtures[0][1]+"/close","POST",{})
call(applicator,fixtures[1][1]+"/close","POST",{})
for _,path,_ in fixtures[2:]:
    call(applicator,path+"/open","POST",{})
    call(applicator,path+"/close","POST",{})
matrix=call(teacher,roster_path)
assert next(r for r in matrix["attendance"] if r["position"]==2 and r["convocation_id"]==fixtures[0][0])["attendance"]=="absent"
assert all(p["status"]=="closed" for p in matrix["parts"])
print("Diagnostic series integration passed",flush=True)
# Released-resource review: private metadata only, owner isolation and revision audit.
released_path="/api/teacher/released-imports"
released_ref={"archive":"fixture.zip","path":"Cuadernillo.pdf","sha256":"a"*64,"page":1,"kind":"booklet","variant":"ordinary"}
released_record={"id":"b"*64,"source_item_id":"CI-RELEASED-01","archive":"fixture.zip","variant":"ordinary","status":"missing_counterpart","references":[released_ref],"review_required":True,"publishable":False,"rights":"unverified"}
released_body={"title":"Lote sintético CI","source_sha256":"c"*64,"schema_version":1,"official_assessment":False,"publication_allowed":False,"records":[released_record]}
call(anonymous,released_path,expected=401)
call(anonymous,released_path,"POST",released_body,401)
call(applicator,released_path,expected=403)
call(corrector,released_path,"POST",released_body,403)
call(teacher,released_path,"POST",{**released_body,"publication_allowed":True},422)
call(teacher,released_path,"POST",{**released_body,"records":[{**released_record,"publishable":True}]},422)
call(teacher,released_path,"POST",{**released_body,"records":[released_record,released_record]},422)
released_lot=call(teacher,released_path,"POST",released_body,201)
assert released_lot["candidate_count"]==1 and released_lot["publication_allowed"] is False
call(teacher,released_path,"POST",released_body,409)
released_iid=released_lot["id"]
released_candidates=released_path+f"/{released_iid}/candidates"
candidate=call(teacher,released_candidates)["candidates"][0]
assert candidate["review_status"]=="pending" and candidate["rights_status"]=="unverified"
released_detail=released_candidates+"/"+str(candidate["id"])
# A distinct manager, not merely an unauthorized role, must be denied.
other_manager=client()
other_password=secrets.token_urlsafe(24)
other_account=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_released_other","email":"released-other@example.invalid","roles":["manager"]},201)
call(other_manager,"/api/teacher/activate","POST",{"code":other_account["activation_code"],"password":other_password})
call(other_manager,"/api/teacher/login","POST",{"idea_id":"ci_released_other","password":other_password})
assert all(l["id"]!=released_iid for l in call(other_manager,released_path)["imports"])
call(other_manager,released_candidates,expected=404)
call(other_manager,released_detail,expected=404)
decision={"expected_revision":1,"review_status":"reviewed","rights_status":"unverified","note":"Comprobación pedagógica sintética CI"}
call(other_manager,released_detail+"/review","PUT",decision,404)
call(teacher,released_detail+"/review","PUT",{**decision,"note":"            "},422)
assert call(teacher,released_detail+"/review","PUT",decision)["revision"]==2
call(teacher,released_detail+"/review","PUT",decision,409)
assert call(teacher,released_candidates+"?status=pending")["candidates"]==[]
assert len(call(teacher,released_candidates+"?status=reviewed")["candidates"])==1
result=call(teacher,released_detail+"/review","PUT",{**decision,"expected_revision":2,"rights_status":"restricted","note":"Restricción de derechos ficticia CI"})
assert result["revision"]==3 and result["publication_allowed"] is False
detail=call(teacher,released_detail)
assert detail["candidate"]["rights_status"]=="restricted"
assert detail["candidate"]["evidence"]["references"]==[released_ref]
assert [h["revision"] for h in detail["history"]]==[3,2]
assert all(h["teacher_id"]==teacher_id for h in detail["history"])
assert detail["publication_allowed"] is False
# Preview endpoints must enforce ownership before touching the private filesystem.
for suffix in ("/preview/0","/media","/media/images/"+("a"*64),"/media/audio/"+("a"*64)):
    call(anonymous,released_detail+suffix,expected=401)
    call(applicator,released_detail+suffix,expected=403)
    call(other_manager,released_detail+suffix,expected=404)
call(teacher,released_detail+"/preview/-1",expected=404)
call(teacher,released_detail+"/preview/1",expected=404)
# Default deployment intentionally has no private mount.
call(teacher,released_detail+"/preview/0",expected=503)
call(teacher,released_detail+"/media",expected=503)
print("Private preview access and unconfigured storage checks passed",flush=True)
# Transfer authorization, optimistic revision, provenance and independent review.
transfer_path=released_detail+"/transfer"
transfer_body={"expected_revision":3,"justification":"Digitalización sintética con autorización CI","question":{**bankq,"subject_id":subject}}
call(anonymous,transfer_path,"POST",transfer_body,401)
call(applicator,transfer_path,"POST",transfer_body,403)
call(other_manager,transfer_path,"POST",transfer_body,404)
call(teacher,transfer_path,"POST",transfer_body,409)
call(teacher,released_detail+"/review","PUT",{**decision,"expected_revision":3,"rights_status":"permitted","note":"Autorización ficticia exclusiva para la prueba CI"})
call(teacher,transfer_path,"POST",transfer_body,409)
transfer_body["expected_revision"]=4
call(teacher,transfer_path,"POST",{**transfer_body,"question":{**transfer_body["question"],"correct_index":99}},422)
transferred=call(teacher,transfer_path,"POST",transfer_body,201)
assert transferred["review_status"]=="draft" and transferred["publication_allowed"] is False
call(teacher,transfer_path,"POST",transfer_body,409)
qid=transferred["question_id"]
versions_path=bankpath+f"/{qid}/versions"
v1=call(teacher,versions_path)["versions"][0]
assert v1["review_status"]=="draft"
assert v1["content"]["provenance"]=="released_resource_digitized"
assert v1["content"]["official_assessment"] is False
source=v1["content"]["released_source"]
assert source["candidate_revision"]==4 and source["references"]==[released_ref]
call(teacher,versions_path,"POST",{**bankq,"title":"Revisión de recurso CI","expected_version":1},201)
v2=call(teacher,versions_path)["versions"][0]
assert v2["review_status"]=="draft" and v2["content"]["provenance"]=="released_resource_revised"
assert v2["content"]["released_source"]==source and v2["content"]["revision_of"]==v1["id"]
assert v2["content"]["official_assessment"] is False
review_path=bankpath+f"/versions/{v2['id']}/review"
call(teacher,review_path,"POST",{"expected_status":"draft","next_status":"in_review"})
call(teacher,review_path,"POST",{"expected_status":"in_review","next_status":"validated"},403)
# A distinct manager must complete all criteria before validation.
review_info=call(other_manager,review_path)
checks={key:"pass" for key in review_info["criteria"]}
call(other_manager,review_path,"POST",{"expected_status":"in_review","next_status":"validated","note":"Revisión independiente CI","checklist":{}},422)
call(teacher,bankpath+f"/versions/{v2['id']}/reviewer","PUT",{"reviewer_id":other_account["id"]})
approved=call(other_manager,review_path,"POST",{"expected_status":"in_review","next_status":"validated","note":"Revisión independiente favorable de material sintético CI","checklist":checks})
assert approved["review_status"]=="validated"
validated=call(teacher,versions_path)["versions"][0]
assert validated["review_status"]=="validated" and validated["content"]["released_source"]==source
assert call(teacher,review_path)["events"][0]["actor_id"]==other_account["id"]
# End-to-end synthetic released question: model, independent publication, application and scoring.
released_model=call(teacher,composite_path,"POST",{**complete,"code":"CI-RELEASED-MODEL","title":"Simulacro de recurso digitalizado CI","units":[{"title":"Actividad digitalizada","question_version_ids":[v2["id"]]}]},201)
released_vid=released_model["version_id"]
released_pub=vp+str(released_vid)+"/publication"
assert call(teacher,released_pub)["blockers"]==[]
submitted=call(teacher,released_pub,"POST",{"status":"in_review","note":"Simulacro sintético CI"},201)
approved_model=call(other_manager,released_pub,"POST",{"status":"approved","note":"Contraste independiente CI","expected_event_id":submitted["id"]},201)
call(teacher,released_pub,"POST",{"status":"published","note":"Publicación interna de prueba CI","expected_event_id":approved_model["id"]},201)
rcid=call(teacher,"/api/teacher/convocations","POST",{**payload,"purpose":"simulation","title":"Aplicación recurso liberado sintético CI"},201)["id"]
rpath=f"/api/teacher/convocations/{rcid}"
call(teacher,rpath+"/exam-version","PUT",{"exam_version_id":released_vid})
call(teacher,rpath+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,rpath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+rpath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    passwords=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
call(applicator,rpath+"/open","POST",{})
rpupil=client()
call(rpupil,"/api/student/login","POST",{"convocation":f"SIM-{rcid}","username":f"SIM{rcid}-01","password":passwords[0]})
session=call(rpupil,"/api/student/me")
assert session["purpose"]=="simulation" and isinstance(session["individual_start"],bool)
assert session["center_name"]==ci_sql("SELECT name FROM institution WHERE id=1")
rexam=call(rpupil,"/api/student/exam")
assert len(rexam["questions"])==1
rq=rexam["questions"][0]
assert rq["prompt"]==bankq["prompt"] and rq["options"]==bankq["options"]
assert not ({"correct_index","points","released_source","provenance","rubric"} & set(rq))
call(rpupil,"/api/student/answers/"+rq["id"],"PUT",{"choice":0})
call(rpupil,"/api/student/submit","POST",{})
call(applicator,rpath+"/close","POST",{})
call(corrector,rpath+"/correction/run","POST",{})
rr=call(corrector,rpath+"/correction")["participants"][0]
assert rr["score"]==rr["max_score"]==1
print("Released synthetic question end-to-end simulation passed",flush=True)


# Multimedia transfer must reject other owners, stale revisions and unconfirmed association.
media_transfer=released_detail+"/media/images/"+("a"*64)+"/transfer"
media_request={"expected_revision":4,"subject_id":subject,"title":"Imagen ficticia","description":"Descripción sintética CI","justification":"Autorización de prueba sintética CI","association_confirmed":True,"rights_confirmed":True}
call(anonymous,media_transfer,"POST",media_request,401)
call(other_manager,media_transfer,"POST",media_request,404)
call(teacher,media_transfer,"POST",{**media_request,"association_confirmed":False},422)
call(teacher,media_transfer,"POST",{**media_request,"rights_confirmed":False},422)
call(teacher,media_transfer,"POST",{**media_request,"expected_revision":3},409)
call(teacher,media_transfer,"POST",media_request,503)
# Revocation must block future educational applications, including already published models.
call(teacher,released_detail+"/review","PUT",{**decision,"expected_revision":4,"rights_status":"restricted","note":"Revocación sintética posterior a la publicación CI"})
revoked=call(teacher,released_pub)
assert revoked["status"]=="published"
assert any("autorización de origen no vigente" in blocker for blocker in revoked["blockers"])
revoked_cid=call(teacher,"/api/teacher/convocations","POST",{**payload,"purpose":"simulation","title":"Recurso revocado CI"},201)["id"]
revoked_path=f"/api/teacher/convocations/{revoked_cid}"
call(teacher,revoked_path+"/exam-version","PUT",{"exam_version_id":released_vid})
call(teacher,revoked_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
req=urllib.request.Request(base+revoked_path+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    assert result.read().startswith(b"%PDF")
call(applicator,revoked_path+"/open","POST",{},409)
assert ci_sql(f"SELECT status FROM convocations WHERE id={revoked_cid}")=="draft"
call(teacher,revoked_path+"/cancel","POST",{})
historical=call(corrector,rpath+"/correction")["participants"][0]
assert historical["score"]==rr["score"] and historical["max_score"]==rr["max_score"]
print("Released rights revocation and historical result preservation passed",flush=True)
print("Released transfer, provenance and authorization checks passed",flush=True)
print("Released resource review authorization and audit passed",flush=True)
# Grouped correction integration, using only synthetic materials.
gvids=[]
for n in (1,2):
    item=call(teacher,bankpath,"POST",{"subject_id":subject,"title":f"Respuesta conjunta CI {n}","prompt":f"Escriba respuesta {n}","type":"open_text","rubric_version_id":rb["version_id"]},201)
    gvids.append(item["version_id"])
explicit=call(teacher,bankpath,"POST",{"subject_id":subject,"title":"Reglas específicas CI","prompt":"Seleccione","type":"multiple_choice","options":["A","B","C"],"correct_indices":[0,2],"points":"4","selection_score_rules":[{"indices":[0,2],"points":"4"},{"indices":[0],"points":"1.25"}],"response_coding":{"correct":"2","incorrect":"0","omitted":"9"}},201)["version_id"]
gmodel=call(teacher,composite_path,"POST",{**complete,"code":"CI-GROUPED","title":"Corrección conjunta CI","result_scale":100,"units":[{"title":"Bloque escrito","question_version_ids":gvids,"weight":"60","grouped_rubrics":[{"title":"Rúbrica conjunta","question_version_ids":gvids,"rubric_version_id":rb["version_id"]}]},{"title":"Selección","question_version_ids":[explicit],"weight":"40"}]},201)
gversion=gmodel["version_id"]
gcontent=call(teacher,vp+str(gversion))["content"]
gid=gcontent["units"][0]["grouped_rubrics"][0]["id"]
assert call(teacher,vp+str(gversion)+"/publication")["blockers"]
# A blocked technical model may be rehearsed but cannot be opened for pupils.
blocked_cid=call(teacher,"/api/teacher/convocations","POST",{**payload,"purpose":"simulation","title":"Simulacro no publicado CI"},201)["id"]
blocked_path=f"/api/teacher/convocations/{blocked_cid}"
call(teacher,blocked_path+"/exam-version","PUT",{"exam_version_id":gversion})
call(teacher,blocked_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
req=urllib.request.Request(base+blocked_path+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    assert result.read().startswith(b"%PDF")
call(applicator,blocked_path+"/open","POST",{},409)
assert ci_sql(f"SELECT status FROM convocations WHERE id={blocked_cid}")=="draft"
call(teacher,blocked_path+"/cancel","POST",{})
# Validate each synthetic question independently before grouped model publication.
for vid in [*gvids,explicit]:
    review=bankpath+f"/versions/{vid}/review"
    call(teacher,review,"POST",{"expected_status":"draft","next_status":"in_review"})
    criteria=call(other_manager,review)["criteria"]
    call(teacher,bankpath+f"/versions/{vid}/reviewer","PUT",{"reviewer_id":other_account["id"]})
    call(other_manager,review,"POST",{"expected_status":"in_review","next_status":"validated","note":"Validación independiente de pregunta agrupada sintética CI","checklist":{key:"pass" for key in criteria}})
group_pub=vp+str(gversion)+"/publication"
assert call(teacher,group_pub)["blockers"]==[]
group_review=call(teacher,group_pub,"POST",{"status":"in_review","note":"Revisión de modelo agrupado sintético CI"},201)
group_approved=call(other_manager,group_pub,"POST",{"status":"approved","note":"Contraste independiente de rúbrica conjunta CI","expected_event_id":group_review["id"]},201)
call(teacher,group_pub,"POST",{"status":"published","note":"Publicación interna de modelo agrupado sintético CI","expected_event_id":group_approved["id"]},201)
gcid=call(teacher,"/api/teacher/convocations","POST",{**payload,"purpose":"simulation","title":"Corrección conjunta sintética CI"},201)["id"]
gp=f"/api/teacher/convocations/{gcid}"
call(teacher,gp+"/exam-version","PUT",{"exam_version_id":gversion})
call(teacher,gp+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,gp+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+gp+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    gkeys=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(p.extract_text() for p in PdfReader(BytesIO(result.read())).pages))
call(applicator,gp+"/open","POST",{})
for pos in (1,2):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{gcid}","username":f"SIM{gcid}-{pos:02d}","password":gkeys[pos-1]})
    assert call(pupil,"/api/student/me")["purpose"]=="simulation"
    exam=call(pupil,"/api/student/exam")
    serialized=json.dumps(exam)
    assert all(key not in serialized for key in ('"selection_score_rules"','"grouped_rubrics"','"correct_indices"','"rubric"'))
    if pos==1:
        call(pupil,"/api/student/answers/"+exam["questions"][0]["id"],"PUT",{"text":"Respuesta sintética"})
        call(pupil,"/api/student/answers/"+exam["questions"][2]["id"],"PUT",{"choices":[0]})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,gp+"/close","POST",{})
assert ci_sql(f"SELECT count(*) FROM convocations WHERE id={gcid} AND admission_closed_at IS NOT NULL")=="1"
call(corrector,gp+"/correction/run","POST",{})
call(corrector,gp+"/correction/run","POST",{})
detail_path=gp+f"/grouped-correction/1/{gid}"
call(anonymous,detail_path,expected=401)
call(applicator,detail_path,expected=403)
call(other_manager,detail_path,expected=404)
gd=call(corrector,detail_path)
assert len(gd["responses"])==2 and gd["responses"][1]["answer"]=="" and gd["status"]=="pending"
before=call(corrector,gp+"/correction")["participants"]
assert before[0]["score"] is None and before[0]["max_score"]==9 and len(before[0]["items"])==1
assert before[1]["score"]==0 and before[1]["grouped_items"][0]["status"]=="omitted"
assert before[0]["grouped_items"][0]["criterion_codes"]==[] and before[1]["grouped_items"][0]["criterion_codes"]==[]
call(corrector,detail_path,"PUT",{"levels":[99,1],"expected_revision":0},422)
saved=call(corrector,detail_path,"PUT",{"levels":[1,1],"expected_revision":0})
assert saved["score"]==3.5 and saved["revision"]==1
call(corrector,detail_path,"PUT",{"levels":[2,1],"expected_revision":0},409)
after=call(corrector,gp+"/correction")["participants"][0]
assert after["score"]==4.75 and after["max_score"]==9
assert after["items"][0]["status"]=="partial" and after["items"][0]["score"]==1.25
assert after["items"][0]["response_code"] is None and after["items"][0]["response_code_missing"] is True
assert before[1]["items"][0]["response_code"]=="9" and before[1]["items"][0]["response_code_missing"] is False
assert [x["response_code"] for x in after["grouped_items"][0]["criterion_codes"]]==["C1","C1"]
assert after["weighted_score"]==54.5 and after["normalized_score"]==54.5
assert call(corrector,detail_path)["levels"]==[1,1]
assert ci_sql(f"SELECT count(*) FROM grouped_correction_items WHERE convocation_id={gcid}")== "2"
assert ci_sql(f"SELECT count(*) FROM correction_items WHERE convocation_id={gcid}")== "2"
group_history=call(corrector,gp+"/correction-history")["revisions"]
assert len(group_history)==1 and group_history[0]["kind"]=="grouped" and group_history[0]["new_score"]==3.5
group_validation={"note":"Validación agrupada sintética CI","acknowledge_discrepancies":True}
assert call(teacher,gp+"/correction-validation","PUT",group_validation)["validated"]
call(corrector,detail_path,"PUT",{"levels":[2,1],"expected_revision":1},409)
assert not call(teacher,gp+"/correction-validation/reopen","POST",group_validation)["validated"]
print("Grouped rubric and explicit scoring integration passed",flush=True)

# Short-answer policy integration: synthetic answers, no official material.
short_policy={"accepted_answers":["école","collège"],"case_sensitive":False,"ignore_accents":False}
short_spec={"subject_id":subject,"title":"Respuesta breve sintética CI","prompt":"Escriba una palabra.","type":"short_text","points":"4","short_text_policy":short_policy,"response_coding":{"correct":"2","incorrect":"X","omitted":"9"}}
short_created=call(teacher,bankpath,"POST",short_spec,201)
short_vid=short_created["version_id"]
short_review=bankpath+f"/versions/{short_vid}/review"
call(teacher,short_review,"POST",{"expected_status":"draft","next_status":"in_review"})
short_checks={k:"pass" for k in call(other_manager,short_review)["criteria"]}
short_checks["rubric"]="na"
call(teacher,bankpath+f"/versions/{short_vid}/reviewer","PUT",{"reviewer_id":other_account["id"]})
call(other_manager,short_review,"POST",{"expected_status":"in_review","next_status":"validated","note":"Validación independiente de respuesta breve sintética CI","checklist":short_checks})
short_model=call(teacher,composite_path,"POST",{**complete,"code":"CI-SHORT-TEXT","title":"Respuesta breve CI","result_scale":100,"units":[{"title":"Comprensión","question_version_ids":[short_vid]}]},201)
short_exam_vid=short_model["version_id"]
assert call(teacher,vp+str(short_exam_vid))["content"]["questions"][0]["short_text_policy"]==short_policy
short_pub=vp+str(short_exam_vid)+"/publication"
assert call(teacher,short_pub)["blockers"]==[]
short_submitted=call(teacher,short_pub,"POST",{"status":"in_review","note":"Modelo sintético CI"},201)
short_approved=call(other_manager,short_pub,"POST",{"status":"approved","note":"Contraste independiente CI","expected_event_id":short_submitted["id"]},201)
call(teacher,short_pub,"POST",{"status":"published","note":"Publicación interna CI","expected_event_id":short_approved["id"]},201)
short_cid=call(teacher,"/api/teacher/convocations","POST",{**payload,"purpose":"simulation","title":"Respuesta breve sintética CI"},201)["id"]
short_path=f"/api/teacher/convocations/{short_cid}"
call(teacher,short_path+"/exam-version","PUT",{"exam_version_id":short_exam_vid})
call(teacher,short_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,short_path+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+short_path+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    short_keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(p.extract_text() for p in PdfReader(BytesIO(result.read())).pages))
call(applicator,short_path+"/open","POST",{})
for pos,answer in enumerate(("ÉCOLE","ecole",None),1):
    pupil=client()
    login={"convocation":f"SIM-{short_cid}","username":f"SIM{short_cid}-{pos:02d}","password":short_keys[pos-1]}
    call(pupil,"/api/student/login","POST",login)
    exam=call(pupil,"/api/student/exam")
    q=exam["questions"][0]
    assert q["type"]=="short_text"
    assert not ({"short_text_policy","accepted_answers","rubric","points","correct_index","case_sensitive","ignore_accents"} & set(q))
    assert "collège" not in json.dumps(exam,ensure_ascii=False)
    if answer is not None:
        call(pupil,"/api/student/answers/"+q["id"],"PUT",{"choice":0},422)
        call(pupil,"/api/student/answers/"+q["id"],"PUT",{"text":answer,"review":True})
        call(pupil,"/api/student/logout","POST",{})
        call(pupil,"/api/student/login","POST",login)
        saved=call(pupil,"/api/student/exam")["answers"][q["id"]]
        assert saved["text"]==answer and saved["review"]
    call(pupil,"/api/student/submit","POST",{})
call(applicator,short_path+"/close","POST",{})
call(corrector,short_path+"/correction/run","POST",{})
call(corrector,short_path+"/correction/run","POST",{})
short_results=call(corrector,short_path+"/correction")["participants"]
assert [(p["items"][0]["status"],p["score"],p["normalized_score"]) for p in short_results]==[("correct",4,100),("incorrect",0,0),("omitted",0,0)]
assert all(p["evaluation_complete"] and p["max_score"]==4 for p in short_results)
assert [p["items"][0]["response_code"] for p in short_results]==["2","X","9"]
assert all(not p["items"][0]["response_code_missing"] for p in short_results)
assert ci_sql(f"SELECT count(*) FROM correction_items WHERE convocation_id={short_cid}")=="3"
print("Short-answer publication, student privacy, persistence and scoring integration passed",flush=True)


# Independent competency rubrics on identical written responses (synthetic technical exercise).
comp_rubrics=[]
for competency in ("CE2","CE3"):
    comp_rubrics.append(call(teacher,"/api/teacher/rubrics","POST",{"subject_id":subject,"title":"Rúbrica sintética "+competency,"competency":competency,"criteria":[{"title":"Criterio sintético","levels":[{"label":"Inicial","descriptor":"No alcanza","points":"0","response_code":"A"},{"label":"Intermedio","descriptor":"Alcanza parcialmente","points":"2","response_code":"B"},{"label":"Completo","descriptor":"Alcanza","points":"4","response_code":"C"}]}]},201)["version_id"])
comp_groups=[{"title":"Evaluación "+ce,"question_version_ids":gvids,"rubric_version_id":rv,"competency_only":True} for ce,rv in zip(("CE2","CE3"),comp_rubrics)]
comp_body={**complete,"code":"CI-COMPETENCY","title":"Evaluación competencial sintética CI","result_scale":100,"units":[{"title":"Bloque escrito","question_version_ids":gvids,"grouped_rubrics":comp_groups}]}
for invalid in [
    [comp_groups[0],{**comp_groups[1],"competency_only":False}],
    [comp_groups[0],{**comp_groups[1],"rubric_version_id":comp_rubrics[0]}],
    [{**comp_groups[0],"rubric_version_id":rb["version_id"]}],
]:
    call(teacher,composite_path,"POST",{**comp_body,"units":[{**comp_body["units"][0],"grouped_rubrics":invalid}]},422)
comp_model=call(teacher,composite_path,"POST",comp_body,201)
comp_vid=comp_model["version_id"]
comp_content=call(teacher,vp+str(comp_vid))["content"]
assert len(comp_content["questions"])==2
comp_blocks=comp_content["units"][0]["grouped_rubrics"]
assert len(comp_blocks)==2 and comp_blocks[0]["question_ids"]==comp_blocks[1]["question_ids"]
assert [g["rubric"]["competency"] for g in comp_blocks]==["CE2","CE3"]
assert all(g["competency_only"] for g in comp_blocks)
assert any("pendiente de integración" in b for b in call(teacher,vp+str(comp_vid)+"/publication")["blockers"])
comp_cid=call(teacher,"/api/teacher/convocations","POST",{**payload,"purpose":"technical","title":"Ensayo técnico competencial CI"},201)["id"]
comp_path=f"/api/teacher/convocations/{comp_cid}"
call(teacher,comp_path+"/exam-version","PUT",{"exam_version_id":comp_vid})
call(teacher,comp_path+"/applicators","PUT",{"teacher_ids":[app["id"]]})
call(teacher,comp_path+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+comp_path+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    comp_keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(p.extract_text() for p in PdfReader(BytesIO(result.read())).pages))
call(applicator,comp_path+"/open","POST",{})
for pos in (1,2):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{comp_cid}","username":f"SIM{comp_cid}-{pos:02d}","password":comp_keys[pos-1]})
    exam=call(pupil,"/api/student/exam")
    assert len(exam["questions"])==2
    assert all(k not in json.dumps(exam) for k in ('"rubric"','"competency_only"','"grouped_rubrics"'))
    if pos==1:
        call(pupil,"/api/student/answers/"+exam["questions"][0]["id"],"PUT",{"text":"Respuesta sintética"})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,comp_path+"/close","POST",{})
call(corrector,comp_path+"/correction/run","POST",{})
call(corrector,comp_path+"/correction/run","POST",{})
def comp_results():
    return call(corrector,comp_path+"/correction")["participants"]
before=comp_results()
assert not before[0]["evaluation_complete"] and before[0]["global_score_blocked"]
assert before[1]["evaluation_complete"] and all(g["status"]=="omitted" for g in before[1]["competency_results"])
paths=[comp_path+"/grouped-correction/1/"+g["id"] for g in comp_blocks]
first,second=[call(corrector,p) for p in paths]
assert first["responses"]==second["responses"]
assert first["rubric"]["competency"]=="CE2" and second["rubric"]["competency"]=="CE3"
assert first["competency_only"] and second["competency_only"]
call(corrector,paths[0],"PUT",{"levels":[2],"expected_revision":0})
assert not comp_results()[0]["evaluation_complete"]
assert call(corrector,paths[1])["revision"]==0 and call(corrector,paths[1])["score"] is None
call(corrector,paths[1],"PUT",{"levels":[1],"expected_revision":0})
after=comp_results()[0]
assert after["evaluation_complete"] and after["global_score_blocked"]
assert all(after[k] is None for k in ("score","max_score","normalized_score","weighted_score"))
assert after["items"]==[]
assert {g["competency"]:g["score"] for g in after["competency_results"]}=={"CE2":4,"CE3":2}
assert {g["competency"]:g["criterion_codes"][0]["response_code"] for g in after["competency_results"]}=={"CE2":"C","CE3":"B"}
assert all(not g["criterion_codes"] for g in before[1]["competency_results"])
call(corrector,paths[0],"PUT",{"levels":[0],"expected_revision":0},409)
assert ci_sql(f"SELECT count(*) FROM grouped_correction_items WHERE convocation_id={comp_cid}")=="4"
assert ci_sql(f"SELECT count(*) FROM correction_items WHERE convocation_id={comp_cid}")=="0"
print("Independent competency corrections, omissions, revision and global score safeguards passed",flush=True)

# Optional curricular classification, validation and immutable exam snapshot.
curricular={"cognitive_processes":[" Inferencia CI "],"skill":" Comprensión CI ","profile":"Perfil sintético CI","specific_competencies":[" CE-CI-1 "],"assessment_criteria":["CR-CI-1"],"basic_knowledge":["SB-CI-1","SB-CI-2"],"mapping_basis":"documented","reference":"Documento sintético CI, p. 1"}
curr_payload={**bankq,"subject_id":subject,"title":"Clasificación curricular CI","curriculum":curricular}
for invalid in ({**curricular,"cognitive_processes":["Inferencia"," inferencia "]},{**curricular,"cognitive_processes":[""]},{**curricular,"skill":"x"*161},{**curricular,"reference":""},{**curricular,"profile":""},{**curricular,"basic_knowledge":["SB"," sb "]},{**curricular,"specific_competencies":[" "]},{**curricular,"mapping_basis":"official_verified"},{**curricular,"assessment_criteria":["x"*301]}):
    call(teacher,bankpath,"POST",{**curr_payload,"curriculum":invalid},422)
curr_item=call(teacher,bankpath,"POST",curr_payload,201)
curr_history=call(teacher,bankpath+f"/{curr_item['id']}/versions")["versions"]
expected_curr={**curricular,"specific_competencies":["CE-CI-1"],"cognitive_processes":["Inferencia CI"],"skill":"Comprensión CI"}
assert curr_history[0]["content"]["curriculum"]==expected_curr
curr_model=call(teacher,composite_path,"POST",{"subject_id":subject,"code":"CI-CURRICULUM","title":"Metadatos curriculares CI","units":[{"title":"Unidad curricular","question_version_ids":[curr_item["version_id"]]}]},201)
curr_model_path=f"/api/teacher/exam-models/versions/{curr_model['version_id']}"
assert call(teacher,curr_model_path)["content"]["questions"][0]["curriculum"]==expected_curr
curr_revised={**expected_curr,"basic_knowledge":["SB-CI-3"],"mapping_basis":"teacher_estimate"}
call(teacher,bankpath+f"/{curr_item['id']}/versions","POST",{**curr_payload,"curriculum":curr_revised,"expected_version":1},201)
curr_history=call(teacher,bankpath+f"/{curr_item['id']}/versions")["versions"]
assert curr_history[0]["content"]["curriculum"]==curr_revised
assert curr_history[1]["content"]["curriculum"]==expected_curr
assert call(teacher,curr_model_path)["content"]["questions"][0]["curriculum"]==expected_curr
curr_copy=call(teacher,bankpath,"POST",{**curr_payload,"title":"Copia curricular CI","curriculum":curr_revised},201)
assert call(teacher,bankpath+f"/{curr_copy['id']}/versions")["versions"][0]["content"]["curriculum"]==curr_revised
legacy_history=call(teacher,bankpath+f"/{bq['id']}/versions")["versions"]
assert legacy_history[-1]["content"].get("curriculum") is None
assert legacy_history[-1]["content"].get("difficulty_basis","unspecified")=="unspecified"
# Difficulty provenance is independent from the technical level.
for invalid in ({"difficulty_basis":"documented","difficulty_reference":" "},{"difficulty_basis":"official_verified"},{"difficulty_reference":"x"*1001}):
    call(teacher,bankpath,"POST",{**curr_payload,**invalid},422)
call(anonymous,bankpath+"/inventory",expected=401)
call(applicator,bankpath+"/inventory",expected=403)
question_inventory_before=call(teacher,bankpath+"/inventory")
difficulty_item=call(teacher,bankpath,"POST",{**curr_payload,"title":"Dificultad documentada CI","difficulty":"advanced","difficulty_basis":"documented","difficulty_reference":" Guía sintética CI, p. 2 "},201)
difficulty_history=call(teacher,bankpath+f"/{difficulty_item['id']}/versions")["versions"]
assert difficulty_history[0]["content"]["difficulty"]=="advanced"
assert difficulty_history[0]["content"]["difficulty_basis"]=="documented"
assert difficulty_history[0]["content"]["difficulty_reference"]=="Guía sintética CI, p. 2"
difficulty_model=call(teacher,composite_path,"POST",{"subject_id":subject,"code":"CI-DIFFICULTY","title":"Dificultad CI","units":[{"title":"Unidad","question_version_ids":[difficulty_item["version_id"]]}]},201)
difficulty_model_path=f"/api/teacher/exam-models/versions/{difficulty_model['version_id']}"
call(teacher,bankpath+f"/{difficulty_item['id']}/versions","POST",{**curr_payload,"difficulty":"basic","difficulty_basis":"teacher_estimate","expected_version":1},201)
difficulty_history=call(teacher,bankpath+f"/{difficulty_item['id']}/versions")["versions"]
assert difficulty_history[0]["content"]["difficulty_basis"]=="teacher_estimate"
assert difficulty_history[0]["content"]["difficulty"]=="basic"
old_difficulty=call(teacher,difficulty_model_path)["content"]["questions"][0]
assert old_difficulty["difficulty"]=="advanced" and old_difficulty["difficulty_basis"]=="documented"
assert old_difficulty["difficulty_reference"]=="Guía sintética CI, p. 2"
question_inventory_after=call(teacher,bankpath+"/inventory")
assert question_inventory_after["counts"]["question_entities"]==question_inventory_before["counts"]["question_entities"]+1
assert question_inventory_after["counts"]["revisions"]==question_inventory_before["counts"]["revisions"]+2
assert sum(g["question_count"] for g in question_inventory_after["groups"])==question_inventory_after["counts"]["question_entities"]
assert any(g["subject_id"]==subject and g["provenance"]=="teacher_original" and g["review_status"]=="draft" for g in question_inventory_after["groups"])
call(anonymous,media_path+"/inventory",expected=401)
call(applicator,media_path+"/inventory",expected=403)
media_inventory_before=call(teacher,media_path+"/inventory")
duplicate_audio=call(teacher,media_path,"POST",{**media_body,"title":"Duplicado binario CI"},201)
assert duplicate_audio["sha256"]==asset["sha256"]
media_inventory_after=call(teacher,media_path+"/inventory")
for key in ("media_count","audio_count"):
    assert media_inventory_after["counts"][key]==media_inventory_before["counts"][key]+1
for key in ("unique_hashes","unique_audio_hashes","reviewed_audio_hashes"):
    assert media_inventory_after["counts"][key]==media_inventory_before["counts"][key]
assert media_inventory_after["duplicates"]["duplicate_records"]==media_inventory_before["duplicates"]["duplicate_records"]+1
assert sum(g["media_count"] for g in media_inventory_after["groups"])==media_inventory_after["counts"]["media_count"]
assert all("payload" not in g and "transcript" not in g for g in media_inventory_after["groups"])
print("Question entity counts, media deduplication and inventory permissions passed",flush=True)

# Portable question packages: round trip, independent approval and provenance retention.
package_export=bankpath+"/packages/export"
package_import=bankpath+"/packages/import"
portable=call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"title":"Paquete autocontenido CI"},201)
portable_review=bankpath+f"/versions/{portable['version_id']}/review"
portable_checks={k:"pass" for k in call(teacher,portable_review)["criteria"]}
export_request={"version_ids":[portable["version_id"]],"rights_confirmed":True}
call(anonymous,package_export,"POST",export_request,401)
call(applicator,package_export,"POST",export_request,403)
call(teacher,package_export,"POST",export_request,422)
call(teacher,portable_review,"POST",{"expected_status":"draft","next_status":"in_review","note":"Revisión paquete CI"})
call(teacher,bankpath+f"/versions/{portable['version_id']}/reviewer","PUT",{"reviewer_id":rev_user["id"]})
call(reviewer,portable_review,"POST",{"expected_status":"in_review","next_status":"validated","note":"Contraste paquete CI","checklist":portable_checks})
package=call(teacher,package_export,"POST",export_request)
assert package["schema_version"]==1 and len(package["questions"])==1
assert package["questions"][0]["correct_index"]==bankq["correct_index"]
assert not {"owner_id","review_status","provenance","version_id"}.intersection(package["questions"][0])
call(teacher,package_export,"POST",{"version_ids":[qvid],"rights_confirmed":True},422)
call(teacher,package_export,"POST",{**export_request,"rights_confirmed":False},422)
call(anonymous,package_import,"POST",package,401)
call(applicator,package_import,"POST",package,403)
before_package=call(teacher,bankpath+"/inventory")["counts"]
for invalid in ({"schema_version":2},{"rights_confirmed":False},{"subject_code":"UNKNOWN-CI"},{"questions":[package["questions"][0],{**package["questions"][0],"correct_index":99}]},{"questions":[{**package["questions"][0],"stimulus_version_id":st["version_id"]}]},{"questions":[{**package["questions"][0],"provenance":"teacher_original"}]}):
    call(teacher,package_import,"POST",{**package,**invalid},422)
assert call(teacher,bankpath+"/inventory")["counts"]==before_package
imported_package=call(teacher,package_import,"POST",package,201)
assert imported_package["imported"]==1 and imported_package["status"]=="draft"
imported_question=imported_package["questions"][0]
imported_detail=call(teacher,bankpath+f"/versions/{imported_question['version_id']}/detail")
assert imported_detail["review_status"]=="draft" and imported_detail["content"]["provenance"]=="imported_unverified"
imported_revision=call(teacher,bankpath+f"/{imported_question['id']}/versions","POST",{**package["questions"][0],"expected_version":1},201)
assert call(teacher,bankpath+f"/versions/{imported_revision['version_id']}/detail")["content"]["provenance"]=="imported_unverified"
print("Portable question package round trip and provenance retention passed",flush=True)

# Round trip for linked content, graphic alternatives and standalone audio.
import copy
def validate_package_question(item):
    vid=item["version_id"]
    path=bankpath+f"/versions/{vid}/review"
    checklist={k:"pass" for k in call(teacher,path)["criteria"]}
    call(teacher,path,"POST",{"expected_status":"draft","next_status":"in_review","note":"Revisión dependencias CI"})
    call(teacher,bankpath+f"/versions/{vid}/reviewer","PUT",{"reviewer_id":rev_user["id"]})
    call(reviewer,path,"POST",{"expected_status":"in_review","next_status":"validated","note":"Validación independiente CI","checklist":checklist})
    return vid
linked_export=bankpath+"/packages/export-linked"
linked_import=bankpath+"/packages/import-linked"
linked_items=[call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"title":"Estímulo portable CI "+str(i),"stimulus_version_id":st["version_id"]},201) for i in range(2)]
linked_versions=[validate_package_question(item) for item in linked_items]
written_item=call(teacher,bankpath,"POST",{"subject_id":subject,"title":"Rúbrica portable CI","prompt":"Explica el texto","type":"open_text","rubric_version_id":rub["version_id"]},201)
linked_versions.append(validate_package_question(written_item))
linked_package=call(teacher,linked_export,"POST",{"version_ids":linked_versions,"rights_confirmed":True})
assert linked_package["schema_version"]==2
assert len(linked_package["stimuli"])==1 and len(linked_package["rubrics"])==1
assert linked_package["questions"][0]["stimulus_key"]==linked_package["questions"][1]["stimulus_key"]
bad_link=copy.deepcopy(linked_package)
bad_link["questions"][0]["stimulus_key"]="missing"
call(teacher,linked_import,"POST",bad_link,422)
linked_result=call(teacher,linked_import,"POST",linked_package,201)
assert linked_result["imported"]==3 and linked_result["stimuli"]==1 and linked_result["rubrics"]==1
details=[call(teacher,bankpath+f"/versions/{item['version_id']}/detail") for item in linked_result["questions"]]
assert all(d["review_status"]=="draft" and d["content"]["provenance"]=="imported_unverified" for d in details)
assert details[0]["content"]["stimulus_version_id"]==details[1]["content"]["stimulus_version_id"]!=st["version_id"]
assert details[2]["content"]["rubric_version_id"]!=rub["version_id"]
assert details[2]["content"]["rubric"]==call(teacher,bankpath+f"/versions/{linked_versions[2]}/detail")["content"]["rubric"]
graphic_package=call(teacher,linked_export,"POST",{"version_ids":[qvid],"rights_confirmed":True})
assert graphic_package["schema_version"]==3 and graphic_package["images"]
bad_graphic=copy.deepcopy(graphic_package)
next(iter(bad_graphic["images"].values()))["sha256"]="0"*64
before_graphic=call(teacher,media_path+"/inventory")["counts"]
call(teacher,linked_import,"POST",bad_graphic,422)
assert call(teacher,media_path+"/inventory")["counts"]==before_graphic
graphic_result=call(teacher,linked_import,"POST",graphic_package,201)
graphic_detail=call(teacher,bankpath+f"/versions/{graphic_result['questions'][0]['version_id']}/detail")
assert graphic_detail["review_status"]=="draft"
assert graphic_detail["content"]["option_image_ids"]!=call(teacher,bankpath+f"/versions/{qvid}/detail")["content"]["option_image_ids"]
audio_export=media_path+"/packages/export"
audio_import=media_path+"/packages/import"
audio_request={"media_ids":[asset["id"]],"rights_confirmed":True}
call(anonymous,audio_export,"POST",audio_request,401)
call(applicator,audio_export,"POST",audio_request,403)
audio_package=call(teacher,audio_export,"POST",audio_request)
assert audio_package["audio"][0]["sha256"]==asset["sha256"]
assert audio_package["audio"][0]["transcript"]==media_body["transcript"]
bad_audio=copy.deepcopy(audio_package)
bad_audio["audio"][0]["sha256"]="0"*64
call(teacher,audio_import,"POST",bad_audio,422)
audio_result=call(teacher,audio_import,"POST",audio_package,201)
assert audio_result["review_status"]=="unreviewed"
assert audio_result["media_ids"][0]!=asset["id"]
assert not call(teacher,media_path+f"/{audio_result['media_ids'][0]}/review")["events"]
call(teacher,audio_export,"POST",{"media_ids":audio_result["media_ids"],"rights_confirmed":True},422)
print("Linked, graphic and standalone audio package round trips passed",flush=True)

# Reconstruct a listening unit without publishing or inheriting review decisions.
listening_draft_path="/api/teacher/exam-drafts/listening-package"
listening_import={"subject_id":subject,"code":"CI-PORTABLE-LISTEN","manifest":{"schema_version":1,"title":"Escucha portable CI","question_positions":[1,0],"audio_positions":[0],"mode":"collective","repetitions":2,"reading_seconds":45,"pause_seconds":15},"question_version_ids":[q["version_id"] for q in linked_result["questions"]],"media_ids":audio_result["media_ids"]}
call(anonymous,listening_draft_path,"POST",listening_import,401)
call(applicator,listening_draft_path,"POST",listening_import,403)
for invalid_positions in ([0,0],[99],[-1]):
    call(teacher,listening_draft_path,"POST",{**listening_import,"manifest":{**listening_import["manifest"],"question_positions":invalid_positions}},422)
call(teacher,listening_draft_path,"POST",{**listening_import,"media_ids":[image_asset["id"]]},422)
listening_result=call(teacher,listening_draft_path,"POST",listening_import,201)
assert listening_result["status"]=="draft"
listening_saved=call(teacher,"/api/teacher/exam-drafts/"+str(listening_result["id"]))
assert listening_saved["revision"]==1
assert listening_saved["payload"]["evaluation"]["mode"]=="training"
listening_unit=listening_saved["payload"]["units"][0]
assert listening_unit["question_version_ids"]==[listening_import["question_version_ids"][i] for i in (1,0)]
assert listening_unit["listening"]=={"mode":"collective","repetitions":2,"reading_seconds":45,"pause_seconds":15,"media_ids":audio_result["media_ids"]}
assert not any(m["code"]==listening_import["code"] for m in call(teacher,"/api/teacher/exam-models")["models"])
print("Portable listening unit draft reconstruction passed",flush=True)

# Whole-exam prevalidation and export through authenticated HTTP.
draft_path="/api/teacher/exam-drafts"
linked=call(teacher,bankpath+"/packages/export-linked","POST",export_request)
whole={"schema_version":1,"code":"CI-WHOLE-PORTABLE","title":"Prueba sintética CI","mode":"training","duration_minutes":45,"show_timer":False,"warning_minutes":[5,1],"package":linked,"units":[{"title":"Unidad CI","question_positions":[0],"points_override":{"0":"2"}}]}
before=call(teacher,bankpath+"/inventory")["counts"]
call(anonymous,draft_path+"/validate-package","POST",whole,401)
call(applicator,draft_path+"/validate-package","POST",whole,403)
preview=call(teacher,draft_path+"/validate-package","POST",whole)
assert preview["persisted"] is False and preview["questions"]==1
assert call(teacher,bankpath+"/inventory")["counts"]==before
created_whole=call(teacher,draft_path+"/import-package","POST",whole,201)
saved_whole=call(teacher,draft_path+"/"+str(created_whole["id"]))
assert saved_whole["payload"]["evaluation"]["show_timer"] is False
assert saved_whole["payload"]["evaluation"]["warning_minutes"]==[5,1]
assert list(saved_whole["payload"]["units"][0]["points_override"].values())==["2"]
# Imported questions must not acquire original validated provenance.
call(teacher,draft_path+"/"+str(created_whole["id"])+"/export-package?expected_revision=1",expected=422)
print("Whole-exam prevalidation, permissions and persisted configuration passed",flush=True)

# A lost finish response must not duplicate a draft, question or stimulus.
guide="/api/teacher/workspace/guide"
current_guide=call(teacher,guide)
revision=call(teacher,guide,"PUT",{"revision":current_guide["revision"],"content":{"items":[{"prompt":"CI"}]}})["revision"]
finish=guide+"/"+str(revision)+"/finish"
sample={**whole,"code":"CI-ATOMIC-GUIDE"}
call(applicator,finish,"POST",sample,403)
saved=call(teacher,finish,"POST",sample,201)
counts_after=call(teacher,bankpath+"/inventory")["counts"]
assert call(teacher,finish,"POST",sample,201)=={"id":saved["id"],"status":"draft","recovered":True}
call(teacher,finish,"POST",{**sample,"title":"Cambio en otra pestaña"},409)
call(teacher,guide,"PUT",{"revision":revision,"content":{}},409)
receipt=call(teacher,guide)
assert receipt["revision"]==revision+1 and receipt["content"]["lastDraftId"]==saved["id"]
assert call(teacher,bankpath+"/inventory")["counts"]==counts_after
print("Guided exam finish, replay and stale workspace checks passed",flush=True)

# Exercise the common quota using a disposable manager, isolated from other fixtures.
quota_staff=call(admin,"/api/admin/teachers","POST",{"idea_id":"ci_quota_manager","email":"quota@example.invalid","roles":["manager"]},201)
quota_client=client()
quota_password=secrets.token_urlsafe(24)
call(quota_client,"/api/teacher/activate","POST",{"code":quota_staff["activation_code"],"password":quota_password})
call(quota_client,"/api/teacher/login","POST",{"idea_id":"ci_quota_manager","password":quota_password})
quota_body={"subject_id":subject,"title":"Borrador de cuota CI","payload":{}}
quota_ids=[call(quota_client,draft_path,"POST",quota_body,201)["id"] for _ in range(99)]
# Two concurrent creation attempts must share the final available slot.
from concurrent.futures import ThreadPoolExecutor
def quota_attempt():
    try:
        req=urllib.request.Request(base+draft_path,data=json.dumps(quota_body).encode(),method="POST",headers={"Content-Type":"application/json"})
        with quota_client.open(req,timeout=30) as response:return response.status,json.load(response)
    except urllib.error.HTTPError as error:return error.code,json.load(error)
with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(lambda _:quota_attempt(),range(2)))
assert sorted(status for status,_ in results)==[201,409],results
quota_ids.extend(result["id"] for status,result in results if status==201)
assert len(call(quota_client,draft_path)["drafts"])==100
quota_before=call(teacher,bankpath+"/inventory")["counts"]
call(quota_client,draft_path+"/import-package","POST",whole,409)
call(quota_client,listening_draft_path,"POST",listening_import,409)
assert call(teacher,bankpath+"/inventory")["counts"]==quota_before
for ident in quota_ids:
    call(quota_client,draft_path+"/"+str(ident)+"?expected_revision=1","DELETE")
assert not call(quota_client,draft_path)["drafts"]
print("Shared draft quota, concurrent last slot and import rejection passed",flush=True)


# Administrative CSV: preview must not write, duplicates must roll back.
csv_path="/api/admin/institution/groups/import-csv"
csv_body={"year_id":year,"csv_text":"nombre;nivel;capacidad;motivo\\nCSV CI A;eso_2;25;\\nCSV CI B;eso_3;26;".replace("\\n","\n")}
before_groups=call(admin,"/api/admin/institution")["groups"]
call(anonymous,csv_path,"POST",csv_body,401)
call(teacher,csv_path,"POST",csv_body,401)
preview_groups=call(admin,csv_path,"POST",csv_body)
assert preview_groups["persisted"] is False and preview_groups["created"]==0 and len(preview_groups["groups"])==2
assert call(admin,"/api/admin/institution")["groups"]==before_groups
created_groups=call(admin,csv_path+"?confirm=true","POST",csv_body)
assert created_groups["created"]==2
call(admin,csv_path+"?confirm=true","POST",csv_body,409)
assert len(call(admin,"/api/admin/institution")["groups"])==len(before_groups)+2
print("Administrative CSV preview, permissions and duplicate rejection passed",flush=True)




print("Difficulty provenance and historical isolation passed",flush=True)
print("Optional curriculum metadata, invalid mappings and immutable snapshots passed",flush=True)


# Declarative profile lifecycle: strict schema, independent review and immutable revisions.
profile_path="/api/teacher/profile-management"
profile_body={"key":"ci-training-profile","title":"Entrenamiento sintético CI","reference_kind":"synthetic_training","structure":{"modes":["training"],"durations":[30,45],"default_duration":30,"listening_modes":["individual"]},"presentation":{"template":"modern"}}
call(anonymous,profile_path,expected=401)
call(applicator,profile_path,expected=403)
for invalid in ({"presentation":{"template":"modern","css":"body{}"}},{"schema_version":2},{"structure":{**profile_body["structure"],"durations":[30,30]}},{"structure":{**profile_body["structure"],"modes":["faithful"]}},{"reference_kind":"historical_reference"}):
    call(teacher,profile_path,"POST",{**profile_body,**invalid},422)
created_profile=call(teacher,profile_path,"POST",profile_body,201)
pid=created_profile["id"]
vid=created_profile["version_id"]
assert created_profile["status"]=="draft"
call(teacher,profile_path,"POST",profile_body,409)
vp=profile_path+f"/versions/{vid}"
revision_path=profile_path+f"/{pid}/versions"
revision_body={"expected_revision":1,"profile":{**profile_body,"title":"Entrenamiento revisado CI"}}
call(other_manager,revision_path,"POST",revision_body,404)
def profile_transition(actor,expected,target,code=200):
    return call(actor,vp+"/status","POST",{"expected_status":expected,"status":target,"note":"Contraste sintético CI"},code)
profile_exam={"subject_id":subject,"code":"CI-PROFILE-SNAPSHOT","title":"Perfil versionado CI","units":[{"title":"Unidad","question_version_ids":[difficulty_item["version_id"]]}],"evaluation":{"mode":"training","duration_minutes":30,"profile_version_id":vid}}
assert not any(x["version_id"]==vid for x in call(teacher,profile_path+"/approved")["profiles"])
call(teacher,composite_path,"POST",profile_exam,422)
profile_transition(teacher,"draft","approved",409)
profile_transition(other_manager,"draft","in_review",403)
profile_transition(teacher,"draft","in_review")
profile_transition(teacher,"in_review","approved",403)
profile_transition(other_manager,"in_review","draft")
profile_transition(teacher,"draft","in_review")
profile_transition(other_manager,"in_review","approved")
assert any(x["version_id"]==vid for x in call(teacher,profile_path+"/approved")["profiles"])
for invalid_policy in ({"mode":"faithful"},{"duration_minutes":60},{"warning_minutes":[5]},{"show_timer":False}):
    call(teacher,composite_path,"POST",{**profile_exam,"evaluation":{**profile_exam["evaluation"],**invalid_policy}},422)
profile_model=call(teacher,composite_path,"POST",profile_exam,201)
profile_model_path=f"/api/teacher/exam-models/versions/{profile_model['version_id']}"
saved_policy=call(teacher,profile_model_path)["content"]["evaluation"]
assert saved_policy["profile_version_id"]==vid and saved_policy["profile_revision"]==1
assert saved_policy["profile"]==profile_body["key"]
assert saved_policy["profile_snapshot"]["title"]==profile_body["title"]

profile_transition(other_manager,"in_review","approved",409)
new_profile=call(teacher,revision_path,"POST",revision_body,201)
call(teacher,revision_path,"POST",revision_body,409)
history=call(teacher,revision_path)["versions"]
assert [x["revision"] for x in history]==[2,1]
assert [x["status"] for x in history]==["draft","approved"]
assert history[1]["content"]["title"]==profile_body["title"]
assert history[0]["version_id"]==new_profile["version_id"]
profile_transition(teacher,"approved","archived")
assert not any(x["version_id"]==vid for x in call(teacher,profile_path+"/approved")["profiles"])
call(teacher,composite_path,"POST",{**profile_exam,"code":"CI-PROFILE-ARCHIVED"},422)
assert call(teacher,profile_model_path)["content"]["evaluation"]==saved_policy
print("Approved profile selection and historical exam snapshot passed",flush=True)

assert [x["status"] for x in call(teacher,vp+"/events")["events"]]==["draft","in_review","draft","in_review","approved","archived"]
print("Declarative profile lifecycle and independent approval passed",flush=True)

# Report exports over authenticated HTTPS, with two distinct owners.
def report_actor(name,role):
    actor=client()
    account=call(admin,"/api/admin/teachers","POST",{"idea_id":name,"email":name+"@example.invalid","roles":[role]},201)
    secret=secrets.token_urlsafe(24)
    call(actor,"/api/teacher/activate","POST",{"code":account["activation_code"],"password":secret})
    call(actor,"/api/teacher/login","POST",{"idea_id":name,"password":secret})
    return actor,account["id"],secret
report_owner,report_owner_id,report_owner_secret=report_actor("ci_report_owner","results")
report_other,report_other_id,report_other_secret=report_actor("ci_report_other","leadership")
report_analyst,report_analyst_id,report_analyst_secret=report_actor("ci_report_analyst","analysis")
# Institutional roles are separate from individual correction and draft ownership.
analysis_path="/api/teacher/analysis/"
for route in ("convocations",f"convocations/{short_cid}",f"convocations/{short_cid}/competencies",f"comparison?exam_version_id={short_exam_vid}","references","references/subjects"):
    call(anonymous,analysis_path+route,expected=401)
    for denied in (applicator,report_owner):
        call(denied,analysis_path+route,expected=403)
    for allowed in (report_analyst,report_other):
        call(allowed,analysis_path+route)
for actor in (report_analyst,report_owner,report_other):
    call(actor,short_path+"/correction",expected=403)
call(report_analyst,"/api/teacher/reports/drafts",expected=403)
for actor in (report_analyst,report_other):
    summary=call(actor,analysis_path+f"convocations/{short_cid}")
    assert summary["suppressed"]
    assert all(summary[k] is None for k in ("registered","submitted","evaluation_complete","global_score_eligible","mean_percent"))
    assert not ({"participants","position","items","corrector_ids"} & summary.keys())
    indicators=call(actor,analysis_path+f"convocations/{short_cid}/competencies")["indicators"]
    assert all(i["suppressed"] and i["eligible"] is None and i["mean_percent"] is None for i in indicators)
print("Institutional role separation and aggregate privacy checks passed",flush=True)
# A comparison must not reconstruct a suppressed result or pool repeated attempts.
comparison=call(report_analyst,analysis_path+f"comparison?exam_version_id={short_exam_vid}")
assert comparison["aggregation"]=="separate_convocations" and comparison["pooled_result"] is None
assert comparison["exam_version_id"]==short_exam_vid
selected=next(c for c in comparison["convocations"] if c["convocation_id"]==short_cid)
assert selected["statistics"]["suppressed"]
assert all(selected["statistics"][k] is None for k in ("registered","submitted","evaluation_complete","global_score_eligible","mean_percent"))
assert not ({"participants","position","items","corrector_ids"} & selected["statistics"].keys())
print("Temporal comparison preserves suppression and does not pool attempts",flush=True)


# External references remain declared, versioned and non-equated.
ref_path=analysis_path+"references"
ref={"schema_version":1,"reference_key":"ci-synthetic-isec","subject_id":subject,"scope":"similar_isec","source_kind":"synthetic","title":"Referencia sintética CI","source":"Datos ficticios de integración","academic_year":"2026-2027","population":"Cohorte ficticia","methodology":"Media descriptiva no equiparada","isec_context":"Contexto ficticio, sin datos personales","scale_label":"Escala sintética","scale_min":"0","scale_max":"100","mean":"65","sample_size":25}
ref_body={"expected_revision":0,"reference":ref}
call(anonymous,ref_path,"POST",ref_body,401)
for denied in (report_analyst,report_owner,applicator):
    call(denied,ref_path,"POST",ref_body,403)
for invalid in ({"isec_context":None},{"academic_year":"2026-2028"},{"mean":"101"},{"scale_max":"0"},{"sample_size":4},{"schema_version":2}):
    call(report_other,ref_path,"POST",{"expected_revision":0,"reference":{**ref,**invalid}},422)
created_ref=call(report_other,ref_path,"POST",ref_body,201)
assert created_ref["revision"]==1 and created_ref["verification"]=="declared_unverified" and created_ref["comparison_enabled"] is False
call(report_other,ref_path,"POST",ref_body,409)
revised_ref=call(report_other,ref_path,"POST",{"expected_revision":1,"reference":{**ref,"mean":"70"}},201)
assert revised_ref["revision"]==2
for actor in (report_analyst,report_other):
    listing=call(actor,ref_path+f"?subject_id={subject}")
    assert listing["comparison_enabled"] is False
    current=next(r for r in listing["references"] if r["reference_key"]==ref["reference_key"])
    assert current["revision"]==2 and current["content"]["verification"]=="declared_unverified"
    history=call(actor,ref_path+"/"+ref["reference_key"]+"/history")["references"]
    assert [r["revision"] for r in history]==[2,1]
    assert [r["content"]["mean"] for r in history]==["70","65"]
call(report_owner,ref_path+"/"+ref["reference_key"]+"/history",expected=403)
print("External reference validation, permissions, immutable revisions and non-equating passed",flush=True)

rp="/api/teacher/reports/"
body={"request":{"convocation_id":short_cid,"recipient":"etcp","purpose":"Contraste sintético de comprensión & expresión"},"actions":[{"need":"Lectura","action":"Refuerzo de comprensión","responsible":"Departamento","deadline":"2027-01-30","indicator":"Seguimiento","target":"80 %","review":"Revisión final"}]}
call(anonymous,rp+"drafts",expected=401)
call(applicator,rp+"drafts",expected=403)
saved_report=call(report_owner,rp+"drafts","POST",body,201)
assert saved_report["revision"]==1 and saved_report["content"]["report"]["statistics"]["suppressed"]
dp=rp+"drafts/"+str(saved_report["id"])
assert call(report_other,rp+"drafts")["drafts"]==[]
call(report_other,dp,expected=404)
from zipfile import ZipFile
from xml.etree import ElementTree as ET
for fmt,mime in (("pdf","application/pdf"),("docx","application/vnd.openxmlformats-officedocument.wordprocessingml.document")):
    url=dp+"/"+fmt+"?expected_revision=1"
    call(anonymous,url,expected=401)
    call(applicator,url,expected=403)
    call(report_other,url,expected=404)
    call(report_owner,dp+"/"+fmt+"?expected_revision=2",expected=409)
    with report_owner.open(base+url,timeout=15) as result:
        assert result.headers.get_content_type()==mime
        assert result.headers["Cache-Control"]=="no-store"
        data=result.read()
    if fmt=="pdf":
        text=" ".join(page.extract_text() for page in PdfReader(BytesIO(data)).pages)
    else:
        with ZipFile(BytesIO(data)) as z:
            assert z.testzip() is None
            text=" ".join(ET.fromstring(z.read("word/document.xml")).itertext())
    text=" ".join(text.split())
    for phrase in ("Contraste sintético de comprensión & expresión","Datos suprimidos por privacidad.","Refuerzo de comprensión","ETCP","2027-01-30"):
        assert phrase in text,(fmt,phrase)
    assert "evidence_token" not in text
    assert "Inscritos:" not in text
call(report_other,dp,"PUT",{**body,"expected_revision":1},404)
call(report_other,dp,"DELETE",expected=404)
updated=call(report_owner,dp,"PUT",{**body,"expected_revision":1})
assert updated["revision"]==2
for fmt in ("pdf","docx"):
    call(report_owner,dp+"/"+fmt+"?expected_revision=1",expected=409)
# Exercise the maximum number of improvement actions and multi-page PDF output.
long_actions=[{"need":"Necesidad sintética "+str(n),"action":("Refuerzo de comprensión y expresión. "*12)+f" FIN-ACTUACION-{n:02d}","responsible":"Departamento","deadline":"2027-01-30","indicator":"Seguimiento","target":"80 %","review":"Revisión final"} for n in range(1,21)]
extended=call(report_owner,dp,"PUT",{**body,"actions":long_actions,"expected_revision":2})
assert extended["revision"]==3
for fmt in ("pdf","docx"):
    with report_owner.open(base+dp+"/"+fmt+"?expected_revision=3",timeout=30) as result:
        data=result.read()
    if fmt=="pdf":
        pages=PdfReader(BytesIO(data)).pages
        assert len(pages)>1
        for number,page in enumerate(pages,1):
            page_text=page.extract_text()
            assert "SIMULADOR" in page_text and "NO OFICIAL" in page_text
            assert f"Página {number}" in page_text
        text=" ".join(page.extract_text() for page in pages)
    else:
        with ZipFile(BytesIO(data)) as z:
            assert z.testzip() is None
            text=" ".join(ET.fromstring(z.read("word/document.xml")).itertext())
    for n in range(1,21):
        assert f"FIN-ACTUACION-{n:02d}" in text,(fmt,n)
print("Multi-page report and maximum action count checks passed",flush=True)
# Revocation invalidates every active session; re-login alone cannot restore removed privileges.
second_report_session=client()
call(second_report_session,"/api/teacher/login","POST",{"idea_id":"ci_report_owner","password":report_owner_secret})
assert call(second_report_session,dp)["revision"]==3
call(admin,f"/api/admin/teachers/{report_owner_id}/permissions","PUT",{"enabled":True,"roles":["analysis"]})
for actor in (report_owner,second_report_session):
    call(actor,"/api/teacher/me",expected=401)
    for route in (rp+"drafts",dp,dp+"/pdf?expected_revision=3",dp+"/docx?expected_revision=3"):
        call(actor,route,expected=401)
call(report_owner,"/api/teacher/login","POST",{"idea_id":"ci_report_owner","password":report_owner_secret})
call(report_owner,analysis_path+"convocations")
for route in (rp+"drafts",dp,dp+"/pdf?expected_revision=3",dp+"/docx?expected_revision=3"):
    call(report_owner,route,expected=403)
call(report_owner,dp,"PUT",{**body,"expected_revision":3},403)
call(report_owner,dp,"DELETE",expected=403)
call(admin,f"/api/admin/teachers/{report_owner_id}/permissions","PUT",{"enabled":True,"roles":["results"]})
call(report_owner,"/api/teacher/me",expected=401)
call(report_owner,"/api/teacher/login","POST",{"idea_id":"ci_report_owner","password":report_owner_secret})
assert call(report_owner,dp)["revision"]==3
call(admin,f"/api/admin/teachers/{report_other_id}/permissions","PUT",{"enabled":False,"roles":["leadership"]})
call(report_other,analysis_path+"convocations",expected=401)
call(report_other,rp+"drafts",expected=401)
call(report_other,"/api/teacher/login","POST",{"idea_id":"ci_report_other","password":report_other_secret},401)
print("Report role revocation, multiple sessions and disabled leadership checks passed",flush=True)
call(report_owner,dp,"DELETE")
call(report_owner,dp,expected=404)
print("Authenticated report export, ownership, revision and suppression checks passed",flush=True)

# Verify expiry and logout against real persisted sessions over HTTPS.
import hashlib
def session_cookie(opener,name):
    jars=[handler.cookiejar for handler in opener.handlers if isinstance(handler,urllib.request.HTTPCookieProcessor)]
    cookies=[cookie for jar in jars for cookie in jar if cookie.name==name]
    assert len(cookies)==1, name
    cookie=cookies[0]
    assert cookie.secure and cookie.has_nonstandard_attr("HttpOnly")
    assert cookie.get_nonstandard_attr("SameSite").lower()=="strict"
    return cookie
def expire_session(opener,name,table):
    cookie=session_cookie(opener,name)
    assert table in ("teacher_sessions","admin_sessions")
    token_hash=hashlib.sha256(cookie.value.encode()).hexdigest()
    ci_sql(f"UPDATE {table} SET expires_at=now()-interval '1 second' WHERE token_hash='{token_hash}'")
    return cookie
expired_teacher=client()
call(expired_teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password})
assert session_cookie(expired_teacher,"ppdd_teacher").path=="/api/teacher"
expire_session(expired_teacher,"ppdd_teacher","teacher_sessions")
call(expired_teacher,"/api/teacher/me",expected=401)
call(teacher,"/api/teacher/me")
call(expired_teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password})
call(expired_teacher,"/api/teacher/me")
call(expired_teacher,"/api/teacher/logout","POST",{})
call(expired_teacher,"/api/teacher/me",expected=401)
call(teacher,"/api/teacher/me")
expired_admin=client()
call(expired_admin,"/api/admin/login","POST",{"username":"admin","password":pw})
assert session_cookie(expired_admin,"ppdd_admin").path=="/api/admin"
expire_session(expired_admin,"ppdd_admin","admin_sessions")
call(expired_admin,"/api/admin/me",expected=401)
call(admin,"/api/admin/me")
call(admin,"/api/teacher/me",expected=401)
call(teacher,"/api/admin/me",expected=401)
call(teacher,"/api/student/me",expected=401)
call(admin,"/api/student/me",expected=401)
print("Session expiration, cookie attributes, isolated logout and namespace separation verified",flush=True)

# Educational grade integration: use separate fixtures to preserve legacy flow.
grade_path=f"/api/admin/institution/groups/{group}/grade"
call(teacher,grade_path,"PUT",{"grade_code":"eso_2"},401)
call(admin,grade_path,"PUT",{"grade_code":"invalid"},422)
call(admin,grade_path,"PUT",{"grade_code":"eso_2"})
assert next(g for g in call(admin,"/api/admin/institution")["groups"] if g["id"]==group)["grade_code"]=="eso_2"
call(admin,grade_path,"PUT",{"grade_code":"eso_4"},409)
grade_question=call(teacher,bankpath,"POST",{**bankq,"subject_id":subject,"title":"Nivel educativo CI","grade_code":"eso_2"},201)
assert any(q["id"]==grade_question["id"] for q in call(teacher,bankpath+"?grade_code=eso_2&search=Nivel%20educativo%20CI")["questions"])
assert not call(teacher,bankpath+"?grade_code=primary_4&search=Nivel%20educativo%20CI")["questions"]
call(teacher,bankpath+"?grade_code=invalid",expected=422)
grade_model_body={"subject_id":subject,"code":"CI-GRADE-CHECK","title":"Nivel educativo CI","grade_code":"eso_2","units":[{"title":"Unidad","question_version_ids":[grade_question["version_id"]]}]}
call(teacher,"/api/teacher/exam-models/composite","POST",{**grade_model_body,"grade_code":"primary_4"},422)
grade_model=call(teacher,"/api/teacher/exam-models/composite","POST",grade_model_body,201)
assert call(teacher,f"/api/teacher/exam-models/versions/{grade_model['version_id']}")["content"]["grade_code"]=="eso_2"
grade_group=call(admin,"/api/admin/institution/groups","POST",{"year_id":year,"name":"4 Primaria nivel CI","capacity":25,"grade_code":"primary_4"},201)["id"]
grade_cid=call(teacher,"/api/teacher/convocations","POST",{**payload,"group_id":grade_group,"title":"Nivel incompatible CI"},201)["id"]
call(teacher,f"/api/teacher/convocations/{grade_cid}/exam-version","PUT",{"exam_version_id":grade_model["version_id"]},422)
grade_row=next(v for v in call(teacher,"/api/teacher/convocations")["convocations"] if v["id"]==grade_cid)
assert grade_row["academic_start_year"]==2026 and grade_row["grade_code"]=="primary_4"
call(teacher,"/api/teacher/campaigns","POST",{"title":"Campaña incompatible CI","exam_version_id":grade_model["version_id"],"groups":[{"group_id":grade_group,"scheduled_at":payload["scheduled_at"]}]},422)
call(teacher,f"/api/teacher/convocations/{grade_cid}/cancel","POST",{})
print("Educational grade integration checks passed")

call(admin,f"/api/admin/teachers/{teacher_id}/permissions","PUT",{"enabled":False,"roles":["manager"]})
call(teacher,"/api/teacher/me",expected=401)
call(teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password},401)
call(admin,"/api/admin/logout","POST",{})
call(admin,"/api/admin/me",expected=401)
# Audit evidence is inspected in the disposable database, never printed.
audit_text=ci_sql("SELECT event FROM security_audit ORDER BY id")
for secret in (pw,password,limited_pw,student_password,report_owner_secret,report_other_secret):
    assert secret and secret not in audit_text,"Credential present in audit"
for event in ("admin_login","admin_logout","teacher_permissions_changed:","credentials_generated:","distribution_sheet_downloaded:","correction_validated:","correction_reopened:","report_draft_created:","report_draft_exported:pdf:","report_draft_exported:docx:","report_draft_deleted:"):
    assert any(line.startswith(event) for line in audit_text.splitlines()),"Missing audit event: "+event
print("Audit credential minimization and critical event coverage passed",flush=True)
print("Security integration flow passed")

