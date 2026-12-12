# F3.01g — Registro de aceptación técnica de código y configuración

Fecha: 2026-12-12. Estado: aceptación técnica interna completada (12/12 bloques).
Rama: feature/initial-architecture. PR #1 (borrador). Objetivo: 1.0.0 estable.

## Evidencias verificadas

- [CI #1256](https://github.com/jlopfri921/ppddand-simu/actions/runs/49021974657): integración completada con éxito sobre 525e04c; incluye Chromium (rúbricas agrupadas y recuperación de interfaz), migraciones, seguridad HTTPS, persistencia IA determinista y recursos privados.
- [Configuration review #4](https://github.com/jlopfri921/ppddand-simu/actions/runs/49021974663): éxito; secretos requeridos, IA desactivada por defecto, puertos internos no publicados y montaje privado de solo lectura.
- [Secret review #46](https://github.com/jlopfri921/ppddand-simu/actions/runs/49022283744): éxito sobre b808561.
- Inventario de CI #1256: 193 rutas, 193 pares método/ruta, 193 operaciones OpenAPI únicas; 12 accesos públicos o de entrada/salida de sesión, 181 con guardas detectadas, 0 pendientes de clasificación estática.
- [CI #1258](https://github.com/jlopfri921/ppddand-simu/actions/runs/49022283782): sobre b808561: integración completada con éxito, 35/35 etapas positivas (incluidas preparación y limpieza), control estricto de clasificación, matriz docente, Chromium, HTTPS, persistencia IA determinista y recursos privados.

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

12 de 12 bloques aceptados dentro del alcance interno de la fase. CI #1258 positiva confirmada. La CI #1260, correspondiente al registro documental anterior (e4b40e1), estaba en ejecución en el momento del cierre; auditoría de secretos #47 positiva. El presente cambio es exclusivamente documental. La aceptación corresponde al código técnico de b808561, no a una certificación de producción.

La detección estática de guardas no prueba por sí sola la autorización efectiva de cada recurso. Las pruebas de integración complementan ese inventario, sin sustituir una auditoría externa. No se certifica despliegue real en un centro, inferencia con Ollama real ni ausencia de vulnerabilidades. Se posponen refactorizaciones no imprescindibles. No fusionar main ni publicar una versión estable basándose únicamente en este registro.
