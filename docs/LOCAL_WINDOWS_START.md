# Inicio de ensayo local en Windows

Candidata interna 01: cb4d05446f29d74d1403ebc5e144f92dc5467866. No es una release. Usar exclusivamente datos ficticios. Las guías añadidas después de este SHA se consultan desde la rama de desarrollo por separado.

## 1. Preparar una copia independiente

Abrir PowerShell con Docker Desktop iniciado (contenedores Linux) y Git instalado. Desde una carpeta de trabajo donde no exista ppddand-simu-ensayo:

```powershell
git clone --branch feature/initial-architecture https://github.com/jlopfri921/ppddand-simu.git ppddand-simu-ensayo
Set-Location ppddand-simu-ensayo
git checkout --detach cb4d05446f29d74d1403ebc5e144f92dc5467866
git rev-parse HEAD
docker version
docker compose version
```

Detenerse si falla cualquier comando o el SHA no coincide. No utilizar una carpeta de instalación existente.

## 2. Configurar el entorno privado

```powershell
Copy-Item .env.example .env
notepad .env
```

Sustituir POSTGRES_PASSWORD por un secreto aleatorio exclusivo. Añadir COMPOSE_PROJECT_NAME=ppdd-local-acceptance-01 tras comprobar con docker compose ls -a que no existe otro proyecto con ese nombre. Mantener BIND_HOST=127.0.0.1, PPDD_SITE=localhost, HTTPS_PORT=8443. No habilitar IA.

## 3. Arrancar y comprobar

```powershell
docker compose -f compose.yml -f compose.https.yml up -d --build
docker compose -f compose.yml -f compose.https.yml ps
docker compose -f compose.yml -f compose.https.yml logs --tail=80 backend
docker compose -f compose.yml -f compose.https.yml cp gateway:/data/caddy/pki/authorities/local/root.crt ./ppdd-local-root.crt
curl.exe --cacert ppdd-local-root.crt https://localhost:8443/api/health
docker compose exec -T db psql -U ppdd -d ppdd -Atc "SELECT version_num FROM alembic_version"
```

Esperar health positivo y esquema 0054. Verificar el origen del certificado raíz público; confiar en él únicamente en el cliente de prueba autorizado. No desactivar validación TLS ni importar claves privadas. Abrir https://localhost:8443. No abrir puertos en firewall o router para esta prueba.

## 4. Configurar administrador

```powershell
docker compose exec backend python bootstrap.py
docker compose exec backend python recovery.py enroll --pdf /tmp/ppdd-recovery.pdf
docker compose cp backend:/tmp/ppdd-recovery.pdf ./ppdd-recovery.pdf
```

El bootstrap solicita admin/admin exclusivamente en consola y exige nueva contraseña. Custodiar el PDF privado fuera de la carpeta de código, verificar la copia y eliminar el temporal del contenedor con docker compose exec backend rm /tmp/ppdd-recovery.pdf. No compartir PDF, contraseñas ni .env. Entrar en Administración con la nueva contraseña.

## 5. Continuar el ensayo

Seguir LOCAL_ACCEPTANCE.md, registrar resultados L01–L12 y V01–V06, sin datos personales. IA real es un ensayo separado. Para detener conservando datos:

```powershell
docker compose -f compose.yml -f compose.https.yml stop
```

Para reanudar, usar los mismos archivos Compose y entorno con up -d. Nunca ejecutar down -v sobre datos que se quieran conservar. No hay prueba física realizada por redactar este protocolo.
