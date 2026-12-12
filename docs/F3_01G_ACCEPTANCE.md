# F3.01g — Registro de aceptación técnica de código y configuración

Fecha: 2026-12-12. Estado: aceptación final pendiente de CI #1258.
Rama: feature/initial-architecture. PR #1 (borrador). Objetivo: 1.0.0 estable.

## Evidencias verificadas

- [CI #1256](https://github.com/jlopfri921/ppddand-simu/actions/runs/49021974657): integración completada con éxito sobre 525e04c; incluye Chromium (rúbricas agrupadas y recuperación de interfaz), migraciones, seguridad HTTPS, persistencia IA determinista y recursos privados.
- [Configuration review #4](https://github.com/jlopfri921/ppddand-simu/actions/runs/49021974663): éxito; secretos requeridos, IA desactivada por defecto, puertos internos no publicados y montaje privado de solo lectura.
- [Secret review #46](https://github.com/jlopfri921/ppddand-simu/actions/runs/49022283744): éxito sobre b808561.
- Inventario de CI #1256: 193 rutas, 193 pares método/ruta, 193 operaciones OpenAPI únicas; 12 accesos públicos o de entrada/salida de sesión, 181 con guardas detectadas, 0 pendientes de clasificación estática.
- [CI #1258](https://github.com/jlopfri921/ppddand-simu/actions/runs/49022283782): sobre b808561; control estricto de clasificación, matriz docente y ambas regresiones Chromium superados. En la consulta previa a este registro, el flujo HTTPS seguía en ejecución; persistencia y resultado final aún pendientes.

## Cambios consolidados

| Commit | Cambio |
|---|---|
| f1358cb | Eliminación de importación redundante de JSONResponse |
| fcc2aab | Respuestas de error no JSON en API docente |
| 3446060 | Respuestas de error no JSON en API de alumnado |
| 978d2fc | Respuestas de error nulas en administración |
| 525e04c | Comprobación automatizada de exposición de puertos |
| b808561 | Rechazo de rutas sin clasificación estática |

## Criterios de cierre

11 de 12 bloques aceptados dentro del alcance interno de la fase; regresión y aceptación técnica final pendiente. Confirmar conclusión positiva de CI #1258 y validar la documentación final antes de cerrar.

La detección estática de guardas no prueba por sí sola la autorización efectiva de cada recurso. Las pruebas de integración complementan ese inventario, sin sustituir una auditoría externa. No se certifica despliegue real en un centro, inferencia con Ollama real ni ausencia de vulnerabilidades. Se posponen refactorizaciones no imprescindibles. No fusionar main ni publicar una versión estable basándose únicamente en este registro.
