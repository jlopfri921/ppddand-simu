"""Run the actual BAT files with cmd.exe. Only docker is simulated."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def fake(args):
    # Compose and the validator run concurrently on opposite sides of a pipe.
    with tempfile.NamedTemporaryFile(mode="w", dir=".", suffix=".call", delete=False) as out:
        json.dump(args, out)
    if args[0]=="info" or args==["compose","version"]:
        return
    if args[0]=="run":
        assert args[1:5]==["--rm","--network","none","-i"]
        assert args[5].startswith("python:3.12-alpine@sha256:")
        assert args[6:8]==["python","-c"] and len(args)==9
        raise SystemExit(subprocess.call([sys.executable,"-c",args[8]]))
    assert args[0]=="compose"
    if "config" in args:
        assert args[-3:]==["config","--format","json"]
        services={"db":{"environment":{"POSTGRES_PASSWORD":"x"*64}},"backend":{},"frontend":{},"student_frontend":{}}
        for name,port,key in [("gateway",8443,"PPDD_SITE"),("student_gateway",8444,"PPDD_STUDENT_SITE")]:
            services[name]={"environment":{key:"localhost"},"ports":[{"host_ip":os.getenv("TEST_BIND","127.0.0.1"),"target":443,"published":str(port)}]}
        print(json.dumps({"services":services}))
    if "cp" in args and args[-1].endswith(".crt"):
        Path(args[-1]).write_text("CI sample public certificate placeholder")


def check():
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="Simulador prueba ") as temp:
        dest=Path(temp)
        for f in [*root.glob("*.bat"),root/".env.example"]:
            shutil.copy(f,dest)
        (dest/"scripts").mkdir()
        shutil.copy(root/"scripts"/"Start-Local.cmd",dest/"scripts")
        shutil.copy(__file__,dest/"stub.py")
        (dest/"docker.cmd").write_text(f'@"{sys.executable}" stub.py %*\n@exit /b %errorlevel%\n')
        def run(name,unsafe=False):
            env=dict(os.environ,TEST_BIND="0.0.0.0" if unsafe else "127.0.0.1")
            for record in dest.glob("*.call"):
                record.unlink()
            result=subprocess.run(["cmd.exe","/d","/c",name+".bat"],cwd=dest,env=env,
                                  input=b"\r\n",stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
            print(result.stdout.decode(errors="replace"),flush=True)
            assert bool(result.returncode)==unsafe, (name,result.returncode)
            return [json.loads(record.read_text()) for record in dest.glob("*.call")]
        first=run("Probar")
        assert not (dest/".env").exists()
        config=(dest/".env.preview").read_bytes()
        assert b"replace-with-long-random-secret" not in config
        project="ppdd-prueba-"+hashlib.sha256(config).hexdigest()[:12]
        assert any("PPDD_SAMPLE_MODE=isolated-local-preview" in a for a in first)
        assert any(a[-3:]==["up","--build","-d"] for a in first)
        stop=run("Detener-Prueba")
        assert any(a[-1]=="stop" for a in stop)
        for call in first+stop+run("Probar"):
            if "--env-file" in call:
                assert project in call and ".env.preview" in call and "down" not in call
        assert (dest/".env.preview").read_bytes()==config
        assert not any("up" in a for a in run("Probar",True))
        for name in ("Iniciar-Simulador","Estado-Simulador","Detener-Simulador"):
            for call in run(name):
                if "--env-file" in call:
                    assert ".env" in call and project not in call
        print("Windows native BAT launch, repeat, isolation, binding and stop checks passed")


if __name__=="__main__":
    if Path(__file__).name=="stub.py":
        fake(sys.argv[1:])
    else:
        check()
