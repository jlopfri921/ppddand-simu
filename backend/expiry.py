"""Idempotent expiry worker; database time is authoritative."""
import asyncio
import logging
import psycopg
log=logging.getLogger(__name__)

def expire_due():
    with psycopg.connect(connect_timeout=3) as conn:
        rows=conn.execute("SELECT id,opened_at+duration_minutes*interval '1 minute' FROM convocations WHERE status='open' AND opened_at+duration_minutes*interval '1 minute'<=clock_timestamp() ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 50").fetchall()
        for cid,deadline in rows:
            conn.execute("UPDATE participants SET submitted_at=%s,finish_reason='timeout' WHERE convocation_id=%s AND started_at IS NOT NULL AND submitted_at IS NULL",(deadline,cid))
            conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s",(cid,))
            conn.execute("UPDATE convocations SET status='closed',closed_at=%s WHERE id=%s",(deadline,cid))
            conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_expired:{cid}",))
    return len(rows)

async def expiry_loop():
    while True:
        try:
            await asyncio.to_thread(expire_due)
        except Exception:
            log.exception("Convocation expiry worker failed")
        await asyncio.sleep(5)
