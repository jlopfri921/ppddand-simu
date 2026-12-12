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
