from collections import Counter
import re
from fastapi.routing import APIRoute
from app import app

# Recent FastAPI versions can keep included routers as nested route objects.
# Use the effective route iterator exposed by the router when available;
# otherwise inspect the registered tree and preserve inclusion prefixes.
def effective_routes(router):
    for route in router.routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "original_router"):
            yield from effective_routes(route.original_router)
        elif hasattr(route, "routes"):
            yield from effective_routes(route)

routes = list(effective_routes(app.router))
assert routes, "No API routes registered"
def shape(path):
    return re.sub(r"\{[^}]+\}", "{}", path)

keys = Counter((method, shape(route.path)) for route in routes for method in route.methods)
duplicates = [key for key, count in keys.items() if count > 1]
assert not duplicates, ("Duplicate route patterns", duplicates)
assert all(route.path.startswith("/api/") for route in routes)
schema = app.openapi()
operations = []
for path, methods in schema["paths"].items():
    for method, operation in methods.items():
        if method.upper() not in {"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS","TRACE"}:
            continue
        assert (method.upper(), shape(path)) in keys, ("Documented route missing from runtime inventory", method, path, sorted(keys))
        operations.append(operation["operationId"])
assert len(operations) == len(set(operations)), "Duplicate OpenAPI operation IDs"
expected = {(method.lower(), route.path_format) for route in routes if route.include_in_schema for method in route.methods}
actual = {(method, path) for path, methods in schema["paths"].items() for method in methods if method.upper() in {"GET","POST","PUT","PATCH","DELETE","HEAD","OPTIONS","TRACE"}}
assert expected == actual, ("OpenAPI coverage mismatch", sorted(expected-actual), sorted(actual-expected))
print(f"API architecture: {len(routes)} routes, {len(keys)} method/path pairs, {len(operations)} unique documented operations")

# Inventory actual dependency chains; manual guards are explicitly reported
# rather than silently treated as authenticated.
import inspect
import ast
import textwrap
import json
from teachers import require_teacher
from security import require_admin

public = {
    ("GET","/api/health"), ("GET","/api/spaces"),
    ("GET","/api/public/identity"), ("GET","/api/catalog/subjects"),
    ("GET","/api/admin/status"), ("POST","/api/admin/login"),
    ("POST","/api/admin/logout"), ("POST","/api/teacher/login"),
    ("POST","/api/teacher/activate"), ("POST","/api/teacher/logout"),
    ("POST","/api/student/login"), ("POST","/api/student/logout"),
}
def dependency_calls(node):
    for child in getattr(node,"dependencies",[]):
        yield child.call
        yield from dependency_calls(child)

inventory=[]
for route in routes:
    calls=list(dependency_calls(route.dependant))
    tree=ast.parse(textwrap.dedent(inspect.getsource(route.endpoint)))
    direct={n.func.id for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
    guards=[]
    if require_admin in calls or "require_admin" in direct: guards.append("admin")
    if require_teacher in calls or "require_teacher" in direct: guards.append("teacher")
    if "active_attempt" in direct: guards.append("student_attempt")
    if route.endpoint.__module__=="student" and route.endpoint.__name__=="me":
        # This endpoint has its own persisted-session query, not active_attempt.
        guards.append("student_session_manual")
    for method in sorted(route.methods):
        key=(method,route.path)
        inventory.append({"method":method,"path":route.path,"endpoint":route.endpoint.__module__+"."+route.endpoint.__name__,"classification":"public_or_session_entry" if key in public else "guard_detected" if guards else "manual_review","guards":guards})
assert public <= {(r["method"],r["path"]) for r in inventory}, "Public route inventory drift"
print(json.dumps(inventory,ensure_ascii=True,indent=2))
print("Authorization inventory:",dict(Counter(r["classification"] for r in inventory)))

# Fail closed on unclassified routes. Keep the diagnostic inventory above so
# CI identifies the exact endpoints that need a reviewed authorization policy.
unclassified = [(r["method"], r["path"], r["endpoint"]) for r in inventory
                if r["classification"] == "manual_review"]
assert not unclassified, ("Unclassified API authorization policies", unclassified)


# Verify malformed document handling without importing or persisting any content.
from fastapi import HTTPException
from exams import decode_exam_docx, decode_exam_xlsx, decode_portable_zip
for decoder in (decode_exam_docx, decode_exam_xlsx, decode_portable_zip):
    for payload in (b"", b"not an office or zip document", b"PK"):
        try:
            decoder(payload)
        except HTTPException as error:
            assert error.status_code == 422, (decoder.__name__, error.status_code)
        else:
            raise AssertionError(f"{decoder.__name__}: malformed document accepted")
print("Malformed document rejection: 9 checks")
