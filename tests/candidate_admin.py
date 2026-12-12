"""Disposable candidate only. No real accounts or recovery artifacts."""
import http.cookiejar
import json
import secrets
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

base, ca = sys.argv[1:3]
ctx = ssl.create_default_context(cafile=ca)

def client():
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

def call(c, path, method="GET", body=None, expected=200):
    req = urllib.request.Request(base + path, method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with c.open(req, timeout=15) as response:
            status, result = response.status, json.load(response)
    except urllib.error.HTTPError as error:
        status = error.code
        result = json.load(error)
    assert status == expected, (method, path, status, expected)
    return result

def console(code, *values):
    proc = subprocess.run(["docker", "compose", "exec", "-T", "backend",
                           "python", "-c", code],
                          input=json.dumps(values), text=True, capture_output=True,
                          timeout=60, check=False)
    assert proc.returncode == 0, "Console setup failed"

admin, anon = client(), client()
password = secrets.token_urlsafe(32)
login = {"username": "admin", "password": password}
assert not call(anon, "/api/admin/status")["configured"]
# Actual console functions; only interactive input is substituted.
console("""import json,sys,bootstrap
from unittest.mock import patch
v=json.load(sys.stdin)
with patch('builtins.input',side_effect=['admin']), patch.object(bootstrap,'getpass',side_effect=['admin',v[0],v[0]]):
    bootstrap.main()
""", password)
assert not call(anon, "/api/admin/status")["configured"]
call(admin, "/api/admin/login", "POST", login, 403)
console("""import json,sys,recovery,stat
from pathlib import Path
from unittest.mock import patch
v=json.load(sys.stdin)
p=Path('/tmp/candidate-admin-recovery.pdf')
try:
    with patch('builtins.input',return_value='Pregunta sintetica CI'), patch.object(recovery,'getpass',side_effect=[v[0],v[1]]):
        recovery.enroll(str(p))
    assert p.read_bytes().startswith(b'%PDF')
    assert stat.S_IMODE(p.stat().st_mode)==0o600
    with recovery.psycopg.connect() as conn:
        assert conn.execute('SELECT count(*) FROM recovery_codes').fetchone()[0]==25
finally:
    p.unlink(missing_ok=True)
""", password, secrets.token_urlsafe(24))
assert call(anon, "/api/admin/status")["configured"]
call(admin, "/api/admin/login", "POST", login)
call(admin, "/api/admin/me")
call(anon, "/api/admin/institution", expected=401)
call(admin, "/api/admin/institution", "PUT", {"name":"Centro ficticio candidata","code":"","locality":"","province":"","contact_email":""})
assert call(admin, "/api/admin/institution")["institution"]["name"] == "Centro ficticio candidata"
year=call(admin,"/api/admin/institution/years","POST",{"start_year":2026},201)["id"]
call(admin,f"/api/admin/institution/years/{year}/activate","PUT")
call(admin,"/api/admin/institution/groups","POST",{"year_id":year,"name":"2 ESO candidata","capacity":33},201)
for role in ("manager","applicator","corrector"):
    teacher=client()
    secret=secrets.token_urlsafe(24)
    identifier="candidate_"+role
    record=call(admin,"/api/admin/teachers","POST",{"idea_id":identifier,"email":identifier+"@example.invalid","roles":[role]},201)
    activation={"code":record["activation_code"],"password":secret}
    call(teacher,"/api/teacher/activate","POST",activation)
    call(anon,"/api/teacher/activate","POST",activation,400)
    call(teacher,"/api/teacher/login","POST",{"idea_id":identifier,"password":secret})
    assert call(teacher,"/api/teacher/me")["roles"]==[role]
    call(teacher,"/api/teacher/spaces/"+role)
    for other in ("manager","applicator","corrector"):
        if other!=role:
            call(teacher,"/api/teacher/spaces/"+other,expected=403)
    call(teacher,"/api/admin/institution",expected=401)
    call(admin,f"/api/admin/teachers/{record['id']}/permissions","PUT",{"enabled":True,"roles":["manager","applicator"]})
    call(teacher,"/api/teacher/me",expected=401)
    call(teacher,"/api/teacher/login","POST",{"idea_id":identifier,"password":secret})
    call(teacher,"/api/teacher/spaces/manager")
    call(teacher,"/api/teacher/spaces/applicator")
    call(teacher,"/api/teacher/spaces/corrector",expected=403)
    call(admin,f"/api/admin/teachers/{record['id']}/permissions","PUT",{"enabled":False,"roles":["manager","applicator"]})
    call(teacher,"/api/teacher/me",expected=401)
# A separate enabled manager and applicator prepare an original synthetic exam.
actors = {}
for role in ("manager", "applicator"):
    actor = client()
    secret = secrets.token_urlsafe(24)
    identifier = "exam_" + role
    record = call(admin, "/api/admin/teachers", "POST", {"idea_id":identifier,"email":identifier+"@example.invalid","roles":[role]}, 201)
    call(actor, "/api/teacher/activate", "POST", {"code":record["activation_code"],"password":secret})
    call(actor, "/api/teacher/login", "POST", {"idea_id":identifier,"password":secret})
    actors[role] = (actor, record["id"])
manager, _ = actors["manager"]
applicator, applicator_id = actors["applicator"]
catalog = call(manager, "/api/teacher/convocations/catalog")
subject = catalog["subjects"][0]["id"]
group = catalog["groups"][0]["id"]
models = call(manager, "/api/teacher/exam-models")["models"]
model = next(m for m in models if m["subject_id"] == subject)
other = next(m for m in models if m["subject_id"] != subject)
from datetime import datetime, timedelta, timezone
payload = {"group_id":group,"subject_id":subject,"title":"Simulacro original candidata","part":"Parte 1","scheduled_at":(datetime.now(timezone.utc)+timedelta(days=1)).isoformat(),"duration_minutes":60}
call(anon, "/api/teacher/convocations", "POST", payload, 401)
cid = call(manager, "/api/teacher/convocations", "POST", payload, 201)["id"]
path = f"/api/teacher/convocations/{cid}"
call(manager, path+"/exam-version", "PUT", {"exam_version_id":other["version_id"]}, 422)
call(manager, path+"/exam-version", "PUT", {"exam_version_id":model["version_id"]})
call(manager, path+"/visual-template", "PUT", {"visual_template":"invalid"}, 422)
call(manager, path+"/visual-template", "PUT", {"visual_template":"classic"})
call(manager, path+"/open", "POST", {}, 409)
call(manager, path+"/applicators", "PUT", {"teacher_ids":[applicator_id]})
call(applicator, path+"/visual-template", "PUT", {"visual_template":"modern"}, 403)
configured = next(x for x in call(manager, "/api/teacher/convocations")["convocations"] if x["id"] == cid)
assert configured["visual_template"] == "classic"
assert configured["exam_version_id"] == model["version_id"]
print("Candidate exam preparation and template authorization passed")
# Generate actual credentials in memory, never export or log them.
request = urllib.request.Request(base + path + "/credentials",
    data=json.dumps({"count":33}).encode(), method="POST",
    headers={"Content-Type":"application/json"})
with manager.open(request,timeout=15) as response:
    assert response.headers.get_content_type()=="application/pdf"
    pdf=response.read()
    assert pdf.startswith(b"%PDF")
assert len(call(manager,path+"/participants")["participants"])==33
assert len(call(applicator,path+"/participants")["participants"])==33
call(anon,path+"/participants",expected=401)
call(manager,path+"/participants/1/distributed","PUT",{"distributed":True})
call(manager,path+"/credentials","POST",{"count":33},409)
call(applicator,path+"/open","POST",{})
assert call(applicator,path+"/supervision")["status"]=="open"
call(manager,path+"/visual-template","PUT",{"visual_template":"modern"},404)
assert next(x for x in call(manager,"/api/teacher/convocations")["convocations"] if x["id"]==cid)["visual_template"]=="classic"
print("Candidate credentials, participant preparation and opening passed")
# Exercise real pupil sessions with credentials extracted only in memory.
from io import BytesIO
from pypdf import PdfReader
import re
reader = PdfReader(BytesIO(pdf))
assert len(reader.pages)==5
card_text = reader.pages[0].extract_text()
passwords = re.findall(r"Clave: ([A-Za-z0-9_-]+)", card_text)
assert len(passwords)>=2
student, second = client(), client()
def pupil_login(position):
    return {"convocation":f"SIM-{cid}","username":f"SIM{cid}-{position:02d}","password":passwords[position-1]}
call(anon,"/api/student/login","POST",{**pupil_login(1),"password":"invalid-credential-123"},401)
call(anon,"/api/student/me",expected=401)
call(student,"/api/student/login","POST",pupil_login(1))
assert call(student,"/api/student/me")["visual_template"]=="classic"
exam=call(student,"/api/student/exam")
assert len(exam["questions"])==2
assert all(set(q)=={"id","type","prompt","options"} for q in exam["questions"])
qid=exam["questions"][0]["id"]
call(student,"/api/student/answers/"+qid,"PUT",{"choice":0,"review":True})
call(student,"/api/student/answers/"+qid,"PUT",{"choice":99,"review":False},422)
call(student,"/api/student/heartbeat","POST",{})
call(second,"/api/student/login","POST",pupil_login(2))
assert qid not in call(second,"/api/student/exam")["answers"]
call(applicator,path+"/participants/1/lock","PUT",{"locked":True})
call(student,"/api/student/exam",expected=401)
call(applicator,path+"/participants/1/lock","PUT",{"locked":False})
call(student,"/api/student/login","POST",pupil_login(1))
assert call(student,"/api/student/exam")["answers"][qid]=={"choice":0,"review":True}
stats=call(applicator,path+"/supervision")["participants"][0]
assert stats["started_at"] and stats["effective_deadline"]
assert abs((datetime.fromisoformat(stats["effective_deadline"].replace("Z","+00:00"))-datetime.fromisoformat(stats["started_at"].replace("Z","+00:00"))).total_seconds()-stats["assigned_seconds"])<1
call(student,"/api/student/submit","POST",{})
call(student,"/api/student/answers/"+qid,"PUT",{"choice":1},409)
assert call(applicator,path+"/supervision")["participants"][0]["finish_reason"]=="voluntary"
print("Candidate pupil session passed")
# The second pupil exercises interruption, reconnection and authorized closing.
call(second,"/api/student/answers/"+qid,"PUT",{"choice":1})
before=call(applicator,path+"/supervision")["participants"][1]
paused=call(applicator,path+"/participants/2/pause","POST",{"reason":"computer"})
assert paused["remaining_seconds"]>0
call(second,"/api/student/exam",expected=401)
call(second,"/api/student/login","POST",pupil_login(2),409)
call(applicator,path+"/participants/2/pause","POST",{"reason":"computer"},409)
resume_body={"interruption_id":paused["interruption_id"],"compensation_seconds":0}
resumed=call(applicator,path+"/participants/2/resume","POST",resume_body)
assert resumed["awaiting_reconnection"]
call(applicator,path+"/close","POST",{},409)
call(applicator,path+"/admission/close","POST",{})
call(second,"/api/student/login","POST",pupil_login(2))
after=call(applicator,path+"/supervision")["participants"][1]
assert after["started_at"]==before["started_at"]
assert after["resume_remaining_seconds"] is None
assert call(second,"/api/student/exam")["answers"][qid]["choice"]==1
call(second,"/api/student/submit","POST",{})
call(applicator,path+"/close","POST",{})
assert call(applicator,path+"/supervision")["status"]=="closed"
call(student,"/api/student/exam",expected=401)
call(second,"/api/student/exam",expected=401)
print("Candidate closing and interruption passed")
# Independent corrector, with explicit assignment and idempotent scoring.
corrector=client()
cor_pw=secrets.token_urlsafe(24)
cor=call(admin,"/api/admin/teachers","POST",{"idea_id":"exam_corrector","email":"exam_corrector@example.invalid","roles":["corrector"]},201)
call(corrector,"/api/teacher/activate","POST",{"code":cor["activation_code"],"password":cor_pw})
call(corrector,"/api/teacher/login","POST",{"idea_id":"exam_corrector","password":cor_pw})
call(corrector,path+"/correction",expected=404)
call(manager,path+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
assert call(manager,path+"/correctors")["teacher_ids"]==[cor["id"]]
call(applicator,path+"/correction",expected=403)
call(anon,path+"/correction",expected=401)
call(corrector,path+"/correction/run","POST",{})
result=call(corrector,path+"/correction")
assert result["corrected"]
assert result["participants"][0]["score"]==1
assert result["participants"][1]["score"]==0
assert result["participants"][2]["score"] is None
assert {i["status"] for i in result["participants"][0]["items"]}=={"correct","omitted"}
assert {i["status"] for i in result["participants"][1]["items"]}=={"incorrect","omitted"}
assert all(p["score"] is None for p in result["participants"][2:])
assert call(corrector,path+"/correction/run","POST",{})["already_exists"]
print("Candidate automatic correction passed")




print("Candidate administrator bootstrap, recovery enrollment and teacher management passed")
