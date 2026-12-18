#!/bin/sh
# Local synthetic installation only. Never expose a center network automatically.
set -eu
cd "$(dirname "$0")/.."
command -v python3 >/dev/null || { echo "Se requiere Python 3." >&2; exit 1; }
docker info >/dev/null
docker compose version >/dev/null
if [ ! -e .env ]; then
    command -v openssl >/dev/null || { echo "Se requiere openssl o configurar .env manualmente." >&2; exit 1; }
    secret=$(openssl rand -hex 32)
    (umask 077; set -C; sed "s/^POSTGRES_PASSWORD=replace-with-long-random-secret$/POSTGRES_PASSWORD=$secret/" .env.example > .env)
    unset secret
    echo "Configuración local creada. No comparta .env."
fi
# Validate resolved settings without printing credentials.
docker compose --env-file .env -f compose.yml -f compose.https.yml -f compose.student.yml config --format json | python3 -c '
import json,sys
d=json.load(sys.stdin)["services"]
p=d["db"]["environment"]["POSTGRES_PASSWORD"]
if len(p)<32 or p=="replace-with-long-random-secret": raise SystemExit("Configure un secreto propio")
for name,port in (("gateway",8443),("student_gateway",8444)):
    s=d[name]
    if not (len(s.get("ports",[]))==1 and s["ports"][0]["host_ip"]=="127.0.0.1" and int(s["ports"][0]["published"])==port and int(s["ports"][0]["target"])==443): raise SystemExit("Solo configuración local estándar")
if d["gateway"]["environment"]["PPDD_SITE"]!="localhost": raise SystemExit("Nombre de gestión incompatible")
if d["student_gateway"]["environment"]["PPDD_STUDENT_SITE"]!="localhost": raise SystemExit("Nombre estudiantil incompatible")
if any(d[n].get("ports") for n in ("db","backend","frontend","student_frontend")): raise SystemExit("Servicio interno publicado")
'
docker compose --env-file .env -f compose.yml -f compose.https.yml -f compose.student.yml up --build -d
docker compose --env-file .env -f compose.yml -f compose.https.yml -f compose.student.yml ps
printf '%s\n' 'Gestión: https://localhost:8443' 'Alumnado: https://localhost:8444' 'Verifique las CA y configure el administrador según docs/INSTALLATION.md.'
