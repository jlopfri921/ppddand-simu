"""Verifica HTTPS desde un equipo autorizado para el portal indicado."""
import argparse
import http.client
import ssl
import sys
from dominio import hostname, require

def check(name,portal,ca):
    ctx=ssl.create_default_context(cafile=ca)
    def get(path):
        c=http.client.HTTPSConnection(name,context=ctx,timeout=12)
        try:
            c.request("GET",path)
            r=c.getresponse()
            return r.status,r.read()
        finally:
            c.close()
    if portal=="bloqueado":
        require(get("/")[0]==403,"Se esperaba denegación de acceso.")
    else:
        require(get("/api/health")[0]==200,"Revisa la conexión con el servidor.")
        status,body=get("/")
        require(status==200,"No se ha podido cargar el portal.")
        if portal=="alumnado":
            require(b"Acceso a la prueba" in body,"No se reconoce la entrada del alumnado.")
            for path in ("/api/admin/status","/api/teacher/me","/api/spaces","/admin"):
                require(get(path)[0]==404,"Revisa el aislamiento del portal del alumnado.")
        else:
            require(get("/api/admin/status")[0]==200,"No se reconoce el portal de gestión.")
    print("Comprobación correcta",portal,name)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("portal",choices=["gestion","alumnado","bloqueado"])
    p.add_argument("nombre",type=hostname)
    p.add_argument("--ca")
    a=p.parse_args()
    try:
        check(a.nombre,a.portal,a.ca)
    except (ValueError,OSError) as exc:
        sys.exit(str(exc))
