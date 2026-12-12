"""Initial setup via trusted server console only; no web bootstrap."""
from getpass import getpass
import psycopg
from security import hasher

def main():
    with psycopg.connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(27002026)")
        if conn.execute("SELECT 1 FROM admin_credentials WHERE id=1").fetchone():
            raise SystemExit("El administrador ya existe. No se permite reinicializar.")
        if input("Usuario inicial: ")!="admin" or getpass("Contraseña inicial: ")!="admin":
            raise SystemExit("Credenciales iniciales incorrectas")
        password=getpass("Nueva contraseña (mínimo 12 caracteres): ")
        if len(password)<12 or len(password)>256 or password.casefold()=="admin":
            raise SystemExit("Contraseña no válida")
        if password!=getpass("Repita la contraseña: "):
            raise SystemExit("Las contraseñas no coinciden")
        conn.execute("INSERT INTO admin_credentials (id,password_hash,configured) VALUES (1,%s,false)",(hasher.hash(password),))
    print("Contraseña inicial sustituida. Acceso web bloqueado hasta configurar recuperación.")

if __name__=="__main__":
    main()
