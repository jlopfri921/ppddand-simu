from datetime import datetime, timedelta, timezone
from typing import Literal
import secrets
import psycopg
from psycopg.rows import dict_row
from psycopg.errors import UniqueViolation
from fastapi import APIRouter, Depends, HTTPException, Response, Request
from pydantic import BaseModel, Field
from security import require_admin, hasher, digest, verify
from auth_limits import reject_unknown

router=APIRouter()
Role=Literal["manager","applicator","corrector","analysis","results","leadership"]
class TeacherInput(BaseModel):
    idea_id:str=Field(pattern=r"^[a-zA-Z0-9._-]{1,100}$")
    email:str=Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",max_length=254)
    roles:list[Role]=Field(min_length=1,max_length=6)
class Activation(BaseModel):
    code:str=Field(min_length=32,max_length=100)
    password:str=Field(min_length=12,max_length=256)
class Permissions(BaseModel):
    enabled:bool
    roles:list[Role]=Field(min_length=1,max_length=6)

def audit(conn,event,teacher_id):
    conn.execute("INSERT INTO security_audit(event) VALUES (%s)",(f"{event}:{teacher_id}",))
def issue():
    code=secrets.token_urlsafe(32)
    return code,digest(code),datetime.now(timezone.utc)+timedelta(hours=24)

@router.get("/api/admin/teachers",dependencies=[Depends(require_admin)])
def list_teachers(response:Response):
    response.headers["Cache-Control"]="no-store"
    with psycopg.connect(row_factory=dict_row) as conn:
        return {"teachers":conn.execute("SELECT id,idea_id,email,roles,enabled,password_hash IS NOT NULL AS activated FROM teachers ORDER BY idea_id").fetchall()}

@router.post("/api/admin/teachers",status_code=201,dependencies=[Depends(require_admin)])
def add_teacher(body:TeacherInput,response:Response):
    code,h,expiry=issue()
    try:
        with psycopg.connect() as conn:
            row=conn.execute("INSERT INTO teachers(idea_id,email,roles,activation_hash,activation_expires) VALUES (%s,%s,%s,%s,%s) RETURNING id",(body.idea_id.lower(),body.email.lower(),sorted(set(body.roles)),h,expiry)).fetchone()
            audit(conn,"teacher_created",row[0])
    except UniqueViolation:
        raise HTTPException(409,"Identificador o correo existente")
    response.headers["Cache-Control"]="no-store"
    return {"id":row[0],"activation_code":code,"expires_at":expiry}

@router.put("/api/admin/teachers/{teacher_id}/permissions",dependencies=[Depends(require_admin)])
def permissions(teacher_id:int,body:Permissions):
    with psycopg.connect() as conn:
        row=conn.execute("UPDATE teachers SET enabled=%s,roles=%s WHERE id=%s RETURNING id",(body.enabled,sorted(set(body.roles)),teacher_id)).fetchone()
        if not row: raise HTTPException(404,"Docente inexistente")
        conn.execute("DELETE FROM teacher_sessions WHERE teacher_id=%s",(teacher_id,))
        if not body.enabled:
            conn.execute("UPDATE teachers SET activation_hash=NULL,activation_expires=NULL WHERE id=%s",(teacher_id,))
        audit(conn,"teacher_permissions_changed",teacher_id)
    return {"ok":True}

@router.post("/api/admin/teachers/{teacher_id}/activation",dependencies=[Depends(require_admin)])
def reissue(teacher_id:int,response:Response):
    code,h,expiry=issue()
    with psycopg.connect() as conn:
        row=conn.execute("UPDATE teachers SET activation_hash=%s,activation_expires=%s WHERE id=%s AND enabled AND password_hash IS NULL RETURNING id",(h,expiry,teacher_id)).fetchone()
        if not row: raise HTTPException(409,"Docente no disponible para activación")
        audit(conn,"teacher_activation_reissued",teacher_id)
    response.headers["Cache-Control"]="no-store"
    return {"activation_code":code,"expires_at":expiry}

@router.post("/api/teacher/activate")
def activate(body:Activation,response:Response):
    if body.password.casefold()=="admin": raise HTTPException(422,"Contraseña no válida")
    with psycopg.connect() as conn:
        row=conn.execute("SELECT id FROM teachers WHERE activation_hash=%s AND activation_expires>now() AND enabled AND password_hash IS NULL FOR UPDATE",(digest(body.code),)).fetchone()
        if not row: reject_unknown(conn,"activation",400,"Código no válido o caducado")
        conn.execute("UPDATE teachers SET password_hash=%s,activation_hash=NULL,activation_expires=NULL WHERE id=%s",(hasher.hash(body.password),row[0]))
        audit(conn,"teacher_activated",row[0])
    response.headers["Cache-Control"]="no-store"
    return {"activated":True}

COOKIE="ppdd_teacher"
DUMMY_HASH=hasher.hash(secrets.token_urlsafe(32))
class TeacherLogin(BaseModel):
    idea_id:str=Field(max_length=100)
    password:str=Field(max_length=256)

@router.post("/api/teacher/login")
def login(body:TeacherLogin,response:Response):
    now=datetime.now(timezone.utc)
    error=None
    token=secrets.token_urlsafe(32)
    with psycopg.connect() as conn:
        row=conn.execute("SELECT id,password_hash,enabled,login_failures,login_blocked_until FROM teachers WHERE idea_id=%s FOR UPDATE",(body.idea_id.lower(),)).fetchone()
        # The legacy singleton now limits unknown identities only; it cannot block a known account.
        guard=row[3:5] if row else conn.execute("SELECT failures,blocked_until FROM teacher_login_guard WHERE id=1 FOR UPDATE").fetchone()
        now=datetime.now(timezone.utc)
        if guard[1] and guard[1]>now:
            error=(429,"Demasiados intentos")
        else:
            valid=verify(row[1] if row and row[1] else DUMMY_HASH,body.password)
            if not (row and row[1] and row[2] and valid):
                n=1 if guard[1] else guard[0]+1
                blocked=now+timedelta(minutes=5) if n>=10 else None
                if row:
                    conn.execute("UPDATE teachers SET login_failures=%s,login_blocked_until=%s WHERE id=%s",(n,blocked,row[0]))
                else:
                    conn.execute("UPDATE teacher_login_guard SET failures=%s,blocked_until=%s WHERE id=1",(n,blocked))
                error=(401,"Credenciales incorrectas")
            else:
                conn.execute("UPDATE teachers SET login_failures=0,login_blocked_until=NULL WHERE id=%s",(row[0],))
                conn.execute("DELETE FROM teacher_sessions WHERE expires_at<=now()")
                conn.execute("INSERT INTO teacher_sessions VALUES (%s,%s,%s)",(digest(token),row[0],now+timedelta(hours=2)))
                audit(conn,"teacher_login",row[0])
    if error: raise HTTPException(*error)
    response.set_cookie(COOKIE,token,max_age=7200,httponly=True,secure=True,samesite="strict",path="/api/teacher")
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":True}

def require_teacher(request:Request):
    token=request.cookies.get(COOKIE)
    if not token or len(token)>128: raise HTTPException(401,"Sesión requerida")
    with psycopg.connect(row_factory=dict_row) as conn:
        row=conn.execute("SELECT t.id,t.idea_id,t.roles FROM teacher_sessions s JOIN teachers t ON t.id=s.teacher_id WHERE s.token_hash=%s AND s.expires_at>now() AND t.enabled",(digest(token),)).fetchone()
    if not row: raise HTTPException(401,"Sesión no válida")
    # Keep the digest on a private attribute, never in the JSON mapping returned by /me.
    return TeacherPrincipal(row,digest(token))

class TeacherPrincipal(dict):
    def __init__(self,row,session_hash):
        super().__init__(row)
        self.session_hash=session_hash

def recheck_teacher_write(conn,user):
    """Lock the actor before business rows, then verify the exact session again."""
    actor=conn.execute("SELECT id FROM teachers WHERE id=%s AND enabled FOR UPDATE",(user["id"],)).fetchone()
    if not actor:
        raise HTTPException(401,"Sesión no válida")
    # Separate statement after the lock: a concurrent permissions update may have
    # removed the session while we were waiting for the teacher row.
    session=conn.execute("SELECT 1 FROM teacher_sessions WHERE teacher_id=%s AND token_hash=%s AND expires_at>clock_timestamp() FOR SHARE",(user["id"],user.session_hash)).fetchone()
    if not session:
        raise HTTPException(401,"Sesión no válida")

def require_roles(*allowed):
    def check(user=Depends(require_teacher)):
        if not set(user["roles"]).intersection(allowed): raise HTTPException(403,"Permiso insuficiente")
        return user
    return check

@router.get("/api/teacher/me")
def me(response:Response,user=Depends(require_teacher)):
    response.headers["Cache-Control"]="no-store"
    return user

@router.get("/api/teacher/spaces/{space}")
def space_access(space:str,user=Depends(require_teacher)):
    allowed={"manager":["manager"],"applicator":["applicator"],"corrector":["corrector"],"analysis":["analysis","leadership"],"results":["results","leadership"],"help":["manager","applicator","corrector","analysis","results","leadership"]}
    if space not in allowed: raise HTTPException(404,"Espacio inexistente")
    if not set(user["roles"]).intersection(allowed[space]): raise HTTPException(403,"Permiso insuficiente")
    return {"space":space,"available":space in ("manager","applicator","corrector","analysis","results"),"message":"Gestión inicial de convocatorias" if space in ("manager","applicator") else "Corrección de convocatorias" if space=="corrector" else "Análisis agregado de convocatorias" if space=="analysis" else "Borradores de informes institucionales" if space=="results" else "Módulo pendiente de implementación"}

@router.post("/api/teacher/logout")
def logout(request:Request,response:Response):
    token=request.cookies.get(COOKIE)
    if token and len(token)<=128:
        with psycopg.connect() as conn:
            conn.execute("DELETE FROM teacher_sessions WHERE token_hash=%s",(digest(token),))
    response.delete_cookie(COOKIE,path="/api/teacher",secure=True,httponly=True,samesite="strict")
    response.headers["Cache-Control"]="no-store"
    return {"authenticated":False}

def owned_draft(conn,cid,user):
    row=conn.execute("SELECT c.id,g.capacity FROM convocations c JOIN training_groups g ON g.id=c.group_id WHERE c.id=%s AND c.created_by=%s AND c.status='draft' FOR UPDATE OF c",(cid,user["id"])).fetchone()
    if not row: raise HTTPException(404,"Borrador no disponible")
    return row

class TeacherBatch(BaseModel):
    teachers:list[TeacherInput]=Field(min_length=1,max_length=100)
    apply:bool=False

@router.post("/api/admin/teachers/batch",dependencies=[Depends(require_admin)])
def teacher_batch(body:TeacherBatch,response:Response):
    response.headers["Cache-Control"]="no-store"
    ids=[t.idea_id.lower() for t in body.teachers]
    emails=[t.email.lower() for t in body.teachers]
    if len(set(ids))!=len(ids) or len(set(emails))!=len(emails):raise HTTPException(422,"IdEA o correo duplicado en el lote")
    try:
        with psycopg.connect() as conn:
            if conn.execute("SELECT 1 FROM teachers WHERE idea_id=ANY(%s) OR email=ANY(%s)",(ids,emails)).fetchone():
                raise HTTPException(409,"Hay cuentas existentes. Retíralas del lote.")
            if body.apply:
                for tid,email,t in zip(ids,emails,body.teachers):
                    row=conn.execute("INSERT INTO teachers(idea_id,email,roles) VALUES(%s,%s,%s) RETURNING id",(tid,email,sorted(set(t.roles)))).fetchone()
                    audit(conn,"batch_teacher_created",row[0])
    except UniqueViolation:
        raise HTTPException(409,"IdEA o correo existente. No se creó ninguna cuenta.")
    return {"count":len(ids),"applied":body.apply}

class BatchPermissions(BaseModel):
    teacher_ids:list[int]=Field(min_length=1,max_length=100)
    operation:Literal["enable","disable","add"]
    roles:list[Role]=Field(default_factory=list,max_length=6)

@router.put("/api/admin/teachers/batch-permissions",dependencies=[Depends(require_admin)])
def batch_permissions(body:BatchPermissions):
    if body.operation=="add" and not body.roles:raise HTTPException(422,"Seleccione permisos")
    with psycopg.connect() as conn:
        for tid in sorted(set(body.teacher_ids)):
            row=conn.execute("SELECT enabled,roles FROM teachers WHERE id=%s FOR UPDATE",(tid,)).fetchone()
            if not row:raise HTTPException(409,"Actualice el listado")
            enabled=row[0] if body.operation=="add" else body.operation=="enable"
            roles=sorted(set(row[1]+(body.roles if body.operation=="add" else [])))
            conn.execute("UPDATE teachers SET enabled=%s,roles=%s WHERE id=%s",(enabled,roles,tid))
            if not enabled:conn.execute("UPDATE teachers SET activation_hash=NULL,activation_expires=NULL WHERE id=%s",(tid,))
            conn.execute("DELETE FROM teacher_sessions WHERE teacher_id=%s",(tid,))
            audit(conn,"batch_permissions_"+body.operation,tid)
    return {"ok":True}
