"""Publica los dos portales locales sin cambiar el proyecto ni sus volúmenes."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import time
import urllib.request

STATE = Path.home() / ".ppdd-dominio"
PORTS = (8443, 8444)
SERVICES = ("gateway", "student_gateway")
ROOT = "/data/caddy/pki/authorities/local/root.crt"
CONTAINER = "ppdd-dominio-https"
IMAGE = "ppddand-simu-gateway:local"

def require(condition, message):
    if not condition:
        raise ValueError(message)

def hostname(value):
    name = value.strip().lower()
    parts = name.split(".")
    require(len(name) <= 253 and len(parts) >= 3 and parts[-1].isalpha()
            and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in parts),
            "Usa un subdominio DNS completo sin protocolo, puerto ni ruta.")
    return name

def rules(value):
    nets = [ipaddress.ip_network(x.strip(), strict=True) for x in value.split(",")]
    require(all(n.prefixlen > 0 for n in nets), "Indica las IP o redes autorizadas, sin rutas por defecto.")
    return " ".join(map(str, nets))

def render(names, networks, mode):
    staff, pupil = map(hostname, names)
    require(staff != pupil and staff.split(".",1)[1] == pupil.split(".",1)[1],
            "Elige dos subdominios diferentes del mismo dominio.")
    require(mode in ("interno","automatico"), "Selecciona un modo TLS válido.")
    if mode == "automatico":
        require(staff.split(".")[-1] not in ("test","example","invalid","local","localhost","internal"),
                "Para estos nombres usa certificado interno.")
    text = """{
    admin off
    skip_install_trust
    servers {
        strict_sni_host
    }
}
"""
    for name, acl, port in zip((staff,pupil), networks, PORTS):
        text += f"""
https://{name} {{
    {"tls internal" if mode == "interno" else ""}
    header {{
        -Server
        X-Content-Type-Options nosniff
        Referrer-Policy no-referrer
        X-Frame-Options DENY
    }}
    @outside not remote_ip {rules(acl)}
    respond @outside 403
    @foreign {{
        header Origin *
        not header Origin https://{name}
    }}
    respond @foreign 403
    reverse_proxy https://127.0.0.1:{port} {{
        header_up Host localhost
        transport http {{
            tls_server_name localhost
            tls_trust_pool file ca-{port}.crt
        }}
    }}
}}
"""
    return text

def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()

def local_pair():
    ids = docker("ps", "--filter", "label=com.docker.compose.service", "--format", "{{.ID}}").split()
    found = {}
    for cid in ids:
        service = docker("inspect","-f",'{{index .Config.Labels "com.docker.compose.service"}}',cid)
        if service not in SERVICES:
            continue
        mappings = json.loads(docker("inspect","-f","{{json .NetworkSettings.Ports}}",cid))
        port = PORTS[SERVICES.index(service)]
        if not any(p["HostPort"] == str(port) for p in mappings.get("443/tcp") or []):
            continue
        require(mappings["443/tcp"] == [{"HostIp":"127.0.0.1","HostPort":str(port)}],
                "Primero vuelve al modo local en 127.0.0.1.")
        project = docker("inspect","-f",'{{index .Config.Labels "com.docker.compose.project"}}',cid)
        require(project and not project.startswith("ppdd-prueba-"), "Inicia la instalación completa, no la muestra.")
        require(port not in found,"Hay más de una instalación activa.")
        found[port] = (cid, project)
    require(len(found)==2 and len({p for _,p in found.values()})==1,
            "Inicia la instalación completa con sus dos portales locales en 8443 y 8444.")
    return found

def check_local(port, ca):
    ctx = ssl.create_default_context(cafile=str(ca))
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
    with opener.open(f"https://localhost:{port}/api/health",timeout=8) as response:
        require(response.status == 200 and json.load(response).get("database")=="postgresql",
                f"El servicio {port} todavía no está listo.")

def configure(args):
    opts = [args.gestion, args.alumnado, args.red_gestion, args.red_alumnado, args.tls]
    labels = ["Subdominio de gestión","Subdominio del alumnado","IP o red de gestión",
              "IP o red del alumnado","TLS (interno o automatico)"]
    g,a,rg,ra,tls = [v or input(label+": ").strip() for v,label in zip(opts, labels)]
    config = render((g,a),(rg,ra),tls)
    if sys.platform == "win32":
        config = config.replace("    admin off", "    admin off\n    storage file_system {\n        root ./datos\n    }")
    pair = local_pair()
    STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
    for port,(cid,project) in pair.items():
        dest = STATE/f"ca-{port}.crt"
        tmp = STATE/f"nueva-{port}.crt"
        subprocess.run(["docker","cp",f"{cid}:{ROOT}",str(tmp)],check=True)
        check_local(port,tmp)
        require(not dest.exists() or dest.read_bytes()==tmp.read_bytes(),
                "La autoridad local ha cambiado. Verifica la instalación y las huellas antes de sustituir la configuración.")
        tmp.replace(dest)
    tmp = STATE/"Caddyfile.new"
    tmp.write_text(config,encoding="utf-8")
    tmp.replace(STATE/"Caddyfile")
    print("Configurado en",STATE,"·",project)
    print("Gestión https://"+hostname(g),"· Alumnado https://"+hostname(a))
    print("Ejecuta iniciar para activar los subdominios.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion",choices=["configurar","iniciar","detener","estado","certificado"])
    for opt in ("gestion","alumnado","red-gestion","red-alumnado","tls"):
        parser.add_argument("--"+opt)
    args = parser.parse_args()
    action = args.accion
    linux = sys.platform.startswith("linux")
    if action=="configurar":
        return configure(args)
    if action=="detener":
        if linux:
            require(docker("inspect","-f",'{{index .Config.Labels "ppdd.dominio"}}',CONTAINER)=="1",
                    "El contenedor no corresponde al acceso por dominio.")
            print(docker("rm","-f",CONTAINER))
        else:
            print("Pulsa Ctrl+C en la ventana de Caddy para detener solo los subdominios.")
        return
    config=(STATE/"Caddyfile").read_text(encoding="utf-8")
    if action=="estado":
        for name in re.findall(r"^https://(\S+)",config,re.M):
            print("Configurado https://"+name)
        if linux:
            print(docker("inspect","-f","{{.State.Status}}",CONTAINER))
        return
    if action=="certificado":
        require("tls internal" in config,"Este modo usa certificados públicos.")
        dest=STATE/"autoridad-dominio.crt"
        if linux:
            subprocess.run(["docker","cp",f"{CONTAINER}:{ROOT}",str(dest)],check=True)
        else:
            dest.write_bytes((STATE/"datos"/"pki"/"authorities"/"local"/"root.crt").read_bytes())
        print(dest,"SHA256",hashlib.sha256(dest.read_bytes()).hexdigest())
        return
    local_pair()
    for port in PORTS:
        check_local(port,STATE/f"ca-{port}.crt")
    if linux:
        base=["--network","host","-w","/configuracion","-v",f"{STATE}:/configuracion:ro",
              "-v","ppdd_dominio_tls:/data","-v","ppdd_dominio_config:/config",IMAGE,"caddy"]
        subprocess.run(["docker","run","--rm",*base,"validate","--config","Caddyfile"],check=True)
        print(docker("run","-d","--name",CONTAINER,"--label","ppdd.dominio=1","--restart","unless-stopped",
                     *base,"run","--config","Caddyfile"))
        time.sleep(2)
        require(docker("inspect","-f","{{.State.Running}}",CONTAINER)=="true","Consulta docker logs "+CONTAINER)
        print("Servicio iniciado. Comprueba los dos nombres desde sus redes autorizadas.")
    else:
        env=dict(os.environ,XDG_DATA_HOME=str(STATE/"datos"),XDG_CONFIG_HOME=str(STATE/"config"))
        subprocess.run(["caddy","run","--config","Caddyfile"],cwd=STATE,env=env,check=True)

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,subprocess.CalledProcessError) as err:
        sys.exit("No se pudo completar la operación. "+str(err))
