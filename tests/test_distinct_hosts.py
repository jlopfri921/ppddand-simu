"""Verify distinct TLS names, denied management routes and host-only cookie scope in CI."""
import http.client
from http.cookiejar import CookieJar, DefaultCookiePolicy
from email.message import Message
import socket
import ssl
import sys
from urllib.request import Request

staff_ca,student_ca=sys.argv[1:]
staff="staff.ppdd.test"
student="student.ppdd.test"
def request(host,port,ca,path,headers=None):
    original=socket.create_connection
    def local(address,*args,**kwargs):
        assert address[0]==host
        return original(("127.0.0.1",address[1]),*args,**kwargs)
    conn=http.client.HTTPSConnection(host,port,context=ssl.create_default_context(cafile=ca),timeout=10)
    try:
        # HTTPConnection captures its connector at construction; override the instance.
        # Keep the original hostname for SNI, certificate validation and Host.
        conn._create_connection=local
        conn.request("GET",path,headers=headers or {})
        response=conn.getresponse()
        return response.status,response.read()
    finally:
        conn.close()

assert request(staff,8443,staff_ca,"/")[0]==200
status,body=request(student,8444,student_ca,"/")
assert status==200 and b"Acceso a la prueba" in body
for path in ("/admin","/api/admin/status","/api/teacher/me","/api/spaces","/openapi.json"):
    assert request(student,8444,student_ca,path,{"Cookie":"ppdd_admin=synthetic; ppdd_teacher=synthetic"})[0]==404
assert request(student,8444,student_ca,"/api/student/me")[0]==401

# Test browser-style host-only scope independently from port and cookie path.
class CookieResponse:
    def info(self):
        msg=Message()
        msg.add_header("Set-Cookie","ppdd_teacher=synthetic; Path=/api/teacher; Secure; HttpOnly; SameSite=Strict")
        return msg
jar=CookieJar(policy=DefaultCookiePolicy(strict_ns_domain=DefaultCookiePolicy.DomainStrictNonDomain))
jar.extract_cookies(CookieResponse(),Request("https://staff.ppdd.test:8443/api/teacher/login"))
assert len(list(jar))==1 and not list(jar)[0].domain_specified
for host,port,expected in ((staff,8443,True),(student,8444,False)):
    req=Request(f"https://{host}:{port}/api/teacher/me")
    jar.add_cookie_header(req)
    assert bool(req.get_header("Cookie"))==expected
print("Distinct TLS hostnames, student ingress and synthetic host-only cookie scope passed")
