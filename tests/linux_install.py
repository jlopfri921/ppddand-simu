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

def classroom(program,full=False):
    """Two isolated network namespaces on a disposable runner. No school LAN."""
    def root(*cmd):
        subprocess.run(["sudo",*cmd],check=True)
    suffix=["--completa"] if full else []
    mode="completa" if full else "prueba"
    address="192.168.249.1"
    for invalid in ("0.0.0.0/0","127.0.0.1/24","8.8.8.8/24","192.168.249.255/24","192.168.249.1/20"):
        assert subprocess.run([program,"aula",invalid,*suffix]).returncode!=0
    verify(mode)
    for ns,ip in (("desk", "192.168.249."),("outside","192.168.248.")):
        root("ip","netns","add",ns)
        root("ip","link","add","ppdd-"+ns,"type","veth","peer","name","peer-"+ns)
        root("ip","link","set","peer-"+ns,"netns",ns)
        root("ip","addr","add",ip+"1/24","dev","ppdd-"+ns)
        root("ip","link","set","ppdd-"+ns,"up")
        root("ip","-n",ns,"addr","add",ip+"2/24","dev","peer-"+ns)
        root("ip","-n",ns,"link","set","peer-"+ns,"up")
        root("ip","-n",ns,"route","add","default","via",ip+"1")
    subprocess.run([program,"aula",address+"/24",*suffix],check=True)
    cert=state/mode/"student_gateway.crt"
    def probe(ns,path,port=8444):
        return subprocess.run(["sudo","ip","netns","exec",ns,"curl","--noproxy","*","-sS",
            "--connect-timeout","4","--max-time","8","--cacert",str(cert),"-o","/dev/null",
            "-w","%{http_code}",f"https://{address}:{port}"+path],stdout=subprocess.PIPE,text=True)
    assert probe("desk","/").stdout=="200"
    assert probe("desk","/?comprobar=1").stdout=="200"
    assert probe("desk","/api/health").stdout=="200"
    for path in ("/api/admin/status","/api/teacher/me"):
        assert probe("desk",path).stdout=="404"
    assert probe("outside","/").stdout=="403"
    assert probe("desk","/",8443).returncode in (7,28)
    assert get(mode,"/api/health")["status"]=="ok"
    subprocess.run([program,"local",*suffix],check=True)
    assert probe("desk","/").returncode in (7,28)
    verify(mode)
    for ns in ("desk","outside"):
        root("ip","netns","del",ns)
    print("Classroom OK",mode,"student access, outside denied, local management, return to loopback",flush=True)

if __name__=="__main__":
    assert os.environ.get("GITHUB_ACTIONS")=="true" and not state.exists()
    print("::add-mask::"+password,flush=True)
    subprocess.run([deb,"comprobar"],check=True)
    interactive(deb,"probar",[("Elige una clave de prueba",password),("Repite la clave",password)])
    verify("prueba")
    stop(deb,"prueba")
    interactive(portable,"probar",[])
    verify("prueba")
    classroom(portable)
    stop(portable,"prueba")
    interactive(portable,"iniciar",[("Usuario inicial:","admin"),("Contraseña inicial:","admin"),
        ("Nueva contraseña",password),("Repita la contraseña:",password),("Contraseña actual:",password),
        ("Pregunta secreta complementaria:","Synthetic question"),("Respuesta secreta:",password)])
    verify("completa")
    stop(portable,"completa")
    interactive(deb,"iniciar",[])
    verify("completa")
    classroom(deb,True)
    stop(deb,"completa")
