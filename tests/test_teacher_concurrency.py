"""Exercise both transaction orderings using a disposable PostgreSQL database."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic, sleep
import secrets
import psycopg
from fastapi import HTTPException
from teachers import TeacherPrincipal, recheck_teacher_write
from security import digest

def wait_blocked(pid):
    deadline=monotonic()+8
    with psycopg.connect(autocommit=True) as observer:
        while monotonic()<deadline:
            if observer.execute("SELECT cardinality(pg_blocking_pids(%s)) > 0",(pid,)).fetchone()[0]:
                return
            sleep(.05)
    raise AssertionError("Expected competing transaction to wait for a lock")

def worker(action, ready, pids):
    with psycopg.connect() as c:
        c.execute("SET LOCAL lock_timeout='12s'")
        pids.append(c.info.backend_pid)
        ready.set()
        try:
            action(c)
        except HTTPException as e:
            assert e.status_code==401
            return "revoked"
        return "ok"

with psycopg.connect() as c:
    suffix=secrets.token_hex(8)
    tid=c.execute("INSERT INTO teachers(idea_id,email,roles) VALUES (%s,%s,ARRAY['manager']) RETURNING id",("ci_concurrent_"+suffix,suffix+"@example.invalid")).fetchone()[0]

def new_session():
    token=digest(secrets.token_urlsafe(32))
    with psycopg.connect() as c:
        c.execute("INSERT INTO teacher_sessions VALUES (%s,%s,now()+interval '2 hours')",(token,tid))
    return TeacherPrincipal({"id":tid,"roles":["manager"]},token)

def revoke(c):
    c.execute("UPDATE teachers SET roles=ARRAY['corrector'] WHERE id=%s",(tid,))
    c.execute("DELETE FROM teacher_sessions WHERE teacher_id=%s",(tid,))

try:
    principal=new_session()
    # Revocation wins: the waiting operation must observe the deleted session.
    with ThreadPoolExecutor(max_workers=1) as pool:
        with psycopg.connect() as rev:
            revoke(rev)
            ready=Event(); pids=[]
            future=pool.submit(worker,lambda c:recheck_teacher_write(c,principal),ready,pids)
            assert ready.wait(5)
            wait_blocked(pids[0])
            rev.commit()
        assert future.result(timeout=15)=="revoked"
    with psycopg.connect() as c:
        c.execute("UPDATE teachers SET roles=ARRAY['manager'] WHERE id=%s",(tid,))
    principal=new_session()
    # Authorized operation wins: revocation waits until its transaction commits.
    with ThreadPoolExecutor(max_workers=1) as pool:
        with psycopg.connect() as writer:
            recheck_teacher_write(writer,principal)
            ready=Event(); pids=[]
            future=pool.submit(worker,revoke,ready,pids)
            assert ready.wait(5)
            wait_blocked(pids[0])
            writer.commit()
        assert future.result(timeout=15)=="ok"
    with psycopg.connect() as c:
        try:
            recheck_teacher_write(c,principal)
        except HTTPException as e:
            assert e.status_code==401
        else:
            raise AssertionError("Revoked session accepted")
finally:
    with psycopg.connect() as c:
        c.execute("DELETE FROM teachers WHERE id=%s",(tid,))
print("AUTH05 concurrent revocation: both transaction orderings passed")
