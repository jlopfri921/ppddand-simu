from itertools import combinations
from fastapi import HTTPException
from teachers import require_roles, space_access

roles=("manager","applicator","corrector","analysis","results","leadership")
policy={
    "manager":{"manager"},
    "applicator":{"applicator"},
    "corrector":{"corrector"},
    "analysis":{"analysis","leadership"},
    "results":{"results","leadership"},
    "help":set(roles),
}
def permitted(call):
    try:
        call()
        return True
    except HTTPException as error:
        assert error.status_code==403
        return False

checks=0
for size in range(len(roles)+1):
    for selected in combinations(roles,size):
        user={"id":1,"idea_id":"synthetic","roles":list(selected)}
        for space,allowed in policy.items():
            expected=bool(set(selected)&allowed)
            assert permitted(lambda:space_access(space,user))==expected,(selected,space)
            assert permitted(lambda:require_roles(*allowed)(user))==expected,(selected,space)
            checks+=2
try:
    space_access("nonexistent",{"roles":list(roles)})
except HTTPException as error:
    assert error.status_code==404
else:
    raise AssertionError("Unknown space accepted")
print(f"Teacher role policy: {checks} checks across 64 role combinations, plus unknown space rejection")
