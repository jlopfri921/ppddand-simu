# Resolución de incidencias

Candidata interna, datos ficticios. Consultar INSTALLATION.md y BACKUP_RESTORE.md. Registrar síntomas, hora, SHA y servicio afectado sin contraseñas, tarjetas, respuestas ni datos personales.

| Síntoma | Comprobación y actuación |
|---|---|
| Docker no arranca | docker version, docker compose version, motor activo y contenedores Linux. Revisar espacio y conectividad de construcción. |
| Variable POSTGRES_PASSWORD ausente | Revisar .env local; no publicar su contenido ni rotar la contraseña sin procedimiento coordinado con PostgreSQL. |
| Puerto ocupado | Revisar servicios locales y configurar HTTPS_PORT/HTTP_PORT libre manteniendo BIND_HOST local. |
| HTTPS no confiable | Verificar nombre localhost y CA raíz de esta instalación; importar solo certificado público autorizado. No desactivar validación TLS. |
| API 502/503 o health fallido | docker compose ps y logs --tail=100 backend/db/frontend; comprobar migraciones y disponibilidad. Usar el conjunto Compose HTTPS también al consultar gateway. |
| Migración fallida | Detener actualización, conservar copia previa, revisar error y ensayar restauración; no editar alembic_version manualmente ni borrar volúmenes. |
| Administrador no configurado | Completar bootstrap y recovery enroll por consola. No ejecutar bootstrap sobre cuenta existente. |
| Contraseña administrativa olvidada | recovery.py recover por consola con respuesta secreta y código no utilizado. No existe recuperación web. |
| Código docente inválido | Comprobar caducidad y estado; administrador puede regenerar para cuenta habilitada no activada. |
| Acceso 401/403/404 | Revisar sesión, rol, titularidad y asignación. No ampliar permisos para eludir controles. |
| Convocatoria no abre | Revisar modelo compatible, finalidad, tarjetas y asignación; resolver condiciones de apertura. |
| No guarda respuesta | Mantener pantalla y texto, avisar al aplicador, reintentar tras recuperar servicio. No cerrar ni recargar suponiendo que el borrador se conserva. |
| Interrupción del examen | Usar controles de suspensión/reanudación y compensación justificada del aplicador; no reiniciar contador ni cambiar datos directamente. |
| Corrección en conflicto | Recargar versión del servidor y revisar; no sobrescribir revisiones ajenas. |
| IA no disponible | Consultar AI_SETUP.md, flags, modelos y conectividad del proveedor. Mantener corrección manual; no enviar datos personales. |
| Informe suprimido | Respetar privacidad; no reconstruir datos individuales ni interpretar supresión como cero. |
| Exportación obsoleta | Recuperar y revisar borrador vigente; guardar revisión actual antes de descargar. |

## Diagnóstico básico

```sh
docker compose -f compose.yml -f compose.https.yml ps
docker compose -f compose.yml -f compose.https.yml logs --tail=100 backend
docker compose -f compose.yml -f compose.https.yml logs --tail=100 db
docker compose -f compose.yml -f compose.https.yml logs --tail=100 gateway
```

Revisar localmente antes de compartir fragmentos redactados. No adjuntar .env, volcados, certificados privados, PDF de recuperación o tarjetas. No publicar puertos para facilitar soporte. Si hay sospecha de exposición o pérdida, suspender uso y avisar al responsable autorizado del centro. No utilizar down -v como método de resolución.
