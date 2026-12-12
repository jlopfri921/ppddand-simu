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
