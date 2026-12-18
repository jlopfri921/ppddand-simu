"""Aplicación de perfiles desde la consola del servidor. Python 3.9+."""
import argparse
import contextlib
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import webbrowser
from dominio import IMAGE, PORTS, ROOT, check_local, docker, hostname, local_pair, require, rules

BASE=Path(__file__).resolve().parents[1]
HOME=Path.home()/".ppdd-red"
WIN=sys.platform=="win32"
NAMES=("staff","pupil")
SETS={"local":set(),"ip":{"ip","ra"},"interno":{"ip","rg","ra","dns"},
      "privado":{"ip","rg","ra","provider"},"vps":{"rg","ra"},"tunel":{"uuid"}}
PROVIDERS={"externo","cloudflare","ovh","route53","gandiv5","rfc2136","manual"}
LABEL="ppdd.red=asistente"
DNS_IMAGE="coredns/coredns:1.12.4"

def read(path):
    require(path.is_file() and path.stat().st_size<16384,"Perfil inexistente o demasiado grande.")
    return validate(json.loads(path.read_text(encoding="utf-8-sig")))

def validate(p):
    require(type(p) is dict and all(type(v) is str and 0<len(v)<=253 for v in p.values()),
            "Se necesita un perfil JSON del asistente.")
    m=p.get("mode")
    require(m in SETS,"Modalidad desconocida.")
    expected=SETS[m]|{"mode"}
    if m not in ("local","ip"):
        expected.update(("domain","staff","pupil"))
        domain=p["domain"]
        require("." in domain and all("." not in p[k] for k in NAMES),"Separa dominio y subdominios.")
        for k in NAMES:
            name=p[k]+"."+domain
            require(hostname(name)==name,"Utiliza nombres DNS en minúsculas.")
        require(p["staff"]!=p["pupil"],"Los dos nombres deben ser distintos.")
        if m!="interno":
            require(domain.split(".")[-1] not in ("test","internal","localhost","local","example","invalid"),"Usa un dominio público.")
    if "ip" in expected:
        addr=ipaddress.IPv4Address(p["ip"])
        require(any(addr in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16")),"Se necesita una IPv4 privada.")
        if "port" in p:
            expected.add("port")
            require(re.fullmatch("[1-9][0-9]{0,4}",p["port"]) and 0<int(p["port"])<65536 and int(p["port"]) not in (53,80,8443,8444),"Puerto no disponible.")
    for key in ("rg","ra"):
        if key in expected:
            require(all(ipaddress.ip_network(n).version==4 for n in rules(p[key]).split()),"Utiliza redes IPv4.")
    if "rg" in expected:
        require(not any(ipaddress.ip_network(a).overlaps(ipaddress.ip_network(b)) for a in rules(p["rg"]).split() for b in rules(p["ra"]).split()),"Las redes de gestión y alumnado se solapan. Usa redes distintas o una VPN de gestión.")
    if m=="interno":
        require(p["dns"] in ("centro","coredns"),"DNS no reconocido.")
    if m=="privado":
        require(p["provider"] in PROVIDERS,"Proveedor desconocido.")
        if p["provider"]!="externo":
            expected.add("email")
            require(re.fullmatch(r"[a-zA-Z0-9_.+%-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",p["email"]),"Correo no válido.")
    if m=="tunel":
        require(re.fullmatch("[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}",p["uuid"]),"El UUID debe estar en minúsculas.")
    require(set(p)==expected,"Revisa los campos del perfil. No incluyas secretos.")
    return p

def hosts(p):
    if p["mode"]=="local":return ["localhost","localhost"]
    if p["mode"]=="ip":return ["localhost",p["ip"]]
    return [p[k]+"."+p["domain"] for k in NAMES]

def endpoints(p):
    port=int(p.get("port","9444" if p["mode"]=="ip" else "443"))
    return [(name,local if name=="localhost" else port) for name,local in zip(hosts(p),PORTS)]

def config(p):
    m=p["mode"]
    require(m not in ("local","tunel"),"Esta modalidad no usa una pasarela adicional.")
    extra="    storage file_system {\n        root ../datos\n    }\n" if WIN else ""
    if m!="vps":extra+="    auto_https disable_redirects\n"
    if m=="ip":extra+="    default_sni "+p["ip"]+"\n"
    else:extra+="    servers {\n        strict_sni_host\n    }\n"
    cfg="{\n    admin off\n    skip_install_trust\n"+extra+"}\n"
    tls={"vps":"","privado":"tls cadena.crt privada.key"}.get(m,"tls internal")
    bind="bind "+p["ip"] if "ip" in p else ""
    for (name,port),source,acl in zip(endpoints(p),PORTS,("rg","ra")):
        if name=="localhost":continue
        origin="https://"+name+(":"+str(port) if port!=443 else "")
        cfg+=f"""
{origin} {{
    {bind}
    {tls}
    header {{
        -Server
        X-Content-Type-Options nosniff
        Referrer-Policy no-referrer
        X-Frame-Options DENY
    }}
    @outside not remote_ip {rules(p[acl])}
    respond @outside 403
    @foreign {{
        header Origin *
        not header Origin {origin}
    }}
    respond @foreign 403
    reverse_proxy https://127.0.0.1:{source} {{
        header_up Host localhost
        transport http {{
            tls_server_name localhost
            tls_trust_pool file ca-{source}.crt
        }}
    }}
}}
"""
    return cfg

def core(p):
    lines="".join("        "+p["ip"]+" "+h+"\n" for h in hosts(p))
    return p["domain"]+":1053 {\n    hosts /dev/null {\n"+lines+"        ttl 60\n        no_reverse\n    }\n}\n"

def tunnel(p,folder):
    return {"tunnel":p["uuid"],"credentials-file":str(Path.home()/".cloudflared"/(p["uuid"]+".json")),
        "ingress":[{"hostname":h,"service":f"https://127.0.0.1:{port}","originRequest":{
            "caPool":str(folder/f"ca-{port}.crt"),"originServerName":"localhost","httpHostHeader":"localhost"}}
            for h,port in zip(hosts(p),PORTS)]+[{"service":"http_status:404"}]}

def run(*args,**kw):
    subprocess.run(list(map(str,args)),check=True,**kw)

def issue(p):
    require(p["mode"]=="privado" and p["provider"]!="externo","Selecciona DNS-01 con un proveedor.")
    require(shutil.which("lego"),"Instala el cliente ACME lego v4 y configura el proveedor en el servidor.")
    require(re.search(r"\b4\.",subprocess.check_output(["lego","--version"],text=True)),"Este asistente requiere lego v4.")
    names=hosts(p)
    root=HOME/"lego"/hashlib.sha256(" ".join(names).encode()).hexdigest()[:20]
    root.mkdir(parents=True,exist_ok=True)
    path=root/"certificates"/names[0]
    command=["lego","--path",root,"--email",p["email"],"--domains",names[0],"--domains",names[1],"--dns",p["provider"]]
    run(*command,*(["renew","--days","30"] if Path(str(path)+".crt").exists() else ["run"]))
    print("Certificado preparado. Vuelve a aplicar el perfil tras cada renovación.")

def certs(p,folder):
    names=hosts(p)
    src=HOME/"certificados"
    paths=[src/"cadena.crt",src/"privada.key"]
    if p["provider"]!="externo":
        base=HOME/"lego"/hashlib.sha256(" ".join(names).encode()).hexdigest()[:20]/"certificates"
        paths=[base/(names[0]+ext) for ext in (".crt",".key")]
    require(all(x.is_file() for x in paths),"Falta el certificado o la clave. Consulta la guía de DNS-01 y ejecuta emitir si procede.")
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(*map(str,paths))
    meta=ssl._ssl._test_decode_cert(str(paths[0]))
    require(ssl.cert_time_to_seconds(meta["notBefore"])<=time.time()<ssl.cert_time_to_seconds(meta["notAfter"]),"Certificado fuera del plazo de validez.")
    for name in names:
        require(any(t=="DNS" and (v.lower()==name or v.lower()=="*."+p["domain"]) for t,v in meta.get("subjectAltName",[])),"El certificado no cubre "+name)
    print("Certificado y clave coinciden. Caduca",meta["notAfter"])
    for src,dst in zip(paths,("cadena.crt","privada.key")):shutil.copyfile(src,folder/dst)

def validate_ports(p):
    if p["mode"] in ("local","tunel"):return
    checks=[(endpoints(p)[1][1],socket.SOCK_STREAM)]
    if p["mode"]=="vps":checks.append((80,socket.SOCK_STREAM))
    if p.get("dns")=="coredns":checks.extend([(53,socket.SOCK_DGRAM),(53,socket.SOCK_STREAM)])
    for port,kind in checks:
        try:
            with socket.socket(socket.AF_INET,kind) as s:s.bind((p.get("ip","0.0.0.0"),port))
        except OSError as err:
            if not WIN and err.errno==13 and port<1024:
                print("Puerto",port,"reservado al motor Docker. Se comprobará al iniciar.")
                continue
            raise ValueError(f"No se puede usar el puerto {port}. Revisa la IP local, los permisos y otros servicios.") from err

def caddy(folder,action):
    if WIN:return ["caddy",action,"--config","Caddyfile"]
    return ["docker","run","--rm","--network","host","--name","ppdd-red-"+action,
            "--label",LABEL,"-v",f"{folder}:/cfg:ro","-w","/cfg","-v","ppdd_red_tls:/data",
            "-v","ppdd_red_conf:/config",IMAGE,"caddy",action,"--config","Caddyfile"]

def public_ca():
    target=HOME/"autoridad-red.crt"
    if WIN:shutil.copyfile(HOME/"datos"/"pki"/"authorities"/"local"/"root.crt",target)
    else:run("docker","cp","ppdd-red-run:"+ROOT,target)
    print(target,"SHA256",hashlib.sha256(target.read_bytes()).hexdigest())

def inspect_profile(p):
    print("Modalidad",p["mode"])
    for role,(name,port) in zip(("Gestión","Alumnado"),endpoints(p)):
        print(role,"https://"+name+(":"+str(port) if port!=443 else ""))
        if "domain" in p:
            try:ips=sorted({x[4][0] for x in socket.getaddrinfo(name,port)})
            except OSError:ips=[]
            print("  DNS del servidor",", ".join(ips) or "sin respuesta")
            if p.get("ip") and p["ip"] not in ips:print("  Pendiente comprobar la IP en el DNS del aula.")
    for key in ("rg","ra"):
        if key in p:print("Red de", "gestión" if key=="rg" else "alumnado",p[key])

def prepare(p,folder):
    pair=local_pair()
    for port,(cid,project) in pair.items():
        dest=folder/f"ca-{port}.crt"
        run("docker","cp",f"{cid}:{ROOT}",dest)
        check_local(port,dest)
        print("Correcto · HTTPS local y base de datos",port)
    print("Proyecto",project)
    validate_ports(p)
    if p["mode"]=="local":return []
    if p["mode"]=="tunel":
        t=tunnel(p,folder)
        require(Path(t["credentials-file"]).is_file(),"Faltan las credenciales locales del túnel en ~/.cloudflared.")
        (folder/"config.yml").write_text(json.dumps(t),encoding="utf-8")
        cmd=["cloudflared","tunnel","--config",str(folder/"config.yml")]
        run(*cmd,"ingress","validate")
        return cmd+["run",p["uuid"]]
    if p["mode"]=="privado":certs(p,folder)
    if p.get("dns")=="coredns":
        (folder/"Corefile").write_text(core(p),encoding="utf-8")
    (folder/"Caddyfile").write_text(config(p),encoding="utf-8")
    run(*caddy(folder,"validate"),cwd=folder)
    return caddy(folder,"run")

def persist(p):
    now,backup=HOME/"actual.json",HOME/"anterior.json"
    if now.exists():
        if read(now)==p:return
        tmp=HOME/"copia.tmp"
        shutil.copyfile(now,tmp)
        tmp.replace(backup)
    else:backup.write_text('{"mode":"local"}',encoding="utf-8")
    tmp=HOME/"perfil.tmp"
    tmp.write_text(json.dumps(p,indent=2),encoding="utf-8")
    tmp.replace(now)

def stop_container(name):
    if docker("ps","-aq","--filter","label="+LABEL,"--filter","name=^/"+name+"$"):
        docker("rm","-f",name)

def serve(p,folder,cmd):
    if not cmd:
        persist(p)
        print("Modo local. No se ha iniciado ninguna pasarela de red.")
        return
    dns=p.get("dns")=="coredns"
    child=None
    try:
        if dns:
            addr=p["ip"]
            docker("run","-d","--rm","--label",LABEL,"--name","ppdd-red-dns",
                   "-p",addr+":53:1053/udp","-p",addr+":53:1053/tcp",
                   "-v",str(folder/"Corefile")+":/Corefile:ro",DNS_IMAGE,"-conf","/Corefile")
        child=subprocess.Popen(cmd,cwd=folder)
        time.sleep(3)
        require(child.poll() is None,"La pasarela no pudo iniciarse. Se conserva el último perfil.")
        if dns:require(docker("inspect","-f","{{.State.Running}}","ppdd-red-dns")=="true","CoreDNS no está en marcha.")
        persist(p)
        print("Proceso en marcha. Comprueba los accesos desde las redes reales. Ctrl+C vuelve al acceso local.",flush=True)
        if p["mode"] in ("ip","interno"):
            print("Para exportar la autoridad pública utiliza certificado en otra consola.",flush=True)
        require(child.wait()==0,"La pasarela se ha detenido. Revisa los mensajes anteriores.")
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=8)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        if not WIN and p["mode"]!="tunel":stop_container("ppdd-red-run")
        if dns:stop_container("ppdd-red-dns")

@contextlib.contextmanager
def lock():
    with (HOME/"sesion.lock").open("a+b") as f:
        try:
            if WIN:
                import msvcrt
                f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:raise ValueError("Ya hay un asistente en marcha. Detén la sesión anterior con Ctrl+C.") from e
        yield

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion",choices=["asistente","diagnostico","aplicar","anterior","reanudar","certificado","emitir","local"])
    parser.add_argument("archivo",nargs="?")
    args=parser.parse_args()
    action=args.accion
    os.umask(0o077)
    HOME.mkdir(exist_ok=True,mode=0o700)
    if action=="asistente":
        url=(BASE/"frontend/public/red.html").as_uri()
        print(url)
        webbrowser.open(url)
        return
    if action=="certificado":return public_ca()
    with lock():
        if docker("ps","-q","--filter","label=ppdd.dominio=1"):
            raise ValueError("Detén el complemento de dominio anterior antes de cambiar de modalidad.")
        if action=="local":
            for name in ("ppdd-red-run","ppdd-red-dns"):stop_container(name)
            persist({"mode":"local"})
            print("Pasarelas del asistente detenidas. Comprueba que no haya otros servicios externos.")
            return
        if action in ("anterior","reanudar"):
            path=HOME/("anterior.json" if action=="anterior" else "actual.json")
        elif args.archivo:path=Path(args.archivo).expanduser()
        elif WIN:
            from tkinter import Tk,filedialog
            root=Tk();root.withdraw()
            path=Path(filedialog.askopenfilename(title="Selecciona el perfil",filetypes=[("Perfil JSON","*.json")]))
            root.destroy()
        else:parser.error("Indica la ruta del perfil JSON")
        p=read(path)
        inspect_profile(p)
        if action=="emitir":
            if input("¿Ejecutar lego para estos dos nombres? [s/N] ").strip().lower()=="s":issue(p)
            return
        require(not docker("ps","-q","--filter","label="+LABEL),"Usa local para retirar una pasarela del asistente que haya quedado activa.")
        with tempfile.TemporaryDirectory(dir=HOME) as temp:
            folder=Path(temp)
            cmd=prepare(p,folder)
            if action=="diagnostico":
                print("Comprobación local finalizada. No se ha activado la red.")
                return
            if p["mode"]=="tunel":print("Comprueba las políticas de acceso y los dos registros DNS del túnel antes de aceptar.")
            if input("¿Activar este perfil en el servidor? [s/N] ").strip().lower()=="s":serve(p,folder,cmd)

if __name__=="__main__":
    try:main()
    except KeyboardInterrupt:print("Operación interrumpida. Verifica el estado de los servicios.")
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as e:
        sys.exit("No se pudo completar la operación. "+str(e))
