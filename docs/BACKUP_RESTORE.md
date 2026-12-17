# Mantenimiento, copia y restauración

Guía para 1.0.0. Comprueba que la revisión de Alembic sea 0064 antes de aplicar este procedimiento. La muestra aislada de Probar.bat utiliza su propio proyecto Compose. Los comandos de esta guía corresponden a la instalación completa. Solo datos sintéticos. Ejecutar desde la raíz de la instalación autorizada. Mantener el mismo proyecto Compose y los mismos archivos opcionales utilizados en el despliegue. Los ejemplos usan un shell POSIX (Linux/WSL); no redirigir un volcado binario con Windows PowerShell antiguo, que puede alterar los bytes. En Windows usar WSL o copiar un archivo binario mediante docker compose cp.

## Qué proteger

PostgreSQL contiene configuración, cuentas, contenidos, recursos binarios incorporados, convocatorias, respuestas, correcciones y borradores. El volumen pgdata no es una copia de seguridad. Respaldar también configuración .env (secreto), código/SHA y archivos Compose, recursos privados montados externamente, y material de recuperación administrativa custodiado fuera del servidor. La CA de Caddy tiene clave privada en caddy_data: custodiar por separado si se requiere continuidad de confianza TLS; no distribuirla a clientes. No guardar secretos, volcados o tarjetas en GitHub. Aplicar cifrado, acceso restringido, retención y eliminación aprobados por el centro.

## Copia lógica

Programar una ventana sin pruebas abiertas ni cambios en curso. Detener backend para obtener una referencia estable, sin eliminar volúmenes. Ejemplo POSIX:

```sh
umask 077
mkdir -p "$HOME/ppdd-backups"
backup="$HOME/ppdd-backups/ppdd-$(date -u +%Y%m%dT%H%M%SZ).dump"
docker compose -f compose.yml -f compose.https.yml stop backend
if docker compose -f compose.yml -f compose.https.yml exec -T db pg_dump -U ppdd -d ppdd -Fc > "$backup"; then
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
docker compose -f compose.yml -f compose.https.yml exec -T db createdb -U ppdd ppdd_restored
docker compose -f compose.yml -f compose.https.yml exec -T db pg_restore -U ppdd -d ppdd_restored --exit-on-error --single-transaction < "$backup"
docker compose -f compose.yml -f compose.https.yml exec -T db psql -U ppdd -d ppdd_restored -Atc 'SELECT version_num FROM alembic_version'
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

## F4.12.10c — Procedimiento operativo y responsabilidades

El diagnóstico de mantenimiento del panel administrativo es informativo. No certifica copias externas, no ejecuta volcados ni restauraciones y no sustituye la consola autorizada. Un estado favorable no implica recuperabilidad. No conceder acceso a Docker, shell, credenciales de PostgreSQL o archivos de respaldo a gestores, aplicadores ni alumnado.

| Situación | Actuación | Evidencia mínima |
|---|---|---|
| Revisión habitual | Revisar disponibilidad, espacio y alertas; comprobar por separado el registro de copias | Fecha UTC, responsable, resultado |
| Antes de actualización | Cerrar actividad, verificar copia externa y ensayo de recuperación compatible | SHA, esquema, huella y resultado del ensayo |
| Fallo de copia | Conservar la última copia válida, corregir causa y repetir | Incidencia y nueva verificación |
| Pérdida o corrupción | Aislar servicio, preservar evidencias, elegir punto de recuperación autorizado | Autorización, copia seleccionada, pérdida estimada |
| Recuperación | Restaurar en destino aislado, validar y autorizar reapertura | Pruebas funcionales y aceptación técnica |

### Lista de comprobación de recuperación

- [ ] Responsable técnico autorizado y ventana acordada; no hay convocatorias activas.
- [ ] Identificar versión de código, esquema, proyecto Compose y destino independiente.
- [ ] Comprobar espacio, compatibilidad, huella y legibilidad del archivo; verificar también los recursos externos necesarios.
- [ ] Restaurar únicamente en base nueva y entorno aislado; conservar intacta la original.
- [ ] Confirmar identidad, curso, grupos, permisos y aislamiento del acceso del alumnado.
- [ ] Ejecutar una prueba sintética completa, corrección, resultados y exportación.
- [ ] Antes de una reapertura real, resolver sesiones históricas, credenciales, TLS y recursos privados mediante procedimientos autorizados.
- [ ] Registrar resultado, pérdida de datos estimada (RPO observado) y duración (RTO observado), sin secretos ni datos personales.
- [ ] Reabrir solo con aceptación técnica; si falla, mantener aislamiento y escalar.

### Registro y periodicidad

Como propuesta pendiente de aprobación institucional: copia diaria durante periodos de uso, copia adicional antes de cambios de esquema, revisión semanal del registro y ensayo trimestral de recuperación. Ajustar frecuencia y retención a la actividad, capacidad y política de protección de datos. Registrar identificador de copia, fecha UTC, SHA de código, revisión de esquema, huella, ubicación lógica no sensible, verificación externa, fecha y resultado del último ensayo y responsable. No almacenar volcados ni secretos en el repositorio o en el panel.

Distinguir siempre copia generada, integridad comprobada, copia externa verificada y restauración ensayada. Si no existe evidencia, consignar «no verificado», nunca «correcto» por defecto. Los fallos de copia deben producir una incidencia operativa aunque el servicio siga disponible.

### Criterio de cierre

Documentación funcional completada cuando se explican responsabilidades, límites del diagnóstico, comprobación externa y recuperación aislada. La aceptación operativa requiere ejecución independiente y evidencia asociada al SHA candidato; esta sección no acredita ejecución de pruebas nuevas ni recuperación en un servidor real.
