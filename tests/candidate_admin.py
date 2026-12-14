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
recovery_answer = secrets.token_urlsafe(24)
recovery_codes = [secrets.token_hex(16) for _ in range(25)]
console("""import json,sys,recovery,stat
from pathlib import Path
from unittest.mock import patch
v=json.load(sys.stdin)
p=Path('/tmp/candidate-admin-recovery.pdf')
try:
    with patch('builtins.input',return_value='Pregunta sintetica CI'), patch.object(recovery,'getpass',side_effect=[v[0],v[1]]), patch.object(recovery,'make_codes',return_value=v[2]):
        recovery.enroll(str(p))
    assert p.read_bytes().startswith(b'%PDF')
    assert stat.S_IMODE(p.stat().st_mode)==0o600
    with recovery.psycopg.connect() as conn:
        assert conn.execute('SELECT count(*) FROM recovery_codes').fetchone()[0]==25
finally:
    p.unlink(missing_ok=True)
""", password, recovery_answer, recovery_codes)
assert call(anon, "/api/admin/status")["configured"]
call(admin, "/api/admin/login", "POST", login)
call(admin, "/api/admin/me")
# Real recovery transaction; only console input and fixture code generation
# are substituted. Never print codes or passwords to CI logs.
second_admin=client()
call(second_admin,"/api/admin/login","POST",login)
new_secret=secrets.token_urlsafe(32)
console("""import json,sys,recovery
from unittest.mock import patch
v=json.load(sys.stdin)
def rejected(inputs):
    try:
        with patch.object(recovery,'getpass',side_effect=inputs):
            recovery.recover()
    except SystemExit as error:
        assert str(error)=="Recuperación rechazada"
    else:
        raise AssertionError("Invalid recovery accepted")
rejected(["incorrect-answer",v[1]])
rejected([v[0],"0"*32])
with recovery.psycopg.connect() as conn:
    assert conn.execute("SELECT count(*) FROM recovery_codes WHERE used_at IS NOT NULL").fetchone()[0]==0
    assert conn.execute("SELECT count(*) FROM admin_sessions").fetchone()[0]>=2
with patch.object(recovery,'getpass',side_effect=[v[0],v[1],v[2],v[2]]):
    recovery.recover()
with recovery.psycopg.connect() as conn:
    assert conn.execute("SELECT count(*) FROM recovery_codes WHERE used_at IS NOT NULL").fetchone()[0]==1
    assert conn.execute("SELECT count(*) FROM admin_sessions").fetchone()[0]==0
    assert conn.execute("SELECT count(*) FROM security_audit WHERE event='password_recovered'").fetchone()[0]==1
rejected([v[0],v[1]])
""",recovery_answer,recovery_codes[0],new_secret)
call(admin,"/api/admin/me",expected=401)
call(second_admin,"/api/admin/me",expected=401)
call(admin,"/api/admin/login","POST",{"username":"admin","password":new_secret})
call(admin,"/api/admin/me")
console("""import json,sys,recovery
v=json.load(sys.stdin)
with recovery.psycopg.connect() as conn:
    row=conn.execute("SELECT password_hash FROM admin_credentials WHERE id=1").fetchone()
    assert recovery.verify(row[0],v[1]) and not recovery.verify(row[0],v[0])
    assert conn.execute("SELECT count(*) FROM recovery_codes WHERE used_at IS NULL").fetchone()[0]==24
""",password,new_secret)
password=new_secret
login={"username":"admin","password":password}
print("Candidate administrator recovery and one-use code passed",flush=True)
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

# Whole exam import: real HTTPS, real PostgreSQL, synthetic fixtures only.
from pathlib import Path
from copy import deepcopy
package_path="/api/teacher/exam-drafts/import-package"
examples=Path(__file__).resolve().parents[1]/"examples"/"portable-exams"
def import_counts():
    result=subprocess.run(["docker","compose","exec","-T","backend","python","-c",
        "import psycopg,json; c=psycopg.connect(); print(json.dumps([c.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ('bank_questions','bank_question_versions','bank_stimuli','bank_stimulus_versions','rubrics','rubric_versions','bank_media','exam_drafts','exam_models','exam_versions','security_audit')]))"],
        capture_output=True,text=True,check=True,timeout=60)
    return json.loads(result.stdout)
for language in ("len","mat","eng","fra"):
    fixture=json.loads((examples/(language+".json")).read_text(encoding="utf-8"))
    before=import_counts()
    call(anon,package_path,"POST",fixture,401)
    call(applicator,package_path,"POST",fixture,403)
    invalid=deepcopy(fixture)
    invalid["units"][0]["question_positions"]=[0,0]
    call(manager,package_path,"POST",invalid,422)
    # This passes manifest checks but fails compose_units AFTER inserting content.
    invalid=deepcopy(fixture)
    invalid["package"]["stimuli"]={"common":{"title":"Texto común","text":"Texto común diferente"}}
    invalid["package"]["questions"][0]["stimulus_key"]="common"
    invalid["units"][0]["stimulus_key"]="common"
    call(manager,package_path,"POST",invalid,422)
    assert import_counts()==before, "Rejected import left database changes"
    result=call(manager,package_path,"POST",fixture,201)
    assert result["status"]=="draft" and result["question_count"]==2 and result["unit_count"]==1
    draft=call(manager,"/api/teacher/exam-drafts/"+str(result["id"]))
    assert draft["revision"]==1 and draft["payload"]["code"]==fixture["code"]
    assert len(draft["payload"]["units"][0]["question_version_ids"])==2
    assert import_counts()[:2]==[before[0]+2,before[1]+2]
    after=import_counts()
    assert after[4:6]==[before[4]+1,before[5]+1]
    assert after[7]==before[7]+1 and after[8:10]==before[8:10]
    console("""import json,sys,psycopg
ids=json.load(sys.stdin)[0]
with psycopg.connect() as c:
    rows=c.execute("SELECT review_status,content FROM bank_question_versions WHERE id=ANY(%s) ORDER BY id",(ids,)).fetchall()
    assert len(rows)==2 and all(r[0]=="draft" and r[1]["provenance"]=="imported_unverified" for r in rows)
    assert rows[0][1]["correct_index"]==0 and rows[1][1]["rubric"]["criteria"]
""",draft["payload"]["units"][0]["question_version_ids"])
    print("Portable exam import and rollback verified:",language,flush=True)

# Round-trip generated Office templates and ZIP through the real teacher ingress.
import io,zipfile,urllib.error
def binary_call(actor,path,expected,raw=None,mime=None):
    req=urllib.request.Request(base+path,data=raw,method="POST" if raw is not None else "GET",
        headers={"Content-Type":mime} if mime else {})
    try:
        with actor.open(req,timeout=60) as response:
            assert response.status==expected,(path,response.status,expected)
            return response.read()
    except urllib.error.HTTPError as error:
        assert error.code==expected,(path,error.code,expected)
        return error.read()
for ext,mime in (("xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
                 ("docx","application/vnd.openxmlformats-officedocument.wordprocessingml.document")):
    template="/api/teacher/exam-drafts/"+ext+"-template?subject_code=MAT"
    endpoint="/api/teacher/exam-drafts/import-"+ext
    before=import_counts()
    binary_call(anon,template,401)
    binary_call(applicator,template,403)
    raw=binary_call(manager,template,200)
    assert raw.startswith(b"PK")
    binary_call(anon,endpoint,401,raw,mime)
    binary_call(applicator,endpoint,403,raw,mime)
    binary_call(manager,endpoint,422,b"not a document",mime)
    assert import_counts()==before
    imported=json.loads(binary_call(manager,endpoint,201,raw,mime))
    assert imported["status"]=="draft" and imported["question_count"]==2
    draft=call(manager,"/api/teacher/exam-drafts/"+str(imported["id"]))
    assert draft["payload"]["code"]=="DEMO-"+ext.upper()
    assert import_counts()[7]==before[7]+1
    print("Office template round-trip verified:",ext,flush=True)
fixture=json.loads((examples/"mat.json").read_text(encoding="utf-8"))
fixture["code"]="DEMO-ZIP-01"
def make_zip(entries):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,value in entries:z.writestr(name,value)
    return buf.getvalue()
endpoint="/api/teacher/exam-drafts/import-zip"
manifest=json.dumps(fixture)
raw=make_zip([("exam.json",manifest)])
before=import_counts()
binary_call(anon,endpoint,401,raw,"application/zip")
binary_call(applicator,endpoint,403,raw,"application/zip")
for entries in ([("exam.json",manifest),("../escape",b"x")],[("exam.json",manifest),("media/unused.png",b"x")],[("wrong.json",manifest)]):
    binary_call(manager,endpoint,422,make_zip(entries),"application/zip")
assert import_counts()==before
imported=json.loads(binary_call(manager,endpoint,201,raw,"application/zip"))
assert imported["status"]=="draft" and imported["question_count"]==2
assert import_counts()[7]==before[7]+1
print("ZIP exam import and rejected archive rollback verified",flush=True)
# Real synthetic PCM audio and PNG, referenced by the portable manifest.
import hashlib,wave,struct,zlib
audio_buf=io.BytesIO()
with wave.open(audio_buf,"wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b"\0\0"*8000)
audio_bytes=audio_buf.getvalue()
def png_chunk(kind,data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
image_bytes=b"\x89PNG\r\n\x1a\n"+png_chunk(b"IHDR",struct.pack(">IIBBBBB",2,2,8,2,0,0,0))+png_chunk(b"IDAT",zlib.compress(b"\0"+b"\xff\0\0"*2+b"\0"+b"\xff\0\0"*2))+png_chunk(b"IEND",b"")
fixture=json.loads((examples/"eng.json").read_text(encoding="utf-8"))
fixture["code"]="DEMO-ZIP-MEDIA"
fixture["package"]["schema_version"]=3
fixture["package"]["images"]={"pic":{"file":"media/pic.png","mime_type":"image/png","sha256":hashlib.sha256(image_bytes).hexdigest(),"title":"Imagen sintética","description":"Cuadrado rojo","source_note":"Generado para la prueba técnica"}}
fixture["package"]["questions"][0]["option_image_keys"]=["pic"]+[None]*2
assert len(fixture["package"]["questions"][0]["question"]["options"])==3
fixture["audio"]=[{"file":"media/listen.wav","mime_type":"audio/wav","sha256":hashlib.sha256(audio_bytes).hexdigest(),"title":"Audio sintético","description":"Un segundo de silencio","transcript":"Silencio de prueba.","source_note":"Generado para la prueba técnica"}]
fixture["units"][0]["listening"]={"mode":"individual","repetitions":2,"reading_seconds":10,"pause_seconds":5,"audio_positions":[0]}
def media_zip(doc):
    return make_zip([("exam.json",json.dumps(doc)),("media/pic.png",image_bytes),("media/listen.wav",audio_bytes)])
before=import_counts()
invalid=deepcopy(fixture);invalid["audio"][0]["sha256"]="0"*64
binary_call(manager,endpoint,422,media_zip(invalid),"application/zip")
invalid=deepcopy(fixture);invalid["units"][0]["listening"]["audio_positions"]=[1]
binary_call(manager,endpoint,422,media_zip(invalid),"application/zip")
assert import_counts()==before
imported=json.loads(binary_call(manager,endpoint,201,media_zip(fixture),"application/zip"))
draft=call(manager,"/api/teacher/exam-drafts/"+str(imported["id"]))
policy=draft["payload"]["units"][0]["listening"]
assert policy["mode"]=="individual" and policy["repetitions"]==2 and len(policy["media_ids"])==1
assert import_counts()[6:8]==[before[6]+2,before[7]+1]
print("ZIP PNG and PCM audio import and invalid resource rollback verified",flush=True)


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
# Independent written examination, immutable rubric snapshot and partial scoring.
rubric={"title":"Rubrica candidata","criteria":[{"title":"Adecuacion","levels":[{"label":"Inicial","descriptor":"Insuficiente","points":"0"},{"label":"Parcial","descriptor":"Desarrollo parcial","points":"1.5"},{"label":"Completo","descriptor":"Desarrollo completo","points":"3"}]},{"title":"Claridad","levels":[{"label":"Inicial","descriptor":"No se entiende","points":"0"},{"label":"Completo","descriptor":"Se entiende","points":"2"}]}]}
rb=call(manager,"/api/teacher/rubrics","POST",{**rubric,"subject_id":subject},201)
written_model=call(manager,"/api/teacher/exam-models/open","POST",{"subject_id":subject,"code":"CAND-WRITTEN","title":"Actividad escrita candidata","stimulus":"Una biblioteca organiza actividades.","prompt":"Explica dos ventajas de la lectura.","rubric_version_id":rb["version_id"],"question_type":"open_text"},201)
call(manager,f"/api/teacher/rubrics/{rb['id']}/versions","POST",{**rubric,"title":"Revision posterior","expected_version":1},201)
snapshot=call(manager,f"/api/teacher/exam-models/versions/{written_model['version_id']}")["content"]["questions"][0]
assert snapshot["rubric"]["title"]=="Rubrica candidata" and snapshot["points"]==5
wid=call(manager,"/api/teacher/convocations","POST",{**payload,"title":"Simulacro escrito candidata"},201)["id"]
wpath=f"/api/teacher/convocations/{wid}"
call(manager,wpath+"/exam-version","PUT",{"exam_version_id":written_model["version_id"]})
call(manager,wpath+"/applicators","PUT",{"teacher_ids":[applicator_id]})
call(manager,wpath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+wpath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with manager.open(req,timeout=15) as response:
    keys=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(response.read())).pages[0].extract_text())
assert len(keys)==3
call(applicator,wpath+"/open","POST",{})
call(corrector,wpath+"/correction/run","POST",{},409)
answer="Leer permite aprender palabras y conocer otras formas de vida."
for pos, value in ((1,answer),(2,"   ")):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{wid}","username":f"SIM{wid}-{pos:02d}","password":keys[pos-1]})
    question=call(pupil,"/api/student/exam")["questions"][0]
    assert set(question)=={"id","type","prompt","options"} and question["type"]=="open_text"
    wqid=question["id"]
    call(pupil,"/api/student/answers/"+wqid,"PUT",{"text":value})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,wpath+"/close","POST",{})
call(corrector,wpath+"/correction/run","POST",{})
rows=call(corrector,wpath+"/correction")["participants"]
assert rows[0]["items"][0]["status"]=="pending" and rows[0]["score"] is None
assert rows[1]["items"][0]["status"]=="omitted" and rows[1]["score"]==0
assert not rows[2]["submitted"] and rows[2]["score"] is None
detail_path=wpath+"/correction/1/"+wqid
call(anon,detail_path,expected=401)
call(applicator,detail_path,expected=403)
detail=call(corrector,detail_path)
assert detail["answer"]==answer and detail["rubric"]["title"]=="Rubrica candidata"
assert detail["revision"]==0 and detail["levels"] is None
call(corrector,detail_path,"PUT",{"levels":[99,1],"expected_revision":0},422)
partial=call(corrector,detail_path,"PUT",{"levels":[1,1],"expected_revision":0})
assert partial["score"]==3.5 and partial["max_score"]==5 and partial["revision"]==1
call(corrector,detail_path,"PUT",{"levels":[2,1],"expected_revision":0},409)
assert call(corrector,wpath+"/correction/run","POST",{})["already_exists"]
assert call(corrector,detail_path)["revision"]==1
call(corrector,wpath+"/correction/2/"+wqid,expected=404)
call(corrector,detail_path,"PUT",{"levels":[2,1],"expected_revision":1})
assert call(corrector,wpath+"/correction")["participants"][0]["score"]==5
print("Candidate manual correction passed")
# Exercise actual HTTPS permissions and disabled-by-default correction AI.
ai_path=detail_path+"/ai-proposals"
assert call(corrector,ai_path+"/configuration")=={"enabled":False,"models":[],"draft_only":True}
assert call(corrector,ai_path)["proposals"]==[]
for actor,status in ((anon,401),(manager,403),(applicator,403)):
    call(actor,ai_path+"/configuration",expected=status)
    call(actor,ai_path,expected=status)
body={"model":"ci-fake","reviewed_answer":"Texto sintetico revisado","privacy_reviewed":True,"expected_revision":2}
call(corrector,ai_path,"POST",{**body,"privacy_reviewed":False},422)
call(corrector,ai_path,"POST",{**body,"expected_revision":1},409)
call(corrector,ai_path,"POST",body,503)
assert call(corrector,ai_path)["proposals"]==[]
assert call(corrector,detail_path)["revision"]==2
assert call(corrector,wpath+"/correction")["participants"][0]["score"]==5
print("Candidate AI correction authorization passed")
# Exercise actual persistence and review transactions inside the disposable
# backend. Only model inference is substituted; no external model is called.
console("""import json,sys,os
from unittest.mock import patch
from fastapi import Response,HTTPException
import psycopg
import correction as cor
import ai_provider as ai
cid,pos,qid,tid=json.load(sys.stdin)
from teachers import TeacherPrincipal
with psycopg.connect() as conn:
    session=conn.execute("SELECT token_hash FROM teacher_sessions WHERE teacher_id=%s AND expires_at>now() ORDER BY expires_at DESC LIMIT 1",(tid,)).fetchone()
    assert session
user=TeacherPrincipal({"id":tid,"roles":["corrector"]},session[0])
def reject(code,fn):
    try:fn()
    except HTTPException as e:assert e.status_code==code,(e.status_code,code)
    else:raise AssertionError("Expected rejection")
def current():
    with psycopg.connect() as conn:
        return conn.execute("SELECT score,revision FROM correction_items WHERE convocation_id=%s AND position=%s AND question_id=%s",(cid,pos,qid)).fetchone()
def generate(rev):
    return cor.create_ai_proposal(cid,pos,qid,cor.AiProposalInput(model="ci-fake",reviewed_answer="Respuesta sintetica",privacy_reviewed=True,expected_revision=rev),Response(),user)
def review(pid,decision,rev,levels=None):
    return cor.review_ai_proposal(cid,pos,qid,pid,cor.AiReviewInput(decision=decision,expected_revision=rev,levels=levels),Response(),user)
def history():
    return cor.list_ai_proposals(cid,pos,qid,Response(),user)["proposals"]
start=current()
with patch.dict(os.environ,{"SIMU_AI_CORRECTION_ENABLED":"true"}),patch.object(ai,"settings",return_value=({"models":["ci-fake"]},True)),patch.object(ai,"generate_json",return_value={"levels":[1,1],"justification":"Propuesta sintetica"}):
    p=generate(start[1])
    assert p["suggested_score"]==3.5 and current()==start
    assert len(history())==1
    assert review(p["id"],"rejected",start[1])["state"]=="rejected"
    assert current()==start
    reject(409,lambda:review(p["id"],"accepted",start[1]))
    p=generate(start[1])
    stale=generate(start[1])
    result=review(p["id"],"accepted",start[1])
    assert result["score"]==3.5 and current()==(3.5,start[1]+1)
    reject(409,lambda:review(stale["id"],"accepted",start[1]+1))
    review(stale["id"],"rejected",start[1]+1)
    p=generate(start[1]+1)
    reject(422,lambda:review(p["id"],"modified",start[1]+1,[99,1]))
    assert current()==(3.5,start[1]+1)
    result=review(p["id"],"modified",start[1]+1,[2,1])
    assert result["score"]==5 and current()==(5,start[1]+2)
    row=next(x for x in history() if x["id"]==p["id"])
    assert row["levels"]==[1,1] and row["reviewed_levels"]==[2,1]
    assert row["state"]=="modified" and row["result_revision"]==start[1]+2
""",wid,1,wqid,cor["id"])
assert call(corrector,detail_path)["revision"]==4
assert call(corrector,wpath+"/correction")["participants"][0]["score"]==5
assert len(call(corrector,ai_path)["proposals"])==4
print("Candidate AI correction persistence and review passed")
# Independent composite exam: original points, overrides, unit weights and scale.
bankpath="/api/teacher/bank/questions"
closed=call(manager,bankpath,"POST",{"subject_id":subject,"title":"Lectura ponderada candidata","prompt":"Que actividad se menciona?","stimulus":"La biblioteca organiza una lectura.","type":"single_choice","options":["Lectura","Carrera"],"correct_index":0,"points":"1","response_coding":{"correct":"1","incorrect":"0","omitted":"9"}},201)
opened=call(manager,bankpath,"POST",{"subject_id":subject,"title":"Respuesta ponderada candidata","prompt":"Explica dos ventajas de la lectura.","type":"open_text","rubric_version_id":rb["version_id"],"response_coding":{"correct":"2","incorrect":"0","omitted":"9","partial":"1"}},201)
cv,ov=closed["version_id"],opened["version_id"]
units=[{"title":"Comprension","question_version_ids":[cv],"weight":"25","points_override":{str(cv):"2"}},{"title":"Expresion","question_version_ids":[ov],"weight":"75","points_override":{str(ov):"10"}}]
composite_body={"subject_id":subject,"code":"CAND-WEIGHTED","title":"Prueba ponderada candidata","units":units,"result_scale":500}
cp="/api/teacher/exam-models/composite"
call(manager,cp,"POST",{**composite_body,"units":[{**units[0],"weight":"20"},units[1]]},422)
call(manager,cp,"POST",{**composite_body,"units":[{**units[0],"weight":None},units[1]]},422)
call(manager,cp,"POST",{**composite_body,"result_scale":42},422)
composite=call(manager,cp,"POST",composite_body,201)
snap=call(manager,f"/api/teacher/exam-models/versions/{composite['version_id']}")["content"]
assert [q["points"] for q in snap["questions"]]==[2,10]
assert [q["original_points"] for q in snap["questions"]]==[1,5]
assert [u["weight"] for u in snap["units"]]==[25,75]
pcid=call(manager,"/api/teacher/convocations","POST",{**payload,"title":"Simulacro ponderado candidata"},201)["id"]
ppath=f"/api/teacher/convocations/{pcid}"
call(manager,ppath+"/exam-version","PUT",{"exam_version_id":composite["version_id"]})
call(manager,ppath+"/applicators","PUT",{"teacher_ids":[applicator_id]})
call(manager,ppath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+ppath+"/credentials",data=b'{"count":3}',method="POST",headers={"Content-Type":"application/json"})
with manager.open(req,timeout=15) as result:
    ppw=re.findall(r"Clave: ([A-Za-z0-9_-]+)",PdfReader(BytesIO(result.read())).pages[0].extract_text())
call(applicator,ppath+"/open","POST",{})
for pos in (1,2):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{pcid}","username":f"SIM{pcid}-{pos:02d}","password":ppw[pos-1]})
    px=call(pupil,"/api/student/exam")
    assert len(px["units"])==2 and len(px["questions"])==2
    assert all("weight" not in u for u in px["units"])
    assert all("points" not in q and "correct_index" not in q and "rubric" not in q for q in px["questions"])
    if pos==1:
        call(pupil,"/api/student/answers/q1","PUT",{"choice":0})
        call(pupil,"/api/student/answers/q2","PUT",{"text":"La lectura permite aprender vocabulario y conocer otras culturas."})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,ppath+"/close","POST",{})
call(corrector,ppath+"/correction/run","POST",{})
pr=call(corrector,ppath+"/correction")
assert pr["weighted"] and pr["result_scale"]==500
assert pr["participants"][0]["score"] is None and pr["participants"][0]["normalized_score"] is None
assert pr["participants"][1]["score"]==0 and pr["participants"][1]["normalized_score"]==0
assert pr["participants"][2]["normalized_score"] is None
pdetail=ppath+"/correction/1/q2"
assert call(corrector,pdetail)["max_score"]==10
assert call(corrector,pdetail,"PUT",{"levels":[1,1],"expected_revision":0})["score"]==7
pr=call(corrector,ppath+"/correction")["participants"][0]
assert pr["score"]==9 and pr["max_score"]==12
assert pr["weighted_score"]==77.5 and pr["normalized_score"]==387.5
assert [u["weighted_points"] for u in pr["unit_results"]]==[25,52.5]
call(corrector,pdetail,"PUT",{"levels":[2,1],"expected_revision":1})
pr=call(corrector,ppath+"/correction")["participants"][0]
assert pr["score"]==12 and pr["weighted_score"]==100 and pr["normalized_score"]==500
print("Candidate weighted scoring passed")
# Institutional analysis must suppress small complementary cells and never
# expose participant-level data to an analyst-only account.
analyst=client()
apw=secrets.token_urlsafe(24)
ar=call(admin,"/api/admin/teachers","POST",{"idea_id":"exam_analyst","email":"exam_analyst@example.invalid","roles":["analysis"]},201)
call(analyst,"/api/teacher/activate","POST",{"code":ar["activation_code"],"password":apw})
call(analyst,"/api/teacher/login","POST",{"idea_id":"exam_analyst","password":apw})
analysis_path=f"/api/teacher/analysis/convocations/{pcid}"
call(anon,analysis_path,expected=401)
call(applicator,analysis_path,expected=403)
call(corrector,analysis_path,expected=403)
call(analyst,ppath+"/correction",expected=403)
stats=call(analyst,analysis_path)
assert stats["suppressed"] and stats["reference_kind"]=="simulator"
for field in ("registered","submitted","evaluation_complete","global_score_eligible","mean_percent"):
    assert stats[field] is None
assert "participants" not in stats
# Create a distinct group-sized synthetic fixture, all eight pupils complete.
aid=call(manager,"/api/teacher/convocations","POST",{**payload,"title":"Analisis agregado candidata"},201)["id"]
apath=f"/api/teacher/convocations/{aid}"
call(manager,apath+"/exam-version","PUT",{"exam_version_id":model["version_id"]})
call(manager,apath+"/applicators","PUT",{"teacher_ids":[applicator_id]})
call(manager,apath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+apath+"/credentials",data=b'{"count":8}',method="POST",headers={"Content-Type":"application/json"})
with manager.open(req,timeout=15) as result:
    passwords=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(p.extract_text() for p in PdfReader(BytesIO(result.read())).pages))
assert len(passwords)==8
call(applicator,apath+"/open","POST",{})
for pos in range(1,9):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{aid}","username":f"SIM{aid}-{pos:02d}","password":passwords[pos-1]})
    questions=call(pupil,"/api/student/exam")["questions"]
    call(pupil,"/api/student/answers/"+questions[0]["id"],"PUT",{"choice":0 if pos<=4 else 1})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,apath+"/close","POST",{})
call(corrector,apath+"/correction/run","POST",{})
stats=call(analyst,f"/api/teacher/analysis/convocations/{aid}")
assert not stats["suppressed"]
assert all(stats[k]==8 for k in ("registered","submitted","evaluation_complete","global_score_eligible"))
assert stats["mean_percent"]==25
assert "participants" not in stats
catalog=call(analyst,"/api/teacher/analysis/convocations")["convocations"]
assert {aid,pcid} <= {x["id"] for x in catalog}
print("Candidate aggregate analysis passed")
# Curriculum metadata is descriptive and versioned, never an official scale.
curriculum={"profile":"Perfil sintetico candidata","specific_competencies":["CE-CAND-1"],"assessment_criteria":["CR-CAND-1"],"basic_knowledge":["SB-CAND-1","SB-CAND-2"],"cognitive_processes":["Inferencia"],"skill":"Comprension","mapping_basis":"documented","reference":"Documento ficticio candidata, p. 1"}
question_body={"subject_id":subject,"title":"Indicadores candidata","prompt":"Que actividad organiza la biblioteca?","stimulus":"La biblioteca organiza una lectura.","type":"single_choice","options":["Lectura","Carrera"],"correct_index":0,"points":"1","curriculum":curriculum}
call(manager,bankpath,"POST",{**question_body,"curriculum":{**curriculum,"mapping_basis":"official_verified"}},422)
cq=call(manager,bankpath,"POST",question_body,201)
cv=cq["version_id"]
cm=call(manager,cp,"POST",{"subject_id":subject,"code":"CAND-CURRICULUM","title":"Indicadores curriculares candidata","units":[{"title":"Comprension","question_version_ids":[cv]}]},201)
model_path=f"/api/teacher/exam-models/versions/{cm['version_id']}"
assert call(manager,model_path)["content"]["questions"][0]["curriculum"]==curriculum
call(manager,bankpath+f"/{cq['id']}/versions","POST",{**question_body,"curriculum":{**curriculum,"specific_competencies":["CE-CAND-2"]},"expected_version":1},201)
assert call(manager,model_path)["content"]["questions"][0]["curriculum"]==curriculum
kid=call(manager,"/api/teacher/convocations","POST",{**payload,"title":"Analisis curricular candidata"},201)["id"]
kpath=f"/api/teacher/convocations/{kid}"
call(manager,kpath+"/exam-version","PUT",{"exam_version_id":cm["version_id"]})
call(manager,kpath+"/applicators","PUT",{"teacher_ids":[applicator_id]})
call(manager,kpath+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
req=urllib.request.Request(base+kpath+"/credentials",data=b'{"count":8}',method="POST",headers={"Content-Type":"application/json"})
with manager.open(req,timeout=15) as result:
    passwords=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(p.extract_text() for p in PdfReader(BytesIO(result.read())).pages))
assert len(passwords)==8
call(applicator,kpath+"/open","POST",{})
for pos in range(1,9):
    pupil=client()
    call(pupil,"/api/student/login","POST",{"convocation":f"SIM-{kid}","username":f"SIM{kid}-{pos:02d}","password":passwords[pos-1]})
    question=call(pupil,"/api/student/exam")["questions"][0]
    assert "curriculum" not in question
    call(pupil,"/api/student/answers/"+question["id"],"PUT",{"choice":0 if pos<=4 else 1})
    call(pupil,"/api/student/submit","POST",{})
call(applicator,kpath+"/close","POST",{})
call(corrector,kpath+"/correction/run","POST",{})
kurl=f"/api/teacher/analysis/convocations/{kid}/competencies"
call(anon,kurl,expected=401)
call(corrector,kurl,expected=403)
indicators=call(analyst,kurl)
assert indicators["reference_kind"]=="simulator" and indicators["method"]=="descriptive_item_percentages"
expected={"specific_competencies":{"CE-CAND-1"},"assessment_criteria":{"CR-CAND-1"},"basic_knowledge":{"SB-CAND-1","SB-CAND-2"},"cognitive_processes":{"Inferencia"},"skill":{"Comprension"}}
assert len(indicators["indicators"])==6
for dimension,labels in expected.items():
    rows=[i for i in indicators["indicators"] if i["dimension"]==dimension]
    assert {i["label"] for i in rows}==labels
    assert all(not i["suppressed"] and i["eligible"]==8 and i["mean_percent"]==50 and i["item_count"]==1 and i["mapping_basis"]=="documented" for i in rows)
assert "participants" not in indicators
print("Candidate competency analysis passed")
# Compare only identical immutable exam versions; never pool attempts.
comparison_url="/api/teacher/analysis/comparison?exam_version_id="+str(model["version_id"])
call(anon,comparison_url,expected=401)
call(applicator,comparison_url,expected=403)
comparison=call(analyst,comparison_url)
assert comparison["aggregation"]=="separate_convocations" and comparison["pooled_result"] is None
assert comparison["exam_version_id"]==model["version_id"]
entries={e["convocation_id"]:e["statistics"] for e in comparison["convocations"]}
assert {cid,aid} <= set(entries)
assert pcid not in entries and kid not in entries and wid not in entries
assert entries[aid]["mean_percent"]==25
assert entries[cid]["suppressed"]
assert all(entries[cid][k] is None for k in ("registered","submitted","evaluation_complete","global_score_eligible","mean_percent"))
assert all("participants" not in e for e in entries.values())
# Declared external reference data is separately versioned and not equated.
leader=client()
lpw=secrets.token_urlsafe(24)
lr=call(admin,"/api/admin/teachers","POST",{"idea_id":"exam_leader","email":"exam_leader@example.invalid","roles":["leadership"]},201)
call(leader,"/api/teacher/activate","POST",{"code":lr["activation_code"],"password":lpw})
call(leader,"/api/teacher/login","POST",{"idea_id":"exam_leader","password":lpw})
ref_path="/api/teacher/analysis/references"
ref={"schema_version":1,"reference_key":"candidate-synthetic-isec","subject_id":subject,"scope":"similar_isec","source_kind":"synthetic","title":"Referencia sintetica candidata","source":"Datos ficticios","academic_year":"2026-2027","population":"Cohorte ficticia","methodology":"Media descriptiva no equiparada","isec_context":"Contexto ficticio","scale_label":"Escala sintetica","scale_min":"0","scale_max":"100","mean":"65","sample_size":25}
ref_body={"expected_revision":0,"reference":ref}
call(anon,ref_path,"POST",ref_body,401)
call(analyst,ref_path,"POST",ref_body,403)
for invalid in ({"isec_context":None},{"academic_year":"2026-2028"},{"mean":"101"},{"sample_size":4}):
    call(leader,ref_path,"POST",{"expected_revision":0,"reference":{**ref,**invalid}},422)
created=call(leader,ref_path,"POST",ref_body,201)
assert created["revision"]==1 and created["verification"]=="declared_unverified" and created["comparison_enabled"] is False
call(leader,ref_path,"POST",ref_body,409)
assert call(leader,ref_path,"POST",{"expected_revision":1,"reference":{**ref,"mean":"70"}},201)["revision"]==2
listing=call(analyst,ref_path+f"?subject_id={subject}")
assert listing["comparison_enabled"] is False
history=call(analyst,ref_path+"/"+ref["reference_key"]+"/history")["references"]
assert [h["revision"] for h in history]==[2,1]
assert [h["content"]["mean"] for h in history]==["70","65"]
assert all(h["content"]["verification"]=="declared_unverified" for h in history)
print("Candidate institutional comparison passed")
# Reports are private drafts; choosing a recipient does not share the document.
reporter=client()
rpw=secrets.token_urlsafe(24)
rr=call(admin,"/api/admin/teachers","POST",{"idea_id":"exam_reporter","email":"exam_reporter@example.invalid","roles":["results"]},201)
call(reporter,"/api/teacher/activate","POST",{"code":rr["activation_code"],"password":rpw})
call(reporter,"/api/teacher/login","POST",{"idea_id":"exam_reporter","password":rpw})
rp="/api/teacher/reports/"
request={"convocation_id":kid,"recipient":"etcp","purpose":"Mejora de la comprension lectora"}
call(anon,rp+"preview","POST",request,401)
call(analyst,rp+"preview","POST",request,403)
call(corrector,rp+"preview","POST",request,403)
assert kid in {x["id"] for x in call(reporter,rp+"convocations")["convocations"]}
for recipient in ("direction","etcp","faculty","department","other"):
    detail={"recipient_detail":"Lengua"} if recipient in ("department","other") else {}
    preview=call(reporter,rp+"preview","POST",{**request,"recipient":recipient,**detail})
    assert preview["recipient"]==recipient and preview["status"]=="draft"
    assert preview["reference_kind"]=="simulator" and preview["external_comparison_enabled"] is False
    assert preview["statistics"]["mean_percent"]==50
    assert "participants" not in preview["statistics"]
for recipient in ("department","other"):
    call(reporter,rp+"preview","POST",{**request,"recipient":recipient},422)
preview=call(reporter,rp+"preview","POST",request)
available=[i for i in preview["competencies"]["indicators"] if not i["suppressed"] and i["mean_percent"] is not None and i["eligible"] is not None]
action={"evidence_index":0,"evidence_token":available[0]["evidence_token"],"need":"Comprension","action":"Refuerzo lector","responsible":"Departamento","deadline":"2027-01-30","indicator":"Seguimiento","target":"75 %","review":"Revision trimestral"}
body={"request":request,"actions":[action]}
call(reporter,rp+"drafts","POST",{**body,"actions":[{**action,"evidence_token":"0"*64}]},409)
call(reporter,rp+"drafts","POST",{**body,"actions":[{**action,"evidence_index":99}]},422)
saved=call(reporter,rp+"drafts","POST",body,201)
assert saved["revision"]==1 and saved["content"]["actions"][0]["evidence"]["mean_percent"]==50
dp=rp+"drafts/"+str(saved["id"])
call(leader,dp,expected=404)
assert saved["id"] not in {x["id"] for x in call(leader,rp+"drafts")["drafts"]}
assert call(reporter,dp)["revision"]==1
assert saved["id"] in {x["id"] for x in call(reporter,rp+"drafts")["drafts"]}
updated=call(reporter,dp,"PUT",{**body,"expected_revision":1})
assert updated["revision"]==2
call(reporter,dp,"PUT",{**body,"expected_revision":1},409)
suppressed=call(reporter,rp+"drafts","POST",{"request":{**request,"convocation_id":pcid},"actions":[]},201)
assert suppressed["content"]["report"]["statistics"]["suppressed"]
assert suppressed["content"]["report"]["statistics"]["mean_percent"] is None
print("Candidate report drafts passed")
# Download actual PDF and editable OOXML over authenticated HTTPS.
from zipfile import ZipFile
from xml.etree import ElementTree as ET
def export_text(draft_path,revision,fmt):
    url=draft_path+"/"+fmt+"?expected_revision="+str(revision)
    with reporter.open(base+url,timeout=30) as result:
        assert result.headers.get_content_type()==("application/pdf" if fmt=="pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        assert result.headers["Cache-Control"]=="no-store"
        assert result.headers["X-Content-Type-Options"]=="nosniff"
        assert f"-r{revision}-borrador.{fmt}" in result.headers["Content-Disposition"]
        data=result.read()
    if fmt=="pdf":
        assert data.startswith(b"%PDF")
        pages=PdfReader(BytesIO(data)).pages
        for number,page in enumerate(pages,1):
            t=page.extract_text()
            assert "SIMULADOR" in t and "NO OFICIAL" in t and f"Página {number}" in t
        return " ".join(" ".join(p.extract_text() for p in pages).split()),len(pages)
    with ZipFile(BytesIO(data)) as z:
        assert z.testzip() is None
        for name in ("[Content_Types].xml","_rels/.rels","word/document.xml","word/styles.xml","word/footer1.xml","word/_rels/document.xml.rels"):
            ET.fromstring(z.read(name))
        footer=" ".join(ET.fromstring(z.read("word/footer1.xml")).itertext())
        assert "SIMULADOR" in footer and "NO OFICIAL" in footer
        return " ".join(" ".join(ET.fromstring(z.read("word/document.xml")).itertext()).split()),None
for fmt in ("pdf","docx"):
    url=dp+"/"+fmt+"?expected_revision=2"
    call(anon,url,expected=401)
    call(analyst,url,expected=403)
    call(leader,url,expected=404)
    call(reporter,dp+"/"+fmt+"?expected_revision=1",expected=409)
    text,_=export_text(dp,2,fmt)
    for phrase in ("ETCP","Mejora de la comprension lectora","Refuerzo lector","2027-01-30","BORRADOR","50","CE-CAND-1"):
        assert phrase in text,(fmt,phrase)
    assert "evidence_token" not in text and "exam_reporter" not in text
    hidden,_=export_text(rp+"drafts/"+str(suppressed["id"]),1,fmt)
    assert "Datos suprimidos por privacidad." in hidden and "Inscritos:" not in hidden
long_actions=[{"need":"Necesidad sintetica "+str(n),"action":"Refuerzo lector y expresion. "*12+f" FIN-ACTUACION-{n:02d}","responsible":"Departamento","deadline":"2027-01-30"} for n in range(1,21)]
extended=call(reporter,dp,"PUT",{"request":request,"actions":long_actions,"expected_revision":2})
assert extended["revision"]==3
for fmt in ("pdf","docx"):
    text,pages=export_text(dp,3,fmt)
    if fmt=="pdf":assert pages>1
    assert all(f"FIN-ACTUACION-{n:02d}" in text for n in range(1,21))
print("Candidate report exports passed")
# Restart all persistent services without removing volumes; compare actual API
# snapshots, excluding only volatile metadata by selecting stable endpoints.
import time
checks=[
    (admin,"/api/admin/institution"),
    (corrector,wpath+"/correction"),
    (corrector,ai_path),
    (corrector,ppath+"/correction"),
    (analyst,kurl),
    (analyst,ref_path+"/"+ref["reference_key"]+"/history"),
    (reporter,dp),
]
before=[call(actor,path) for actor,path in checks]
for service in ("backend","frontend","db"):
    subprocess.run(["docker","compose","-f","compose.yml","-f","compose.https.yml","restart",service],check=True,timeout=60,capture_output=True)
    for attempt in range(60):
        try:
            if call(anon,"/api/health")["database"]=="postgresql":
                break
        except (urllib.error.URLError,ValueError,AssertionError,OSError):
            pass
        time.sleep(2)
    else:
        raise AssertionError("Service did not recover: "+service)
    for (actor,path),expected_snapshot in zip(checks,before):
        assert call(actor,path)==expected_snapshot,("Persistence mismatch",service,path)
    assert call(anon,"/api/public/identity")["center_name"]=="Centro ficticio candidata"
    call(anon,dp,expected=401)
    call(leader,dp,expected=404)
    print("Candidate persistence after restart:",service,flush=True)
print("Candidate full service restart persistence passed")
# Exercise database-level rejection independently of API validation.
console("""import psycopg
from psycopg.errors import CheckViolation
with psycopg.connect() as conn:
    proposal=conn.execute("SELECT id FROM ai_correction_proposals WHERE state IN ('accepted','modified') LIMIT 1").fetchone()
    assert proposal is not None
    try:
        with conn.transaction():
            conn.execute("UPDATE ai_correction_proposals SET result_revision=NULL WHERE id=%s",proposal)
    except CheckViolation as error:
        assert error.diag.constraint_name=="ai_proposal_review_consistency"
    else:
        raise AssertionError("Invalid reviewed proposal was accepted")
""")
print("Candidate AI review database integrity passed",flush=True)

# Back up the entire populated candidate, including new AI and report records.
# Keep the dump only in memory; never upload database contents as CI artifacts.
compose=["docker","compose","-f","compose.yml","-f","compose.https.yml"]
def db_command(*args, data=None):
    return subprocess.run(compose+["exec","-T","db",*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=120).stdout
subprocess.run(compose+["stop","backend"],check=True,timeout=60,capture_output=True)
try:
    dump=db_command("pg_dump","-U","ppdd","-d","ppdd","-Fc")
    assert dump.startswith(b"PGDMP")
    db_command("createdb","-U","ppdd","ppdd_candidate_restored")
    db_command("pg_restore","-U","ppdd","-d","ppdd_candidate_restored","--exit-on-error","--single-transaction",data=dump)
    fingerprint_sql="""SET timezone TO 'UTC';
SELECT format('SELECT %L, count(*), md5(coalesce(string_agg(md5(to_jsonb(t)::text), '''' ORDER BY md5(to_jsonb(t)::text)), '''')) FROM %I.%I t;',tablename,schemaname,tablename) FROM pg_tables WHERE schemaname='public' ORDER BY tablename;
\\gexec
"""
    def fingerprint(database):
        return db_command("psql","-X","-U","ppdd","-d",database,"-At","-v","ON_ERROR_STOP=1",data=fingerprint_sql.encode())
    source=fingerprint("ppdd")
    assert source==fingerprint("ppdd_candidate_restored")
    assert b"ai_correction_proposals|" in source and b"report_drafts|" in source
    for table in ("ai_correction_proposals","report_drafts"):
        assert int(db_command("psql","-X","-U","ppdd","-d","ppdd_candidate_restored","-At","-c","SELECT count(*) FROM "+table))>0
    expected_schema=json.loads((Path(__file__).resolve().parents[1]/".github"/"candidate-validation.json").read_text())["schema"]
    assert db_command("psql","-X","-U","ppdd","-d","ppdd_candidate_restored","-At","-c","SELECT version_num FROM alembic_version").strip()==expected_schema.encode()
    print("Candidate complete database backup and restore fingerprints passed",flush=True)
    # Reopen the real HTTPS application against the restored database.
    import tempfile
    from pathlib import Path
    def wait_health():
        for attempt in range(60):
            try:
                if call(anon,"/api/health")["database"]=="postgresql":
                    return
            except (urllib.error.URLError,ValueError,AssertionError,OSError):
                pass
            time.sleep(2)
        raise AssertionError("Application did not recover")
    with tempfile.TemporaryDirectory() as tmp:
        override=Path(tmp)/"restored.yml"
        override.write_text("services:\n  backend:\n    environment:\n      PGDATABASE: ppdd_candidate_restored\n",encoding="utf-8")
        subprocess.run(compose+["-f",str(override),"up","-d","--no-build","--force-recreate","backend"],check=True,timeout=120,capture_output=True)
        wait_health()
        console("""import os,psycopg
assert os.environ["PGDATABASE"]=="ppdd_candidate_restored"
with psycopg.connect() as c:
    assert c.execute("SELECT current_database()").fetchone()[0]=="ppdd_candidate_restored"
""")
        for (actor,path),expected_snapshot in zip(checks,before):
            assert call(actor,path)==expected_snapshot,("Restored application mismatch",path)
        assert call(anon,"/api/public/identity")["center_name"]=="Centro ficticio candidata"
        call(anon,dp,expected=401)
        call(leader,dp,expected=404)
        for fmt in ("pdf","docx"):
            text,_=export_text(dp,3,fmt)
            assert all(f"FIN-ACTUACION-{n:02d}" in text for n in range(1,21))
        print("Candidate restored database served over HTTPS with reports and permissions passed",flush=True)
finally:
    subprocess.run(compose+["up","-d","--no-build","--force-recreate","backend"],check=True,timeout=120,capture_output=True)
















# Measure simultaneous HTTPS requests with independent cookie jars.
# This is a bounded CI smoke test, not a production capacity guarantee.
wait_health()
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from math import ceil
from time import perf_counter
def concurrent_reads(workers,path,validate):
    barrier=Barrier(workers)
    def worker(_):
        actor=client()
        barrier.wait(timeout=30)
        started=perf_counter()
        data=call(actor,path)
        elapsed=perf_counter()-started
        validate(data)
        return elapsed
    with ThreadPoolExecutor(max_workers=workers) as pool:
        timings=sorted(pool.map(worker,range(workers)))
    p95=timings[ceil(.95*len(timings))-1]
    result={"workers":workers,"requests":len(timings),"p50_ms":round(timings[ceil(.5*len(timings))-1]*1000,1),"p95_ms":round(p95*1000,1),"max_ms":round(max(timings)*1000,1),"errors":0}
    assert max(timings)<15, "Read exceeded CI smoke budget"
    print("Candidate concurrent metrics:",json.dumps(result),flush=True)
def valid_health(data):
    assert data["database"]=="postgresql"
def valid_catalog(data):
    assert {x["code"] for x in data["subjects"]}=={"LEN","MAT","ENG","FRA"}
for workers in (10,30,60):
    concurrent_reads(workers,"/api/health",valid_health)
    concurrent_reads(workers,"/api/catalog/subjects",valid_catalog)
assert call(reporter,dp)["revision"]==3
print("Candidate concurrent read performance passed",flush=True)
# Exercise two complete classrooms in concurrent waves using actual credentials.
classrooms=[]
for name in ("A","B"):
    group=call(admin,"/api/admin/institution/groups","POST",{"year_id":year,"name":"2 ESO carga "+name,"capacity":30},201)
    classroom_id=call(manager,"/api/teacher/convocations","POST",{**payload,"group_id":group["id"],"title":"Aula concurrente "+name},201)["id"]
    classroom_path=f"/api/teacher/convocations/{classroom_id}"
    call(manager,classroom_path+"/exam-version","PUT",{"exam_version_id":cm["version_id"]})
    call(manager,classroom_path+"/applicators","PUT",{"teacher_ids":[applicator_id]})
    call(manager,classroom_path+"/correctors","PUT",{"teacher_ids":[cor["id"]]})
    req=urllib.request.Request(base+classroom_path+"/credentials",data=b'{"count":30}',method="POST",headers={"Content-Type":"application/json"})
    with manager.open(req,timeout=30) as result:
        codes=re.findall(r"Clave: ([A-Za-z0-9_-]+)","\n".join(p.extract_text() for p in PdfReader(BytesIO(result.read())).pages))
    assert len(codes)==30
    call(applicator,classroom_path+"/open","POST",{})
    classrooms.append((classroom_id,classroom_path,codes))
# Limit password hashing bursts to one classroom at a time; all 60 sessions
# coexist before the simultaneous read/write/submit waves.
pupils=[]
def wave(items,action,workers):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(action,items))
for classroom_id,classroom_path,codes in classrooms:
    def login_pupil(pos):
        actor=client()
        call(actor,"/api/student/login","POST",{"convocation":f"SIM-{classroom_id}","username":f"SIM{classroom_id}-{pos:02d}","password":codes[pos-1]})
        return actor,classroom_id,pos
    pupils.extend(wave(range(1,31),login_pupil,10))
def complete_pupil(item):
    actor,cid_load,pos=item
    started=perf_counter()
    exam=call(actor,"/api/student/exam")
    qid=exam["questions"][0]["id"]
    assert not exam["answers"]
    call(actor,"/api/student/answers/"+qid,"PUT",{"choice":0 if pos<=15 else 1})
    persisted=call(actor,"/api/student/exam")
    assert persisted["answers"][qid]["choice"]==(0 if pos<=15 else 1)
    call(actor,"/api/student/submit","POST",{})
    return perf_counter()-started
elapsed=sorted(wave(pupils,complete_pupil,30))
assert len(elapsed)==60
for classroom_id,classroom_path,_ in classrooms:
    call(applicator,classroom_path+"/close","POST",{})
    call(corrector,classroom_path+"/correction/run","POST",{})
    stats=call(analyst,f"/api/teacher/analysis/convocations/{classroom_id}")
    assert not stats["suppressed"]
    assert all(stats[k]==30 for k in ("registered","submitted","evaluation_complete","global_score_eligible"))
    assert stats["mean_percent"]==50
print("Candidate classroom metrics:",json.dumps({"students":60,"groups":2,"parallel_workers":30,"workflow_p95_ms":round(elapsed[ceil(.95*len(elapsed))-1]*1000,1),"workflow_max_ms":round(max(elapsed)*1000,1),"errors":0}),flush=True)
print("Candidate complete concurrent classrooms passed",flush=True)

print("Candidate administrator bootstrap, recovery enrollment and teacher management passed")

# Starter bank is private to management and shared only once per installation.
starter_path="/api/teacher/exam-drafts/starter-mat"
confirmation={"confirmed":True}
call(anon,starter_path,"POST",confirmation,401)
call(applicator,starter_path,"POST",confirmation,403)
call(manager,starter_path,"POST",{"confirmed":False},422)
before=import_counts()
starter=call(manager,starter_path,"POST",confirmation,201)
assert starter["status"]=="draft" and starter["question_count"]==20 and starter["unit_count"]==5
after=import_counts()
assert [a-b for a,b in zip(after[:10],before[:10])]==[20,20,5,5,5,5,5,1,0,0]
call(manager,starter_path,"POST",confirmation,409)
assert import_counts()[:10]==after[:10]

for collection in ("len","eng","fra","costa"):
    body={"confirmed":True,"collection":collection}
    before=import_counts()
    result=call(manager,starter_path,"POST",body,201)
    units=5 if collection=="costa" else 4
    assert result["question_count"]==20 and result["unit_count"]==units
    after=import_counts()
    assert [a-b for a,b in zip(after[:10],before[:10])]==[20,20,units,units,units,units,int(units==4),1,0,0]
    call(manager,starter_path,"POST",body,409)
call(anon,"/api/admin/institution/ollama",expected=401)

# Private workspaces, optimistic locking and recovery of a discarded draft.
space="/api/teacher/workspace/guide"
call(anon,space,expected=401)
call(applicator,space,expected=403)
initial=call(manager,space)
change={"revision":initial["revision"],"content":{"title":"Ejemplo temporal"}}
saved=call(manager,space,"PUT",change)
assert saved["revision"]==initial["revision"]+1
call(manager,space,"PUT",change,409)
assert call(manager,space)["content"]==change["content"]
call(manager,space,"PUT",{"revision":saved["revision"],"content":initial["content"]})
bank_path="/api/teacher/assembly-bank"
call(applicator,bank_path,expected=403)
bank=call(manager,bank_path)
assert bank["items"] and all(q["unit"] in bank["units"] for q in bank["items"])
draft_path="/api/teacher/exam-drafts"
draft=call(manager,draft_path,"POST",{"subject_id":bank["items"][0]["subject_id"],"title":"Prueba de papelera","payload":{}},201)
call(manager,f'{draft_path}/{draft["id"]}?expected_revision=1',"DELETE")
trash_path="/api/teacher/discarded-exams"
assert draft["id"] in [d["id"] for d in call(manager,trash_path)["items"]]
restore=f'{trash_path}/{draft["id"]}/restore'
call(applicator,restore,"POST",{},403)
assert call(manager,restore,"POST",{})["id"]!=draft["id"]
call(manager,restore,"POST",{},404)
call(anon,"/api/admin/teachers/batch","POST",{"teachers":[{"idea_id":"preview","email":"preview@example.invalid","roles":["analysis"]}]},401)
