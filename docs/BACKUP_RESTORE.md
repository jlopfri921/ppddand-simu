# Mantenimiento, copia y restauración

Guía de candidata interna 0.1.0-dev, esquema 0054. Solo datos sintéticos. Ejecutar desde la raíz de la instalación autorizada. Mantener el mismo proyecto Compose y los mismos archivos opcionales utilizados en el despliegue. Los ejemplos usan un shell POSIX (Linux/WSL); no redirigir un volcado binario con Windows PowerShell antiguo, que puede alterar los bytes. En Windows usar WSL o copiar un archivo binario mediante docker compose cp.

## Qué proteger

PostgreSQL contiene configuración, cuentas, contenidos, recursos binarios incorporados, convocatorias, respuestas, correcciones y borradores. El volumen pgdata no es una copia de seguridad. Respaldar también configuración .env (secreto), código/SHA y archivos Compose, recursos privados montados externamente, y material de recuperación administrativa custodiado fuera del servidor. La CA de Caddy tiene clave privada en caddy_data: custodiar por separado si se requiere continuidad de confianza TLS; no distribuirla a clientes. No guardar secretos, volcados o tarjetas en GitHub. Aplicar cifrado, acceso restringido, retención y eliminación aprobados por el centro.

## Copia lógica

Programar una ventana sin pruebas abiertas ni cambios en curso. Detener backend para obtener una referencia estable, sin eliminar volúmenes. Ejemplo POSIX:

```sh
umask 077
mkdir -p "$HOME/ppdd-backups"
backup="$HOME/ppdd-backups/ppdd-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose -f compose.yml -f compose.https.yml stop backend
if docker compose exec -T db pg_dump -U ppdd -d ppdd -Fc > "$backup"; then
  sha256sum "$backup" > "$backup.sha256"
  sha256sum -c "$backup.sha256"
else
  rm -f "$backup"
  echo "Copia fallida: revisar antes de continuar" >&2
fi
docker compose -f compose.yml -f compose.https.yml start backend
```

En equipos con archivos opcionales, incluirlos también en las operaciones de ciclo de vida. Confirmar health HTTPS y verificar que el servicio está operativo. La huella comprueba integridad del archivo, no capacidad de restauración. Transferir copia a almacenamiento privado cifrado independiente y verificar de nuevo. Registrar fecha, SHA de código, revisión Alembic y resultado; no registrar contraseñas.

## Ensayo de restauración independiente

En una instalación desechable y aislada con versión compatible de PostgreSQL, verificar la huella y crear una base nueva (no reutilizar un nombre existente). Ejemplo:

```sh
sha256sum -c "$backup.sha256"
docker compose exec -T db createdb -U ppdd ppdd_restored
docker compose exec -T db pg_restore -U ppdd -d ppdd_restored --exit-on-error --single-transaction < "$backup"
docker compose exec -T db psql -U ppdd -d ppdd_restored -Atc 'SELECT version_num FROM alembic_version'
```

Si falla, no continuar ni sobrescribir la original. Verificar esquema, tablas, restricciones y recuentos/huellas de filas. Para ensayo HTTPS en entorno desechable crear un archivo compose.restored.yml local con:

```yaml
services:
  backend:
    environment:
      PGDATABASE: ppdd_restored
```

Arrancar con los archivos originales más este override, recreando backend sin reconstruir imágenes; verificar explícitamente current_database() y la identidad, permisos, resultados e informes. No permitir acceso público: la copia conserva sesiones y credenciales históricas. Para volver a la original, recrear backend con el conjunto original de archivos sin override. No aplicar este cambio a producción sin plan autorizado, revocación de sesiones y verificación de recuperación. La CI #30/#35 ensaya este mecanismo con datos sintéticos.

## Actualización

Registrar SHA actual y versión de esquema; realizar copia y verificar restauración antes de cambiar código. Detener actividad y seleccionar el SHA autorizado, construir y arrancar en entorno de ensayo. Alembic aplica migraciones al arranque; revisar logs, health y esquema. Validar roles, prueba sintética completa, corrección, informes y restauración. Si falla, conservar evidencias privadas y no insistir sobre la única base. Recuperar copia previa en entorno compatible con código anterior; no asumir que alembic downgrade preserva datos de nuevas funciones. CI #8 verificó 0050 a 0054 y restauración de copia previa.

## Operación habitual

Usar stop/start o up -d con los mismos archivos. Nunca usar down -v sobre datos que deban conservarse. Revisar espacio, estado de contenedores y logs sin divulgar secretos. Definir institucionalmente frecuencia, retención, RPO/RTO y responsable, ensayar periódicamente recuperación en otro equipo. No se ha certificado recuperación física en otro servidor, copia de recursos externos ni tiempo garantizado. No usar datos reales sin autorización.
