"""Idempotent expiry worker; database time is authoritative."""
import asyncio
import logging
import psycopg
log=logging.getLogger(__name__)

def expire_due():
    with psycopg.connect(connect_timeout=3) as conn:
        rows=conn.execute("""SELECT c.id,c.opened_at+c.duration_minutes*interval '1 minute'
            FROM convocations c WHERE c.status='open' AND (
                c.opened_at+c.duration_minutes*interval '1 minute'<=clock_timestamp()
                OR EXISTS (SELECT 1 FROM participants p WHERE p.convocation_id=c.id
                    AND p.started_at IS NOT NULL AND p.submitted_at IS NULL
                    AND p.effective_deadline<=clock_timestamp()
                    AND EXISTS (SELECT 1 FROM student_sessions s WHERE s.convocation_id=p.convocation_id AND s.position=p.position)))
            AND (NOT EXISTS (SELECT 1 FROM participants p WHERE p.convocation_id=c.id AND p.submitted_at IS NULL
                AND COALESCE(p.effective_deadline,c.opened_at+c.duration_minutes*interval '1 minute')>clock_timestamp())
                OR EXISTS (SELECT 1 FROM participants p WHERE p.convocation_id=c.id AND p.started_at IS NOT NULL
                    AND p.submitted_at IS NULL AND COALESCE(p.effective_deadline,c.opened_at+c.duration_minutes*interval '1 minute')<=clock_timestamp()))
            ORDER BY c.id FOR UPDATE OF c SKIP LOCKED LIMIT 50""").fetchall()
        closed=0
        for cid,ordinary_deadline in rows:
            conn.execute("""UPDATE participants SET submitted_at=COALESCE(effective_deadline,%s),finish_reason='timeout'
                WHERE convocation_id=%s AND started_at IS NOT NULL AND submitted_at IS NULL
                AND COALESCE(effective_deadline,%s)<=clock_timestamp()""",(ordinary_deadline,cid,ordinary_deadline))
            conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s AND expires_at<=clock_timestamp()",(cid,))
            pending=conn.execute("""SELECT 1 FROM participants WHERE convocation_id=%s AND submitted_at IS NULL
                AND COALESCE(effective_deadline,%s)>clock_timestamp() LIMIT 1""",(cid,ordinary_deadline)).fetchone()
            if pending:
                continue
            if conn.execute("SELECT %s>clock_timestamp()",(ordinary_deadline,)).fetchone()[0]:
                continue
            conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s",(cid,))
            conn.execute("""UPDATE convocations SET status='closed',closed_at=LEAST(clock_timestamp(),
                GREATEST(%s,COALESCE((SELECT max(effective_deadline) FROM participants WHERE convocation_id=%s),%s)))
                WHERE id=%s""",(ordinary_deadline,cid,ordinary_deadline,cid))
            conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"convocation_expired:{cid}",))
            closed+=1
    return closed

async def expiry_loop():
    while True:
        try:
            await asyncio.to_thread(expire_due)
        except Exception:
            log.exception("Convocation expiry worker failed")
        await asyncio.sleep(5)
