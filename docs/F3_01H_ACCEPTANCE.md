# F3.01h — Aceptación técnica general de arquitectura

Fecha: 2026-12-12. Estado: aceptación técnica interna de arquitectura completada; aceptación de candidata final pendiente. PR #1, rama feature/initial-architecture.

## Base técnica verificada

[CI #1287](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537166), commit 356483b7e7fa4fdde6825ad7b20cff0420a28206: 35/35 etapas positivas, incluidas preparación y limpieza. Se verificaron arquitectura y empaquetado, políticas de capacidad y tiempo, recursos privados, renderizado y rechazo de alteraciones, privacidad de errores, matriz docente, rutas OpenAPI, puntuación, contratos de IA, Chromium (rúbricas agrupadas y recuperación de interfaz), migraciones y semilla, administración bloqueada inicialmente, recuperación, guardas de acceso, HTTPS y persistencia de IA determinista y montaje privado.

Registro exacto: 193 rutas, 193 pares método/ruta, 193 operaciones documentadas únicas; 12 accesos públicos o de entrada/salida de sesión, 181 guardas detectadas. La clasificación estática no acredita permisos efectivos por recurso.

Mismo commit: [Container inventory #35](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537244), [Resource distribution review #3](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537151) y [Secret review #61](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537120), superados.

Evidencia posterior complementaria: [Dependency inventory #6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025054216), [Resource distribution review #15](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025272190) y [Secret review #67](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025272144), superados en commits distintos; CI #1299 aún en ejecución al registrar este documento.

## Seguimiento

| Bloque | Estado |
|---|---|
| 01 Consolidación de evidencias | Completada |
| 02 Backend | Aceptado técnicamente en la base #1287 |
| 03 Frontend | Aceptado técnicamente en la base #1287 |
| 04 Persistencia y migraciones | Aceptada técnicamente en las bases verificadas |
| 05 Seguridad y autorización | Aceptada técnicamente en la base #1287 |
| 06 Infraestructura | Aceptada técnicamente en las bases verificadas |
| 07 Aceptación técnica integral | Completada para las bases verificadas; candidata final pendiente |

Consultar F3_01G_ACCEPTANCE.md, BASE_IMAGES.md, DISTRIBUTION_CHECKLIST.md y RESOURCE_RIGHTS.md. La evidencia de varios commits no constituye aceptación de una candidata única. Repetir pruebas relevantes en la candidata final y registrar resultados. No certificar instalación real en centro, inferencia real de Ollama ni ausencia absoluta de vulnerabilidades. F3.01e permanece abierta; la licencia propia, avisos completos y obligaciones de distribución no quedan resueltos por la aceptación técnica interna. No fusionar ni publicar mediante este registro.

## F3.01h.02 — Backend

Inspeccionado el workflow CI y los registros del job 150793845576 de CI #1287. Inventario: 26 módulos backend y 15 registros de router; 193 rutas y operaciones únicas, 181 guardas detectadas y 12 entradas públicas o de sesión. Superadas las etapas de arquitectura/empaquetado, políticas de tiempo/capacidad, inventario y pipeline de recursos privados, rechazo de manipulación, configuración de base de datos y privacidad de errores, matriz docente, consistencia OpenAPI, puntuación y contratos IA. Los logs confirman puntuación numérica, selección explícita, validación de rúbricas agrupadas, respuesta corta y persistencia de publicación. Smoke test positivo: PostgreSQL, siete espacios y frontend accesible. Seguridad HTTPS y persistencia IA determinista superadas. Aceptación técnica del backend limitada a esa base, sin inferencia externa real ni prueba exhaustiva de todas las combinaciones de entrada. Repetir en candidata final. Secret review #68 y Resource distribution review #17 positivos para 311b771; CI #1301 en ejecución al registrar este apartado.

## F3.01h.03 — Frontend

Revisados los registros del job 150793845576 de CI #1287: 53 módulos fuente, cero señales de ciclos y cero módulos no alcanzables desde el punto de entrada según el análisis estático; compilación Vite positiva (80 módulos transformados). Chromium: constructor de rúbricas agrupadas, historial de preguntas y rúbricas, corrección agrupada e informes/análisis institucional con API simulada; plantillas de alumnado moderna y clásica con plazo sintético fijo; recuperación ante almacenamiento bloqueado y respuestas públicas malformadas. Smoke test positivo del frontend y siete espacios. La integración HTTPS confirma flujos de corrección y persistencia en backend, pero las pruebas de navegador con mocks no constituyen una prueba de extremo a extremo de cada pantalla contra PostgreSQL. Quedan pendientes aceptación manual de experiencia de usuario, accesibilidad y navegadores/dispositivos adicionales en la candidata final. Secret review #69 y Resource distribution review #19 superadas para bf0899e; CI #1303 en ejecución al registrar este apartado. Aceptación técnica interna de la base #1287, no certificación visual ni publicación.

## F3.01h.04 — Persistencia y migraciones

CI #1287 (job 150793845576): revisión Alembic 0052 observada en PostgreSQL, catálogo inicial y reinicio del backend superados; persistencia de publicación, respuestas cortas, corrección, IA determinista y montaje privado de solo lectura confirmadas. [Database upgrade #3](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017310414), job 150770371405: 10/10 etapas positivas, incluidas preparación y limpieza; inicialización histórica, huellas de tablas, actualización 0050 a 0052, comparación de registros y rollback mediante copia. [Database recovery #6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017304815), job 150770353524: 12/12 etapas positivas; datos sintéticos, exportación y restauración integral, comparación del esquema y todas las tablas públicas, conexión de aplicación y reapertura HTTPS con identidad institucional y guarda comprobadas. Artefacto de evidencia 16635750605. Las ejecuciones especializadas corresponden a una base anterior; repetir recuperación y actualización en la candidata final. No acredita restauración de datos reales, tiempos de recuperación ni copias externas del almacén privado. Secret review #70 y Resource distribution review #21 positivas para 7e4abbf; CI #1305 en ejecución al registrar este apartado.

## F3.01h.05 — Seguridad y autorización

CI #1287, job 150793845576: matriz docente con 768 comprobaciones sobre 64 combinaciones de roles más rechazo de espacio desconocido (769 comprobaciones); inventario de 181 rutas con guardas detectadas y 12 públicas o de sesión. Superadas etapas de privacidad de validación, configuración de base de datos, bloqueo inicial de administración, recuperación, protección institucional, alta docente, guardas de lectura y escritura y flujo positivo HTTPS. Los registros confirman separación de roles institucionales y privacidad agregada, permisos de inventario, revocación de acceso a informes, sesiones múltiples, desactivación de liderazgo, privacidad del alumnado y revisiones de referencias externas. Los presets y agrupación de espacios se probaron en navegador con API simulada. [Secret review #71](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025670914) y [Resource distribution review #23](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025670870) positivas para cbd6363; CI #1307 en ejecución al registrar este apartado. Aceptación técnica limitada a la base probada: no certifica RGPD, auditoría de penetración, permisos exhaustivos por objeto ni despliegue real. Repetir pruebas relevantes en candidata final.

## F3.01h.06 — Infraestructura y contenedores

[Container inventory #35](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537244), job 150793845362: 15/15 etapas positivas. Cuatro imágenes construidas y auditadas, 288 registros de paquetes APK (db 46, gateway 18, backend 152, frontend 72), cero hallazgos Trivy en esa ejecución. Auditoría de rutas de aplicación: backend 82 archivos, frontend 4, db y gateway cero archivos en directorios examinados; cero coincidencias prohibidas. Los resultados vacíos en db y gateway no implican análisis completo de sus sistemas de archivos ni de capas.

[Network policy #9](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017258881), job 150770203553: 8/8 etapas positivas, topología Compose e instalación limpia, UID efectivo del backend, capacidades y NoNewPrivs verificados. [Base image lock #22](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017258828), job 150770203208: 6/6 etapas positivas, resolución de manifiestos fijados. [Configuration review #5](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024355528), job 150793251383: 7/7 etapas positivas, configuración base y perfiles opcionales, secretos y archivos privados. CI #1287 superó HTTPS y montaje privado persistente. Las ejecuciones especializadas pertenecen a distintas bases: no equivalen a una candidata única.

[Secret review #72](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025770236) y [Resource distribution review #25](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025770231) superadas para cc39290; CI #1309 en ejecución al registrar este apartado. Aceptación técnica interna de infraestructura: no certifica exposición a Internet, instalación real en centro, reproducibilidad binaria, ausencia absoluta de vulnerabilidades, cumplimiento jurídico ni inferencia real con Ollama. Repetir auditorías pertinentes en candidata final. No publicar imágenes ni fusionar main mediante este registro.

## F3.01h.07 — Cierre interno de arquitectura

[CI #1293](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025054214) superada para d0378928d9fbe08519ee86145fec6fc190176908, mismo commit que Dependency inventory #6 y auditorías de secretos #64 y recursos #9 positivas. Consolida una regresión posterior a la incorporación de controles de distribución. Para 0c4f50f se confirmaron [Secret review #73](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025913689) y [Resource distribution review #27](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025913665); CI #1311 pendiente al registrar el cierre.

Se cierran 7/7 bloques de revisión técnica de arquitectura sobre las bases verificadas, no sobre una única candidata final. F3.01e sigue abierta y F3.01 alcanza 7/8 bloques de seguimiento. Se puede comenzar F3.02 (preparación de candidata interna): fijar commit, repetir CI y auditorías especializadas, comprobar instalación limpia, actualización, recuperación, simulacro completo con datos sintéticos, usabilidad y accesibilidad, y documentar requisitos del centro y límites de IA. Mantener la publicación bloqueada hasta autorización expresa y cumplimiento de las condiciones de distribución. No declarar 1.0.0 estable ni fusionar main mediante este cierre.
