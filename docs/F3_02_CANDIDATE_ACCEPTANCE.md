# F3.02 — Protocolo de aceptación de candidata interna 1.0.0

Estado: preparación iniciada. No es una release, etiqueta ni autorización de publicación.
Base de preparación: c8db503d936165e1ffb1272e27d5b91491bcea45.
PR #1 borrador, feature/initial-architecture. Secret review #74 y Resource distribution review #29 superadas; CI #1313 pendiente al registrar. No considerar esta base candidata aceptada.

## Identidad y aislamiento
- Registrar SHA exacto de la candidata, fecha, entorno, versiones Docker/Compose, recursos del host y responsable.
- Usar instalación desechable y datos sintéticos: centro ficticio, cursos, docentes, alumnado, pruebas y recursos de creación propia. No usar credenciales reales, datos personales ni materiales oficiales sin autorización.
- Verificar identificación inequívoca de simulador no oficial y nombre del centro configurado. Seleccionar plantilla clásica o moderna antes de publicar la prueba.
- Mantener admin separado, gestión docente para dirección y autorizados, aplicadores, correctores y análisis según permisos. La sección de informes se denomina Informes, con destinatario en el propio informe.
- No publicar puertos externos, imágenes, etiquetas ni paquetes; IA desactivada por defecto. Limpiar el entorno desechable al terminar.

## Matriz de aceptación
| ID | Actuación | Evidencia mínima | Estado |
|---|---|---|---|
| 01 | Preparación | SHA de partida y protocolo | Completada para base interna 005d410 |
| 02 | Instalación limpia | arranque, health, esquema, configuración y bloqueo inicial | Superada en 005d410 (HTTP local) |
| 03 | Gestión institucional | alta admin, centro, curso, grupos, perfiles y denegaciones | Superada en #2 |
| 04 | Preparación de prueba | preguntas, rúbricas, competencia, publicación y plantilla elegida | Superada en alcance de convocatoria y apertura #4; autoría escrita en revisión |
| 05 | Alumnado | acceso, navegación, temporizador, guardado, entrega y aislamiento | Superada por API en #6–7 |
| 06 | Corrección | resultados esperados, manual, automática y asistencia IA supervisada | Automática #8, manual #9, ponderación #19, IA determinista #18 y Chromium #1363 superadas; Ollama real pendiente |
| 07 | Análisis e informes | agregación, privacidad, destinatario y exportaciones disponibles | Aceptación funcional interna: análisis #20–22, informes #23 y exportaciones #24 superados; revisión visual documental pendiente |
| 08 | Usabilidad | capturas, teclado, contraste, tamaños de pantalla y errores | CI #1381 superada, Chromium #1388 superado; recuperación #1390 superada; revisión visual y lectores de pantalla pendientes |
| 09 | Persistencia y rendimiento | reinicio, copia/restauración, actualización y carga medida | Reinicios #28, restauración #29, HTTPS recuperado #30, lectura concurrente #31 superados; aulas #32, actualización #8 y regresión #35/CI #1410 superadas; aceptación interna |
| 10 | Documentación | instalación reproducible, operación y recuperación | Guías redactadas e índice comprobado; aceptación documental interna, ejecución manual externa pendiente |
| 11 | Aceptación de candidata | CI y auditorías del SHA exacto, incidencias y decisión | Pendiente |
| 12 | Preparación 1.0.0 | versión, notas, licencia y autorización de publicación | Pendiente |

## Reglas de aceptación
Cada prueba registra ID, SHA, entorno, pasos, resultado esperado/observado, evidencia sin datos sensibles e incidencias. Estados: pendiente, superada, fallida, bloqueada, no aplicable con justificación. No contabilizar pruebas mock como E2E real. Diferenciar inferencia determinista de Ollama real. No cerrar una prueba sin resultado observado. Repetir pruebas relevantes tras correcciones; conservar evidencias de la candidata exacta. Cualquier pérdida de datos, fuga de respuestas, acceso indebido o fallo de instalación bloquea aceptación. Separar aceptación interna de publicación; aplicar DISTRIBUTION_CHECKLIST.md y mantener F3.01e abierta.

## Registro inicial
[CI #1313](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025995503), [Secret review #74](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025995442), [Resource distribution review #29](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025995357).
La evidencia histórica de F3_01H_ACCEPTANCE.md orienta las pruebas pero no sustituye la candidata única. No se ha ejecutado un simulacro nuevo por crear este documento.

## F3.02.01–02 — Base interna y primera instalación

Base de pruebas identificada: 005d4106941055ba36fa409034a2bf35a163e733. [Candidate clean installation #1](https://github.com/jlopfri921/ppddand-simu/actions/runs/49026239128), job 150799294153: 10/10 etapas positivas, incluidas preparación y limpieza. Instalación desde volumen vacío, health PostgreSQL, siete espacios, catálogo LEN/MAT/ENG/FRA, administrador no configurado, accesos sin autenticación rechazados, identificación PPDDAND-SIMU, revisión 0052, reinicio y persistencia de catálogo/esquema, eliminación de volúmenes desechables. Entorno Ubuntu CI con HTTP local, no instalación real de centro ni configuración administrativa positiva. Secret review #76 y Resource distribution review #33 superadas en el mismo SHA; CI #1317 aún sin conclusión al registrar. La preparación e instalación de esta base quedan aceptadas internamente; repetir en candidata definitiva y comprobar HTTPS y alta administrativa por separado. Sin publicación.

## F3.02.03–06c — Evidencias y brecha funcional

Candidate clean installation [#2](https://github.com/jlopfri921/ppddand-simu/actions/runs/49026510459), [#4](https://github.com/jlopfri921/ppddand-simu/actions/runs/49026747006), [#6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49026877737), [#7](https://github.com/jlopfri921/ppddand-simu/actions/runs/49026971257) y [#8](https://github.com/jlopfri921/ppddand-simu/actions/runs/49027178095) superadas en sus respectivos commits. Corrección manual #9 pendiente al registrar.

La revisión de ai_provider.py, correction.py y AI_SETUP.md confirma que la IA actual genera materiales, no propuestas de corrección de respuestas. La corrección manual y automática funciona independientemente de IA. No declarar asistencia IA de corrección aceptada. Propuesta de requisitos antes de implementar: uso opcional local desactivado por defecto; no enviar datos personales ni credenciales; acceso limitado al corrector asignado; entrada mínima de respuesta y rúbrica, con revisión de privacidad y tratamiento de texto no confiable; salida estructurada de niveles y justificación validada por servidor; propuesta separada de puntuación efectiva; aceptación o modificación expresa por docente con control de revisión y trazabilidad; pruebas deterministas y prueba real Ollama diferenciadas. No modificar notas automáticamente. Mantener el requisito abierto hasta implementar y validar o aprobar explícitamente su aplazamiento. No bloquear las pruebas de análisis e informes independientes de IA.

## F3.02.06–07 — Consolidación de evidencias

La brecha descrita anteriormente es histórica: se ha implementado asistencia de corrección opcional, con migración 0053, propuestas independientes, revisión expresa, permisos de corrector asignado y activación deshabilitada por defecto. No confundir aceptación determinista con prueba real de Ollama ni con autorización institucional de tratamiento de datos.

| Evidencia | SHA | Alcance observado |
|---|---|---|
| [Candidata #9](https://github.com/jlopfri921/ppddand-simu/actions/runs/49027315764) | 981028a6cb9fd6d6b86401f0072dcefbcdcf4d6a | Corrección manual con rúbrica |
| [Candidata #18](https://github.com/jlopfri921/ppddand-simu/actions/runs/49028311663) | 714e679ab570dc2bee69711e63bf31e39dd40cd0 | IA determinista, permisos HTTPS y transacciones |
| [CI #1363](https://github.com/jlopfri921/ppddand-simu/actions/runs/49028426113) | 50118eddc376a6826f7cf286d695c50ccf24e63a | Interfaz Chromium con API simulada |
| [Candidata #19](https://github.com/jlopfri921/ppddand-simu/actions/runs/49028923910) | ecd79277c9aae85ec0e13dd3372153cccd3ba9a5 | Ponderación y normalización |
| [Candidata #20](https://github.com/jlopfri921/ppddand-simu/actions/runs/49029113387) | dc58935f2c033230417a76c1e64c7b3daffab0e1 | Análisis agregado |
| [Candidata #21](https://github.com/jlopfri921/ppddand-simu/actions/runs/49029298954) | 8b188b4ef77207cd95df0d8a283c83b5900e76a3 | Indicadores curriculares |
| [Candidata #22](https://github.com/jlopfri921/ppddand-simu/actions/runs/49029420029) | a849127236951877c383444e4b6e149dac998dea | Comparaciones y referencias |
| [Candidata #23](https://github.com/jlopfri921/ppddand-simu/actions/runs/49029647520) | 2e47ec7669ac7271568bdb57adb76f928ea16153 | Borradores, evidencias, destinatarios y titularidad |

Pendiente al registrar: [candidata #24](https://github.com/jlopfri921/ppddand-simu/actions/runs/49029765243), SHA c2fd116b049a14df84c525eba8247ae94b5bb473, exportaciones PDF y DOCX. La revisión estructural de documentos no equivale a revisión visual. No cerrar aún bloques 06 y 07 completos. Repetir pruebas en el SHA definitivo. Mantener Ollama real y revisión institucional de privacidad como pendientes explícitos; continuar usabilidad de forma independiente.


## F3.02.07–08 — Exportaciones y usabilidad

- [Candidata #24](https://github.com/jlopfri921/ppddand-simu/actions/runs/49029765243), SHA c2fd116b049a14df84c525eba8247ae94b5bb473: exportaciones reales PDF/DOCX por HTTPS, permisos, revisiones, supresión estadística, contenido de veinte actuaciones, estructura OOXML y paginación PDF superadas. Bloque 07 aceptado funcionalmente en su alcance interno. Pendiente revisión visual de documentos en aplicaciones de escritorio.
- [CI #1381](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030039083), SHA ee03f2eff3c80792796edaa5ab4fad7e147ee47e: ejecución completa superada; navegación e identidad sintética, tema persistente y recuperación de respuestas públicas malformadas.
- [Candidata #27](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030238867), SHA 26583e827bae28fdb0132fb400bfb4a628f20e79: instalación y flujo funcional con cambios de accesibilidad superados.
- [CI #1388](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030327294), SHA cda808f713da160a467d7e8c6628d7abb9d3736c: etapas Chromium superadas; contraste de muestras de pantalla inicial, enlace de salto y foco, anchuras 320/390/768/1366/1920. CI completa aún en ejecución al registrar.
- [CI #1390](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030432440), SHA 3e9871d407e130926256940acb1eb926211b29b2: recuperación de guardado tras HTTP 503 en ambas plantillas, pendiente de resultado observado.

No declarar conformidad WCAG completa ni recuperación de borradores no guardados tras cierre del navegador. La revisión manual de lectores de pantalla y escritorios institucionales sigue abierta. No bloquear las pruebas de persistencia y rendimiento independientes. Repetir los controles pertinentes en la candidata definitiva.


## F3.02.09 — Evidencias de estabilidad y carga

| Ejecución | SHA | Resultado observado |
|---|---|---|
| [Candidata #28](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030653112) | 044ab4522e8cb2004af352270a8d2064dc700eb3 | Reinicios backend, frontend y db, 21 comparaciones API y controles de acceso |
| [Candidata #29](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030798161) | 0399c9fa060d607ec082c06c27a7ee9fcd804680 | pg_dump/pg_restore y huellas de todas las tablas públicas, esquema 0053 |
| [Candidata #30](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030929049) | 79976e85fbd627808723052408d9620794e80828 | Backend conectado realmente a base restaurada, HTTPS, resultados y exportaciones |
| [Candidata #31](https://github.com/jlopfri921/ppddand-simu/actions/runs/49031027146) | c255049b3141a29145bf8eaa624c73b88becc5c5 | 200 lecturas HTTPS sin errores, 10/30/60 clientes concurrentes |
| [CI #1390](https://github.com/jlopfri921/ppddand-simu/actions/runs/49030432440) | 3e9871d407e130926256940acb1eb926211b29b2 | CI completa superada; recuperación de respuesta tras HTTP 503 en ambas plantillas |

### Métricas observadas de candidata #31 (ms)

| Clientes | Endpoint | P50 | P95 | Máximo |
|---|---|---:|---:|---:|
| 10 | health | 72.9 | 82.2 | 82.2 |
| 10 | subjects | 68.0 | 79.3 | 79.3 |
| 30 | health | 165.6 | 217.9 | 218.9 |
| 30 | subjects | 182.5 | 219.8 | 220.9 |
| 60 | health | 367.6 | 452.0 | 453.9 |
| 60 | subjects | 360.0 | 438.1 | 443.0 |

Carga sintética breve, no capacidad garantizada de producción. [Candidata #32](https://github.com/jlopfri921/ppddand-simu/actions/runs/49031139072), SHA 782856daa3838d2b7453099dc311c56880c4976e, sigue en ejecución al registrar: 60 alumnos, dos grupos, hasta 30 trabajadores concurrentes de realización. No cerrar bloque 09 hasta verificar ese resultado y repetir actualización de esquema en la candidata definitiva. Recuperación física en otro servidor, recursos externos y RTO/RPO institucionales no acreditados.

### Endurecimiento pendiente antes de fijar candidata

La restricción SQL ai_proposal_review_consistency de 0053 permite UNKNOWN cuando result_revision es NULL en estado accepted/modified. Añadir migración posterior que exija explícitamente result_revision IS NOT NULL y probar rechazo de escritura inconsistente; preservar historial de migraciones. Actualizar expectativas de esquema de workflows y pruebas conjuntamente. No declarar resuelto hasta comprobar migración y regresión.


## F3.02.09h — Carga de aulas y control de actualización

[Candidata #32](https://github.com/jlopfri921/ppddand-simu/actions/runs/49031139072), SHA 782856daa3838d2b7453099dc311c56880c4976e: ejecución completa superada. Dos grupos de 30, 60 sesiones, hasta 30 trabajadores concurrentes de realización; 60 entregas, 60 evaluaciones completas, media 50 % en cada grupo y cero errores. Ciclo individual de lectura, escritura, relectura y entrega: P95 1418.4 ms, máximo 1466.2 ms. No incluye tiempo de lectura humana ni autenticación.

Migración 0054 implementada en f27e5cdc4e1b3a9d4ece2020867a90bbba15f259, sin reescribir 0053. La nueva restricción exige result_revision no nula para propuestas aceptadas/modificadas; valida las filas existentes sin corregir puntuaciones silenciosamente. Expectativas de actualización y restauración alineadas. Prueba directa SQL en e7e7b7283ff3f7a38f9552f92102c07609a8b246.

Pendientes de confirmación al registrar:
- [Database upgrade #8](https://github.com/jlopfri921/ppddand-simu/actions/runs/49031383676), SHA 0c557ee92c3a61f0afb7eaf071946f0e455e521a: actualización 0050 a 0054, conservación de filas históricas y restauración de copia previa.
- [Candidata #35](https://github.com/jlopfri921/ppddand-simu/actions/runs/49031391892), SHA e7e7b7283ff3f7a38f9552f92102c07609a8b246: instalación limpia, rechazo SQL de revisión nula, regresión funcional, restauración y carga.
- [CI #1410](https://github.com/jlopfri921/ppddand-simu/actions/runs/49031391841) en el mismo SHA. Secret review #125 y Resource distribution review #126 superadas.

Las cinco actuaciones principales de estabilidad cuentan con evidencia histórica positiva, pero el cierre del bloque 09 queda condicionado a la validación del nuevo esquema. Se permite avanzar en documentación sin declararlo cerrado.


## F3.02.10 — Consolidación documental interna

Database upgrade #8 y candidata #35 completadas satisfactoriamente; CI #1410 completa superada en e7e7b7283ff3f7a38f9552f92102c07609a8b246. El bloque 09 queda aceptado en alcance interno. El rechazo SQL de revisión nula y la regresión de 60 alumnos se observaron en los logs de #35; P95 1889.6 ms, máximo 1921.6 ms, cero errores.

Guías de instalación, administración, gestión, aplicación, corrección, informes, IA, copias e incidencias disponibles en docs/README.md; README principal y CHANGELOG actualizados en 6415a55fae03d9df4387611fc67607a151129abb. La documentación conserva la versión 0.1.0-dev y restricciones de uso sintético. Revisión de referencias Markdown de README, índice y changelog: 27 destinos únicos; 0 no presentes en inventario de cambios de PR. No constituye prueba de ejecución de todos los comandos en Windows/macOS ni validación de capturas. Aceptación documental interna limitada a redacción y coherencia de referencias y procedimientos; pendientes pruebas manuales y aceptación definitiva. Los registros históricos no se reescriben como resultados actuales.

Siguiente: cerrar recuperación administrativa con código real sintético y fijar una candidata de pruebas única. Ollama real, revisión visual y lectores de pantalla y distribución permanecen abiertos.


## F3.02.11 — Candidata coordinada 01

Recuperación administrativa: [candidata #36](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032755001), SHA 446679ea5f80c1f2740c474c3043a5c352ca005a, completada con éxito (11/11 pasos). El log confirma Candidate administrator recovery and one-use code passed. Se ejercitaron las funciones reales con entrada de consola simulada y códigos sintéticos suministrados por la prueba, no una captura manual de códigos del PDF. Contraseña anterior invalidada según verificación de hash, acceso HTTPS con nueva contraseña, dos sesiones revocadas, rechazo de códigos y respuestas incorrectos y reutilización, 24 códigos disponibles, auditoría. Regresión de 60 alumnos: P95 1952.5 ms, máximo 1980.9 ms, cero errores.

Base nominada: cb4d05446f29d74d1403ebc5e144f92dc5467866, internal-1.0.0-validation-01. Los nueve workflows se han observado activados sobre ese SHA. Estado al registrar:

| Workflow | Ejecución | Estado |
|---|---|---|
| CI | [#1446](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909229) | En cola |
| Candidate clean installation | [#38](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909185) | En cola |
| Database upgrade | [#10](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909199) | En cola |
| Database recovery | [#14](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909186) | En ejecución |
| Container inventory | [#37](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909282) | En cola |
| Dependency inventory | [#8](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909209) | En cola |
| Container network policy | [#14](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909246) | En cola |
| Secret review | [#146](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909214) | En cola |
| Resource distribution review | [#162](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909222) | En cola |

Este registro posterior es exclusivamente documental y no sustituye el SHA nominado. No declarar aceptación automática hasta observar los nueve resultados. Ollama real, comprobaciones manuales de accesibilidad y visualización, licencia y distribución siguen pendientes. No se autoriza publicación.
