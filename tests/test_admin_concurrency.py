"""Run before administrator initialization, only against disposable CI PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic,sleep
import secrets
import psycopg
from fastapi import HTTPException,Response
from security import Login,login,lock_admin_auth,hasher

old=secrets.token_urlsafe(24)
new=secrets.token_urlsafe(24)
with psycopg.connect() as c:
    assert not c.execute("SELECT 1 FROM admin_credentials").fetchone()
    c.execute("INSERT INTO admin_credentials(id,password_hash,configured) VALUES (1,%s,true)",(hasher.hash(old),))

def attempt(password,ready):
    ready.set()
    try:
        login(Login(username="admin",password=password),Response())
        return 200
    except HTTPException as e:
        return e.status_code

try:
    with ThreadPoolExecutor(max_workers=1) as pool:
        with psycopg.connect() as rot:
            lock_admin_auth(rot)
            rot.execute("UPDATE admin_credentials SET password_hash=%s WHERE id=1",(hasher.hash(new),))
            rot.execute("DELETE FROM admin_sessions")
            ready=Event()
            future=pool.submit(attempt,old,ready)
            assert ready.wait(5)
            deadline=monotonic()+8
            with psycopg.connect(autocommit=True) as observer:
                while monotonic()<deadline:
                    if observer.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE pid<>pg_backend_pid() AND wait_event_type='Lock' AND query LIKE 'SELECT pg_advisory_xact_lock%')").fetchone()[0]:
                        break
                    sleep(.05)
                else:
                    raise AssertionError("Login did not wait for credential rotation")
            rot.commit()
        assert future.result(timeout=15)==401
    assert attempt(new,Event())==200
    with psycopg.connect() as c:
        assert c.execute("SELECT count(*) FROM admin_sessions").fetchone()[0]==1
finally:
    with psycopg.connect() as c:
        lock_admin_auth(c)
        c.execute("DELETE FROM admin_sessions")
        c.execute("DELETE FROM admin_credentials WHERE id=1")
        c.execute("UPDATE admin_login_guard SET failures=0,blocked_until=NULL WHERE id=1")
print("AUTH01 concurrent credential rotation passed")
