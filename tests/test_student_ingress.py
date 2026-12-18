"""Run only against the disposable CI student and management gateways."""
import http.client
import json
import re
import ssl
import sys
from urllib.parse import urlsplit

def request(base, ca, path, method="GET", headers=None):
    url = urlsplit(base)
    assert url.scheme == "https" and url.hostname in ("localhost", "127.0.0.1")
    conn = http.client.HTTPSConnection(url.hostname, url.port,
                                      context=ssl.create_default_context(cafile=ca), timeout=15)
    try:
        conn.request(method, path, headers=headers or {})
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()

student, student_ca, staff, staff_ca = sys.argv[1:]
def check(path, expected, method="GET", headers=None):
    status, h, body = request(student, student_ca, path, method, headers)
    assert status == expected, (method, path, status, expected)
    assert not (300 <= status < 400), (method, path)
    return h, body

_, root = check("/", 200)
assert b"Acceso a la prueba" in root
assert b"src/main.tsx" not in root
for path in ("/prueba", "/admin", "/teacher", "/gestion", "/index.html",
             "/api/spaces", "/api/admin/status", "/api/admin/institution/maintenance",
             "/api/teacher/me", "/openapi.json", "/docs",
             "/assets/nonexistent-ci.js", "/api/student/../admin/status",
             "/api/student/%2e%2e/teacher/me", "//api/admin/status",
             "/%61pi/teacher/me"):
    for method in ("GET", "HEAD"):
        check(path, 404, method)
for path in ("/api/admin/login", "/api/teacher/login", "/api/admin/institution"):
    check(path, 404, "POST", {"Content-Type": "application/json",
                              "Cookie": "ppdd_admin=synthetic; ppdd_teacher=synthetic"})
_, raw = check("/api/public/identity", 200)
identity = json.loads(raw)
assert identity["official_assessment"] is False
_, raw = check("/api/health", 200)
assert json.loads(raw)["database"] == "postgresql"
check("/api/student/me", 401)

# Verify the staff build's entry assets are not served from the student image.
status, _, staff_root = request(staff, staff_ca, "/")
assert status == 200 and b"PPDDAND-SIMU" in staff_root
def scripts(html):
    return set(re.findall(rb'<script[^>]+src="(/assets/[^"]+\.js)"', html))
staff_scripts, student_scripts = scripts(staff_root), scripts(root)
assert staff_scripts and student_scripts and staff_scripts.isdisjoint(student_scripts)
for asset in staff_scripts:
    check(asset.decode("ascii"), 404)
for asset in student_scripts:
    check(asset.decode("ascii"), 200)
print("Student HTTPS ingress, route denial and entry asset separation passed", flush=True)
