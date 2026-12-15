"""Integration test for the packaged launchers on a disposable Ubuntu runner."""
import errno, hashlib, json, os, pty, secrets, select, ssl, subprocess, time
from pathlib import Path
from urllib.request import build_opener, HTTPSHandler, ProxyHandler, Request
from urllib.error import HTTPError

home = Path.home()
portable = str(home / ".local/bin/ppddand")
deb = "/usr/bin/ppddand"
state = home / ".local/share/ppddand-simu"
password = secrets.token_urlsafe(27)

def interactive(program, action, prompts):
    pid, fd = pty.fork()
    if pid == 0:
        os.execv(program, [program, action])
    pending = list(prompts)
    buf = b""
    deadline = time.monotonic()+660
    while True:
        if time.monotonic()>deadline:
            os.kill(pid, 15)
            raise TimeoutError("Installer deadline exceeded")
        if not select.select([fd],[],[],5)[0]:
            continue
        try:
            block = os.read(fd, 16384)
        except OSError as exc:
            if exc.errno==errno.EIO: break
            raise
        if not block: break
        buf = (buf+block)[-8000:]
        if pending and pending[0][0].encode() in buf:
            _, answer = pending.pop(0)
            os.write(fd,answer.encode()+b"\n")
            buf=b""
    os.close(fd)
    _,status=os.waitpid(pid,0)
    if status or pending:
        tail=buf.decode(errors="replace").replace(password,"[redacted]")
        raise RuntimeError(f"{action} failed ({status}, {len(pending)} prompts left)\n"+tail[-1800:])
    print(program,action,"OK",flush=True)

def get(mode,path,payload=None,student=False):
    gateway="student_gateway" if student else "gateway"
    cert=state/mode/(gateway+".crt")
    ctx=ssl.create_default_context(cafile=str(cert))
    opener=build_opener(ProxyHandler({}),HTTPSHandler(context=ctx))
    req=Request("https://localhost:"+("8444" if student else "8443")+path,
        data=json.dumps(payload).encode() if payload else None,headers={"Content-Type":"application/json"})
    with opener.open(req,timeout=12) as result:
        return json.load(result) if path.startswith("/api/") else result.read()

def verify(mode):
    for student in (False,True):
        assert get(mode,"/api/health",student=student)["version"]=="1.0.0"
        assert b"<html" in get(mode,"/",student=student).lower()
    try: get(mode,"/api/admin/status",student=True)
    except HTTPError as exc: assert exc.code in (403,404)
    else: raise AssertionError("Unexpected student access")
    assert (state/mode/".env").stat().st_mode & 0o777 == 0o600
    if mode=="prueba":
        assert get(mode,"/api/teacher/login",{"idea_id":"docente","password":password})["authenticated"]
    else:
        assert get(mode,"/api/admin/status")["configured"]
        pdf=state/mode/"recuperacion.pdf"
        assert pdf.stat().st_mode & 0o777==0o600 and pdf.read_bytes().startswith(b"%PDF-")
    print("Both portals, certificate trust, role isolation and credentials OK",flush=True)

def stop(program,mode):
    subprocess.run([program,"detener"]+([] if mode=="prueba" else ["--completa"]),check=True)

if __name__=="__main__":
    assert os.environ.get("GITHUB_ACTIONS")=="true" and not state.exists()
    print("::add-mask::"+password,flush=True)
    subprocess.run([deb,"comprobar"],check=True)
    interactive(deb,"probar",[("Elige una clave de prueba",password),("Repite la clave",password)])
    verify("prueba")
    stop(deb,"prueba")
    interactive(portable,"probar",[])
    verify("prueba")
    stop(portable,"prueba")
    interactive(portable,"iniciar",[("Usuario inicial:","admin"),("Contraseña inicial:","admin"),
        ("Nueva contraseña",password),("Repita la contraseña:",password),("Contraseña actual:",password),
        ("Pregunta secreta complementaria:","Synthetic question"),("Respuesta secreta:",password)])
    verify("completa")
    stop(portable,"completa")
    interactive(deb,"iniciar",[])
    verify("completa")
    stop(deb,"completa")
