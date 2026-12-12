from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import psycopg
import asyncio
from contextlib import asynccontextmanager,suppress
from expiry import expiry_loop

@asynccontextmanager
async def lifespan(app):
    task=asyncio.create_task(expiry_loop())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

app = FastAPI(title="PPDDAND-SIMU", version="0.1.0-dev", docs_url=None, redoc_url=None, lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Never echo submitted values, exception context or unknown field names.
    # Keep the existing 422 detail-list contract for client compatibility.
    detail = [{"type": "validation_error", "loc": [str(error.get("loc", ("body",))[0]) if error.get("loc") and error["loc"][0] in ("body", "query", "path", "header", "cookie") else "request"], "msg": "Dato no válido"} for error in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": detail}, headers={"Cache-Control": "no-store"})

@app.exception_handler(psycopg.OperationalError)
async def database_unavailable(request: Request, exc: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={"detail": "Base de datos no disponible"}, headers={"Cache-Control": "no-store"})

@app.exception_handler(psycopg.Error)
async def database_error(request: Request, exc: psycopg.Error):
    return JSONResponse(status_code=500, content={"detail": "No se pudo completar la operación"}, headers={"Cache-Control": "no-store"})

@app.get("/api/health")
def health():
    try:
        with psycopg.connect(connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Base de datos no disponible")
    return {"status": "ok", "database": "postgresql", "version": app.version}

@app.get("/api/spaces")
def spaces():
    return {"spaces": [
        {"id":"student","name":"Alumnado","description":"Entrenamiento y simulacros"},
        {"id":"manager","name":"Gestor y aplicador","description":"Convocatorias y contenidos"},
        {"id":"corrector","name":"Corrector","description":"Pautas y rúbricas"},
        {"id":"admin","name":"Administración","description":"Centro y seguridad"},
        {"id":"analysis","name":"Análisis","description":"Indicadores y comparaciones"},
        {"id":"results","name":"Informes","description":"Informes de evaluación y mejora por destinatario"},
        {"id":"help","name":"Formación y ayuda","description":"Guías y prácticas docentes"}
    ]}


@app.get("/api/public/identity")
def public_identity():
    from fastapi.responses import JSONResponse
    try:
        with psycopg.connect(connect_timeout=3) as conn:
            row=conn.execute("SELECT name FROM institution WHERE id=1").fetchone()
    except psycopg.Error:
        raise HTTPException(status_code=503,detail="Identificación institucional no disponible")
    return JSONResponse({"center_name":row[0] if row else None,"official_assessment":False,"version":app.version},headers={"Cache-Control":"no-store"})


@app.get("/api/catalog/subjects")
def subjects():
    try:
        with psycopg.connect(connect_timeout=3) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT code, name, language FROM subjects WHERE active ORDER BY id")
                return {"subjects":[{"code":c,"name":n,"language":l} for c,n,l in cur.fetchall()]}
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Catálogo no disponible")

from security import router as admin_router
app.include_router(admin_router)

from institution import router as institution_router
app.include_router(institution_router)

from teachers import router as teachers_router
app.include_router(teachers_router)

from convocations import router as convocations_router
app.include_router(convocations_router)

from exams import router as exams_router
app.include_router(exams_router)
from profile_management import router as profile_management_router
app.include_router(profile_management_router)

from student import router as student_router
app.include_router(student_router)

from correction import router as correction_router
app.include_router(correction_router)

from rubrics import router as rubrics_router
app.include_router(rubrics_router)

from bank import router as bank_router
app.include_router(bank_router)

from stimuli import router as stimuli_router
app.include_router(stimuli_router)

from media import router as media_router
app.include_router(media_router)

from campaigns import router as campaigns_router
app.include_router(campaigns_router)

from ai_provider import router as ai_router
app.include_router(ai_router)

from released import router as released_router
app.include_router(released_router)
