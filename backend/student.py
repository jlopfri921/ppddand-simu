import secrets
import hmac
from datetime import datetime,timezone
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter,HTTPException,Response,Request
from pydantic import BaseModel,Field
from security import digest

router=APIRouter(prefix="/api/student")
COOKIE="ppdd_student"
class Login(BaseModel):
    convocation:str=Field(pattern=r"^SIM-[1-9][0-9]{0,8}$")
    username:str=Field(pattern=r"^SIM[1-9][0-9]{0,8}-[0-9]{2}$")
    password:str=Field(min_length=16,max_length=64)

@router.post("/login")
def login(body:Login,response:Response):
    cid=int(body.convocation[4:])
    pos=int(body.username.rsplit("-",1)[1])
    if body.username!=f"SIM{cid}-{pos:02d}" or not 1<=pos<=33:
        raise HTTPException(401,"Credenciales incorrectas o prueba no disponible")
    token=secrets.token_urlsafe(32)
    with psycopg.connect() as conn:
        c=conn.execute("SELECT opened_at+duration_minutes*interval '1 minute' FROM convocations WHERE id=%s AND status='open' FOR UPDATE",(cid,)).fetchone()
        if not c or c[0]<=datetime.now(timezone.utc):
            raise HTTPException(401,"Credenciales incorrectas o prueba no disponible")
        p=conn.execute("SELECT password_hash FROM participants WHERE convocation_id=%s AND position=%s",(cid,pos)).fetchone()
        if not p or not hmac.compare_digest(p[0],digest(body.password)):
            raise HTTPException(401,"Credenciales incorrectas o prueba no disponible")
        conn.execute("DELETE FROM student_sessions WHERE convocation_id=%s AND position=%s",(cid,pos))
        conn.execute("INSERT INTO student_sessions(token_hash,convocation_id,position,expires_at) VALUES (%s,%s,%s,%s)",(digest(token),cid,pos,c[0]))
    response.set_cookie(COOKIE,token,httponly=True,secure=True,samesite="strict",path="/api/student",expires=c[0])
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":True}

@router.get("/me")
def me(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if not token or len(token)>128: raise HTTPException(401,"Sesión requerida")
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT s.convocation_id,s.position,s.expires_at,c.title,c.part,c.duration_minutes FROM student_sessions s JOIN convocations c ON c.id=s.convocation_id WHERE s.token_hash=%s AND s.expires_at>now() AND c.status='open'",(digest(token),)).fetchone()
    if not row: raise HTTPException(401,"Sesión no disponible")
    response.headers["Cache-Control"]="no-store"
    return row

@router.post("/logout")
def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if token and len(token)<=128:
        with psycopg.connect() as conn:
            conn.execute("DELETE FROM student_sessions WHERE token_hash=%s",(digest(token),))
    response.delete_cookie(COOKIE,path="/api/student",secure=True,httponly=True,samesite="strict")
    return {"authenticated":False}
