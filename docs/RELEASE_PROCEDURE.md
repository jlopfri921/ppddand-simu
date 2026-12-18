# Procedimiento de publicación y recuperación de versiones

Preparación interna 1.0.0 con esquema 0064. La versión del código está actualizada. Este documento no acredita la aceptación manual ni la publicación. Ollama se ofrece en beta opcional, pendiente de validación con modelo real. Identifica el commit de cada ZIP en su manifiesto externo y registra por separado los resultados de la revisión publicada.

## Puertas de publicación

1. Completar aceptación manual y resolver P0/P1; documentar y aprobar P2 y limitaciones. Confirmar SHA y entorno ensayados.
2. Decisión de licencia y alcance registrada el 2026-12-13: Apache-2.0 para código propio y distribución fuente/Docker, sin recursos oficiales ni imágenes precompiladas. Confirmar que el paquete respeta este alcance. Revisar derechos y avisos según DISTRIBUTION_CHECKLIST.md. No distribuir recursos oficiales ni imágenes precompiladas sin aprobación específica.
3. Solo tras autorización de preparación estable, actualizar versión coherentemente en backend, frontend/package.json, frontend/package-lock.json, metadatos de candidata y documentación; revisar todas las referencias sin borrar evidencia histórica. Mantener esquema salvo necesidad justificada.
4. Ejecutar los doce workflows requeridos sobre el nuevo SHA exacto. Registrar resultados y repetir aceptación afectada. No transferir automáticamente evidencias entre revisiones.
5. Generar paquete fuente según procedimiento documentado, inspeccionar y calcular SHA-256; probar instalación aislada y conservar inventarios. Revisar diferencias y evidencias.
6. Obtener autorización explícita de fusión y publicación. Revisar PR y protecciones de rama. Verificar SHA final de main: si la fusión crea otro SHA, validar esa revisión y su paquete antes de etiquetar. No usar force push.
7. Solo tras superar puertas anteriores, crear etiqueta anotada v1.0.0 en SHA final autorizado; comprobar que no existe previamente. Publicar release con notas, alcance, límites, paquete y huellas verificadas. No mover etiquetas publicadas.

## Recuperación de actualización fallida

Antes de actualizar: registrar SHA, esquema, configuración, conjunto Compose, imágenes y respaldos; verificar restauración en entorno aislado según BACKUP_RESTORE.md. Durante actualización fallida: detener escrituras y servicios afectados, conservar evidencia y copia del estado fallido, no borrar volúmenes ni ejecutar downgrade de migraciones sin procedimiento verificado. Restaurar respaldo previo en entorno separado con código y configuración compatibles; validar integridad, acceso y funciones antes de conmutar. Evaluar pérdida de operaciones posteriores al respaldo y obtener autorización. Si una release publicada tiene defecto, documentar aviso y preparar versión correctiva; no sustituir silenciosamente artefactos ni etiquetas. No confundir recuperación de código con recuperación de datos.

## Registro

Documentar fecha, responsable, SHA, esquema, resultados, incidencias, licencia, alcance, huellas y aprobaciones. La publicación de software no autoriza uso institucional ni tratamiento de datos reales. Este documento no ejecuta ninguna acción de publicación.
