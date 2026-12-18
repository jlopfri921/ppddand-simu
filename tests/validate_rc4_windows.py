"""Prueba del parche distribuido. Solo escribe en directorios temporales."""
import hashlib, os
from pathlib import Path
import tempfile
import subprocess as sp

old = "934815ea24f818e7671de4c661efcacbfcfeb5f5"
new = "8cfdae3c07d6baa843cdcf6a15f1bc754a3ab681"
def read(rev, path):
    return sp.check_output(["git","show",rev+":"+path])
bat = read("HEAD","tests/fixtures/Actualizar-RC4.bat")
assert hashlib.sha256(bat).hexdigest()=="ddec04e328e8128c2180cf96dff8832d80a20d777daac771099817eb5af4a88e"
files = ["frontend/src/Admin.tsx","frontend/vite.student.config.mjs","frontend/public/red.html","Red-y-acceso.bat","dominio/dominio.py","dominio/comprobar.py","dominio/red.py","dominio/RED.md"]
def run(folder, command, answer):
    result = sp.run(["cmd.exe","/d","/c",command],cwd=folder,env={**os.environ,"RANDOM":"212"} if scenario=="repeat" else os.environ,input=answer,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=60)
    print(result.stdout.decode("cp850",errors="replace"),flush=True)
    return result.returncode
for scenario in ["normal","cancel","edited","damaged","rollback","repeat","legacy"]:
    print("CASE",scenario,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)/"Prueba centro con espacios"
        def write(path,data):
            p = folder/path
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
        for f in files[:2]+["Probar.bat","scripts/Start-Local.cmd"]:
            write(f,read(old,f))
        if scenario=="legacy":
            for f in files[4:6]:
                write(f,read(new+"^",f))
        write("Actualizar-RC4.bat",bat)
        write(".env",b"EXAMPLE=demo")
        for f in files:
            write("parche-RC4/"+Path(f).name,read(new,f))
        if scenario=="edited":write(files[0],b"local changes")
        if scenario=="damaged":write("parche-RC4/red.py",b"bad")
        if scenario=="rollback":write("dominio",b"file prevents directory creation")
        def state():
            return {f:(folder/f).read_bytes() for f in files if (folder/f).is_file()}
        before = state()
        code = run(folder,"Actualizar-RC4.bat",b"N\r\n" if scenario=="cancel" else b"S\r\n")
        assert (folder/".env").read_bytes()==b"EXAMPLE=demo"
        if scenario in ("normal","legacy","repeat"):
            assert code==0 and state()=={f:read(new,f) for f in files}
            backup, = folder.glob("respaldo-RC4-*")
            for f,data in before.items():
                assert (backup/Path(f).name).read_bytes()==data
            if scenario=="repeat":
                assert run(folder,"Actualizar-RC4.bat",b"S\r\n")==0
                assert state()=={f:read(new,f) for f in files}
                assert len(list(folder.glob("respaldo-RC4-*")))==2
                for f,data in before.items():
                    assert (backup/Path(f).name).read_bytes()==data
            assert run(folder,"Red-y-acceso.bat",b"9\r\n")==0
            sp.run(["python","dominio/red.py","--help"],cwd=folder,check=True)
        else:
            assert code!=0 and state()==before
            assert bool(list(folder.glob("respaldo-RC4-*")))==(scenario=="rollback")
        print("PASS",scenario,flush=True)
