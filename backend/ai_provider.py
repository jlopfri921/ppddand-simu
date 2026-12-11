"""Optional server-configured generation. Never called by student or exam runtime."""
import os
import json
import threading
import urllib.request
import urllib.error
from urllib.parse import urlsplit
from fastapi import APIRouter,Depends,HTTPException,Response
from teachers import require_roles

router=APIRouter(prefix="/api/teacher/ai")
manager=require_roles("manager")
MAX_RESPONSE=1024*1024
MAX_PROMPT=24000
slot=threading.BoundedSemaphore(1)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None

def configuration():
    if os.getenv("SIMU_AI_ENABLED","").lower() not in ("1","true"):
        return None
    provider=os.getenv("SIMU_AI_PROVIDER","ollama")
    if provider!="ollama":raise HTTPException(503,"Proveedor no soportado")
    url=os.getenv("SIMU_OLLAMA_URL","http://host.docker.internal:11434").rstrip("/")
    try:
        parts=urlsplit(url)
        if parts.scheme not in ("http","https") or not parts.hostname or parts.username or parts.password or parts.query or parts.fragment or parts.path:raise ValueError()
        _=parts.port
    except ValueError:raise HTTPException(503,"Configuración de IA no válida")
    models=list(dict.fromkeys(m.strip() for m in os.getenv("SIMU_AI_MODELS","").split(",") if m.strip()))
    if not models or len(models)>20 or any(len(m)>160 for m in models):raise HTTPException(503,"Configure los modelos autorizados")
    return {"provider":provider,"url":url,"models":models}

def call_ollama(config,path,body=None,timeout=10):
    # URL is deployment-controlled, not supplied by a browser or generated content.
    if path not in ("/api/tags","/api/generate"):raise ValueError("Invalid provider operation")
    raw=None if body is None else json.dumps(body,ensure_ascii=False).encode("utf-8")
    request=urllib.request.Request(config["url"]+path,data=raw,headers={"Content-Type":"application/json","Accept":"application/json"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with opener.open(request,timeout=timeout) as response:
            data=response.read(MAX_RESPONSE+1)
        if len(data)>MAX_RESPONSE:raise ValueError("Oversized response")
        result=json.loads(data)
        if not isinstance(result,dict):raise ValueError("Invalid response")
        return result
    except (OSError,ValueError,urllib.error.URLError):
        raise HTTPException(502,"Proveedor de IA no disponible o respuesta no válida")

def generate_json(model,system,prompt,schema):
    config=configuration()
    if not config:raise HTTPException(503,"Generación de IA desactivada")
    if model not in config["models"]:raise HTTPException(422,"Modelo no autorizado")
    if len(prompt)+len(system)>MAX_PROMPT:raise HTTPException(422,"Solicitud demasiado extensa")
    if not slot.acquire(blocking=False):raise HTTPException(429,"Generación ocupada")
    try:
        result=call_ollama(config,"/api/generate",{"model":model,"system":system,"prompt":prompt,"format":schema,"stream":False,"options":{"temperature":0.3,"num_predict":4096}},timeout=120)
        if result.get("done") is not True:raise HTTPException(502,"Generación incompleta")
        try:
            content=json.loads(result["response"])
            if not isinstance(content,dict):raise ValueError()
        except (KeyError,TypeError,ValueError):raise HTTPException(502,"La IA no devolvió un objeto JSON válido")
        return content
    finally:
        slot.release()

@router.get("/configuration")
def status(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    config=configuration()
    return {"enabled":bool(config),"provider":config["provider"] if config else None,"models":config["models"] if config else [],"draft_only":True}

@router.get("/connection")
def connection(response:Response,user=Depends(manager)):
    response.headers["Cache-Control"]="no-store"
    config=configuration()
    if not config:raise HTTPException(503,"Generación de IA desactivada")
    if not slot.acquire(blocking=False):raise HTTPException(429,"Proveedor ocupado")
    try:
        result=call_ollama(config,"/api/tags")
        entries=result.get("models",[])
        if not isinstance(entries,list):raise HTTPException(502,"Catálogo de modelos no válido")
        installed={m.get("name") for m in entries if isinstance(m,dict) and isinstance(m.get("name"),str)}
        return {"connected":True,"models":[{"name":m,"available":m in installed} for m in config["models"]]}
    finally:slot.release()
