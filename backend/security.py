import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
import psycopg

router = APIRouter(prefix="/api/admin")
hasher = PasswordHasher()
COOKIE = "ppdd_admin"

# All administrative credential mutations and login share this transaction lock.
ADMIN_AUTH_LOCK = 27002026

def lock_admin_auth(conn):
    conn.execute("SELECT pg_advisory_xact_lock(%s)", (ADMIN_AUTH_LOCK,))

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def verify(encoded, password):
    try:
        return hasher.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False

class Login(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=256)

@router.get("/status")
def status():
    with psycopg.connect() as conn:
        row=conn.execute("SELECT configured FROM admin_credentials WHERE id=1").fetchone()
        return {"configured": bool(row and row[0])}

@router.post("/login")
def login(body: Login, response: Response):
    token=secrets.token_urlsafe(32)
    error=None
    with psycopg.connect() as conn:
        lock_admin_auth(conn)
        now=datetime.now(timezone.utc)
        guard=conn.execute("SELECT failures,blocked_until FROM admin_login_guard WHERE id=1 FOR UPDATE").fetchone()
        row=conn.execute("SELECT password_hash,configured FROM admin_credentials WHERE id=1").fetchone()
        if not row or not row[1]:
            error=(403,"Complete la instalación desde el servidor")
        elif guard[1] and guard[1]>now:
            error=(429,"Demasiados intentos. Inténtelo más tarde")
        elif not (verify(row[0],body.password) and body.username=="admin"):
            failures=1 if guard[1] else guard[0]+1
            conn.execute("UPDATE admin_login_guard SET failures=%s,blocked_until=%s WHERE id=1",
                         (failures,now+timedelta(minutes=5) if failures>=5 else None))
            error=(401,"Credenciales incorrectas")
        else:
            conn.execute("UPDATE admin_login_guard SET failures=0,blocked_until=NULL WHERE id=1")
            conn.execute("DELETE FROM admin_sessions WHERE expires_at<=%s",(now,))
            conn.execute("INSERT INTO admin_sessions VALUES (%s,%s)",(digest(token),now+timedelta(hours=2)))
            conn.execute("INSERT INTO security_audit(event) VALUES (%s)",("admin_login",))
    if error:
        raise HTTPException(status_code=error[0],detail=error[1])
    response.set_cookie(COOKIE,token,max_age=7200,httponly=True,samesite="strict",secure=True,path="/api/admin")
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":True}

def require_admin(request: Request):
    token=request.cookies.get(COOKIE)
    if not token or len(token)>128:
        raise HTTPException(401,"Sesión requerida")
    with psycopg.connect() as conn:
        row=conn.execute("SELECT 1 FROM admin_sessions WHERE token_hash=%s AND expires_at>now()",(digest(token),)).fetchone()
    if not row:
        raise HTTPException(401,"Sesión no válida")

@router.get("/me")
def me(request: Request,response: Response):
    require_admin(request)
    response.headers["Cache-Control"]="no-store"
    return {"username":"admin","role":"administrator"}

@router.post("/logout")
def logout(request: Request,response: Response):
    token=request.cookies.get(COOKIE)
    if token and len(token)<=128:
        with psycopg.connect() as conn:
            revoked=conn.execute("DELETE FROM admin_sessions WHERE token_hash=%s RETURNING 1",(digest(token),)).fetchone()
            if revoked:
                conn.execute("INSERT INTO security_audit(event) VALUES (%s)",("admin_logout",))
    response.delete_cookie(COOKIE,path="/api/admin",secure=True,httponly=True,samesite="strict")
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":False}
