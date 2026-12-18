"""Bounded counters for invalid identifiers; never gate valid credentials globally."""
from datetime import timedelta
from fastapi import HTTPException

def reject_unknown(conn,scope,status,message):
    failures,blocked=conn.execute("SELECT failures,blocked_until FROM invalid_auth_guard WHERE scope=%s FOR UPDATE",(scope,)).fetchone()
    now=conn.execute("SELECT clock_timestamp()").fetchone()[0]
    if blocked and blocked>now:
        conn.commit()
        raise HTTPException(429,"Demasiados intentos")
    count=1 if blocked else failures+1
    conn.execute("UPDATE invalid_auth_guard SET failures=%s,blocked_until=%s WHERE scope=%s",(count,now+timedelta(minutes=1) if count>=30 else None,scope))
    conn.commit()
    raise HTTPException(status,message)
