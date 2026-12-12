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
print("Candidate administrator bootstrap, recovery enrollment and teacher management passed")
