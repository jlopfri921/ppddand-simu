import asyncio
import json
from fastapi.exceptions import RequestValidationError
from app import validation_error

marker = "synthetic-private-value-for-test"
errors = [
    {"type":"string_too_long","loc":("body","password"),"msg":marker,"input":marker,"ctx":{"error":marker}},
    {"type":"extra_forbidden","loc":("body",marker),"msg":marker,"input":marker},
    {"type":"int_parsing","loc":("query","limit"),"msg":marker,"input":marker},
]
response = asyncio.run(validation_error(None, RequestValidationError(errors, body={"password":marker})))
assert response.status_code == 422
assert response.headers["cache-control"] == "no-store"
assert marker not in response.body.decode()
data = json.loads(response.body)
assert len(data["detail"]) == 3
assert [e["loc"] for e in data["detail"]] == [["body"],["body"],["query"]]
assert all(set(e) == {"type","loc","msg"} for e in data["detail"])
print("Validation privacy: sensitive values, context and unknown field names excluded")

import psycopg
from app import app, database_unavailable, database_error

for error, handler, status in (
    (psycopg.OperationalError(marker), database_unavailable, 503),
    (psycopg.IntegrityError(marker), database_error, 500),
    (psycopg.ProgrammingError(marker), database_error, 500),
):
    response = asyncio.run(handler(None, error))
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert marker not in response.body.decode()
    assert isinstance(json.loads(response.body)["detail"], str)
assert app.exception_handlers[psycopg.OperationalError] is database_unavailable
assert app.exception_handlers[psycopg.Error] is database_error
print("Database error privacy: operational, integrity and programming errors sanitized")
