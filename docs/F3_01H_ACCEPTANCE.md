# F3.01h — Aceptación técnica general de arquitectura

Fecha: 2026-12-12. Estado: abierta; consolidación inicial completada. PR #1, rama feature/initial-architecture.

## Base técnica verificada

[CI #1287](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537166), commit 356483b7e7fa4fdde6825ad7b20cff0420a28206: 35/35 etapas positivas, incluidas preparación y limpieza. Se verificaron arquitectura y empaquetado, políticas de capacidad y tiempo, recursos privados, renderizado y rechazo de alteraciones, privacidad de errores, matriz docente, rutas OpenAPI, puntuación, contratos de IA, Chromium (rúbricas agrupadas y recuperación de interfaz), migraciones y semilla, administración bloqueada inicialmente, recuperación, guardas de acceso, HTTPS y persistencia de IA determinista y montaje privado.

Registro exacto: 193 rutas, 193 pares método/ruta, 193 operaciones documentadas únicas; 12 accesos públicos o de entrada/salida de sesión, 181 guardas detectadas. La clasificación estática no acredita permisos efectivos por recurso.

Mismo commit: [Container inventory #35](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537244), [Resource distribution review #3](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537151) y [Secret review #61](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537120), superados.

Evidencia posterior complementaria: [Dependency inventory #6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025054216), [Resource distribution review #15](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025272190) y [Secret review #67](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025272144), superados en commits distintos; CI #1299 aún en ejecución al registrar este documento.

## Seguimiento

| Bloque | Estado |
|---|---|
| 01 Consolidación de evidencias | Completada |
| 02 Backend | Pendiente de revisión de aceptación |
| 03 Frontend | Pendiente |
| 04 Persistencia y migraciones | Pendiente |
| 05 Seguridad y autorización | Pendiente |
| 06 Infraestructura | Pendiente |
| 07 Aceptación técnica integral | Pendiente |

Consultar F3_01G_ACCEPTANCE.md, BASE_IMAGES.md, DISTRIBUTION_CHECKLIST.md y RESOURCE_RIGHTS.md. La evidencia de varios commits no constituye aceptación de una candidata única. Repetir pruebas relevantes en la candidata final y registrar resultados. No certificar instalación real en centro, inferencia real de Ollama ni ausencia absoluta de vulnerabilidades. F3.01e permanece abierta; la licencia propia, avisos completos y obligaciones de distribución no quedan resueltos por la aceptación técnica interna. No fusionar ni publicar mediante este registro.
