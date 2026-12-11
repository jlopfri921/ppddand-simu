"""Integration tests against a disposable CI deployment. No real users."""
import json
import ssl
import http.cookiejar
import urllib.request
import urllib.error
import sys
import secrets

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
        result=json.load(e)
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
year=call(admin,"/api/admin/institution/years","POST",{"start_year":2026},201)["id"]
call(admin,f"/api/admin/institution/years/{year}/activate","PUT")
group=call(admin,"/api/admin/institution/groups","POST",{"year_id":year,"name":"2 ESO CI","capacity":33},201)["id"]
catalog=call(teacher,"/api/teacher/convocations/catalog")
subject=catalog["subjects"][0]["id"]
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
# Generate cards through the authenticated HTTPS client without logging secrets.
req=urllib.request.Request(base+f"/api/teacher/convocations/{cid}/credentials",data=b'{"count":33}',method="POST",headers={"Content-Type":"application/json"})
with teacher.open(req,timeout=15) as result:
    assert result.headers.get_content_type()=="application/pdf"
    assert result.read().startswith(b"%PDF")
assert len(call(teacher,f"/api/teacher/convocations/{cid}/participants")["participants"])==33
call(teacher,f"/api/teacher/convocations/{cid}/participants/1/distributed","PUT",{"distributed":True})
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
call(applicator,f"/api/teacher/convocations/{cid}/open","POST",{})
call(anonymous,"/api/student/login","POST",{"convocation":f"SIM-{cid}","username":f"SIM{cid}-01","password":"invalid-credential-123"},401)
call(anonymous,"/api/student/me",expected=401)
call(applicator,f"/api/teacher/convocations/{cid}/close","POST",{})
call(teacher,f"/api/teacher/convocations/{cid}/cancel","POST",{},404)
call(teacher,f"/api/teacher/convocations/{cid}","PUT",payload,404)
call(admin,f"/api/admin/teachers/{teacher_id}/permissions","PUT",{"enabled":False,"roles":["manager"]})
call(teacher,"/api/teacher/me",expected=401)
call(teacher,"/api/teacher/login","POST",{"idea_id":"ci_teacher","password":password},401)
call(admin,"/api/admin/logout","POST",{})
call(admin,"/api/admin/me",expected=401)
print("Security integration flow passed")
