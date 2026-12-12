# Requisitos consolidados
- Centro y curso configurables; instalación local o alojamiento autorizado, PostgreSQL privado, sin telemetría.
- Admin inicial admin/admin solo durante bootstrap aislado, cambio obligatorio, pregunta secreta como factor complementario y matriz PDF de 25 códigos aleatorios de un uso; hashes, revocación y recuperación local.
- Docentes: alta administrativa por correo y usuario IdEA, contraseña propia, activación local o SMTP opcional. Roles separados.
- Grupos de hasta 33 credenciales ficticias, marcadas al repartir, convocatorias por grupo, fecha, hora, materia y parte. No registrar nombres reales del alumnado.
- Alumnado: comprobación TIC, estímulos, respuestas, audio, temporizador, autoguardado, revisión, entrega y recuperación.
- Gestor: editor visual, duplicación, biblioteca, constructor de pruebas, rúbricas editables/versionadas, importación de paquetes, idiomas ampliables.
- Contenido objetivo: 1000 preguntas originales y 150 audios; Lengua, Matemáticas, Inglés y Francés. Validar contenidos y licencias. Audios neuronales pendientes; no bloquear infraestructura.
- Corrector: códigos configurables, corrección automática y manual, ejemplos y formación.
- Análisis: centro, grupos, zona, ISEC similar y Andalucía; separar resultados de práctica, escenarios sintéticos y referentes oficiales. No equiparar escalas sin calibración. ETCP: informes y planes de mejora.
- Formación: ayuda contextual, guías aplicador/corrector, prácticas e incidencias.
- Accesibilidad, tema claro/oscuro, versión visible, pruebas de carga objetivo 250 usuarios, HTTPS, copias, conservación limitada. Contrastar manuales y pantallas oficiales antes de afirmar fidelidad.

## Auditoría previa a 1.0.0 — inventario inicial (12/12/2026)
Revisión e5f80eb. No constituye aceptación ni autoriza despliegue. Los requisitos originales anteriores siguen vigentes; las fases siguientes son una propuesta de orden de cierre, no una reducción unilateral del alcance.

| Bloque | Evidencia localizada | Comprobación pendiente |
|---|---|---|
| Institución, roles, recuperación | backend/institution.py, security.py, teachers.py, bootstrap.py, recovery.py; tests/security_flow.py | Contrastar requisitos originales, revocación, recuperación y configuración de instalación autorizada |
| Convocatorias y alumnado | convocations.py, student.py, timing.py, expiry.py; tests/test_timing.py, browser_grouped.mjs | Piloto completo, carga de 250 usuarios, interrupción real, accesibilidad y contraste oficial |
| Banco, constructor y corrección | bank.py, exams.py, rubrics.py, correction.py; frontend/src/CompositeBuilder.tsx | Cierre F2.14 y revisión pedagógica de reglas y publicación |
| Materiales y contenidos | released.py, media.py, ai_provider.py; PED_EVIDENCE_REGISTER.md; tests/test_released_* | Inventario cuantitativo de contenido validado y derechos; objetivos 1000 preguntas y 150 audios no acreditados |
| Análisis, referentes y ETCP | Requisito original anterior; no se identifica módulo dedicado en inventario de archivos backend/frontend | Auditar rutas y funciones existentes antes de decidir alcance; no equiparar escalas sin calibración |
| Formación y familiarización | frontend/src/ApplicatorRehearsal.tsx, CorrectorRehearsal.tsx, ExamRehearsal.tsx | Contrastar guías, recorridos y aceptación humana |
| Instalación y operación | compose.yml, compose.https.yml, compose.ai.yml, compose.released.yml, deploy/, tools/ | Auditar scripts, ensayo instalación limpia, actualización, copia/restauración y conservación limitada |

README todavía identifica 0.1.0-dev y prohíbe datos reales y exposición a Internet. Mantener advertencia hasta autorización explícita y evidencias de aceptación. DEVELOPMENT_STATUS.md es un registro histórico acumulativo: los pendientes de entradas antiguas deben contrastarse con el código actual, no copiarse como estado vigente. No se asigna porcentaje global de finalización. CI 755/756 de e5f80eb en ejecución en el momento del inventario; última revisión completamente verde conocida 0483943 (741/742). No generar release ni promover a main mediante esta auditoría.

### Contraste funcional de análisis e informes (F2.17, auditoría preliminar)
Revisión a8acad6. app.py anuncia espacio results (ETCP y Dirección); teachers.py define roles analysis, results y leadership y permite acceso a espacios correspondientes. Esto acredita catálogo y autorización de entrada, no un motor de informes. correction.py ofrece resultados por convocatoria, con puntuación normalizada/ponderada, unidades y competencias independientes; Correction.tsx muestra resultados de entrenamiento y exporta códigos CSV (CI todavía pendiente). campaigns.py dispone de series diagnósticas y consultas de grupos/roster. DataCharts.tsx y DataTables.tsx son recursos de contenido de preguntas, no evidencia de un panel analítico institucional. No se localizó un router específico de informes ni una implementación de comparativas ISEC/zona/Andalucía en los archivos inspeccionados.

Cierre requerido: contrastar acceso y alcance por rol y convocatoria; definir agregación por centro/grupo/serie con denominadores explícitos, exclusión de intentos incompletos y resultados sin calificación global; separar simulación de referentes oficiales versionados y no comparar escalas incompatibles; comprobar supresión de grupos pequeños y exportación sin credenciales; diseñar informes ETCP y planes de mejora con revisión humana. Reutilizar resultados autorizados de corrección, no duplicar puntuación. No inventar referentes, ISEC ni datos oficiales. El estado de este bloque pasa de inventario desconocido a infraestructura parcial localizada; falta revisión exhaustiva de rutas y pruebas antes de implementar. F2.14 sigue abierta; no se autoriza release.

### F2.16.1 — Criterios de consolidación de contenidos
Inventario de partida: PED_EVIDENCE_REGISTER.md registra 27 ZIP internos legibles de 29, 54 PDF y 9 audios únicos de los recursos liberados aportados. Estos son archivos de evidencia, no preguntas originales validadas ni recursos autorizados para publicación. Los objetivos originales de 1000 preguntas y 150 audios permanecen vigentes; no hay recuento acreditado de elementos originales validados. No sumar bloques extraídos ni candidatos importados a estos objetivos.

| Control | Evidencia exigida |
|---|---|
| CT01 | Censo real por materia, procedencia, estado de revisión y tipo de pregunta; distinguir entidad y revisión |
| CT02 | Inventario de audios únicos, materia, origen, asociación y calidad revisada |
| CT03 | Separación de originales, generación asistida y liberados; derechos y trazabilidad |
| CT04 | Verificación de recursos, respuestas, puntuaciones, códigos y rúbricas antes de publicación |
| CT05 | Cobertura de LCL, MAT, ENG y FRA, sin inferir baremos oficiales |
| CT06 | Revisión humana y registro de exclusiones, duplicados y recursos incompletos |
| CT07 | Paquetes de contenido reproducibles y validación de importación sin publicación automática |

Siguiente: inspeccionar rutas, tablas y semillas existentes antes de implementar el censo. Los objetivos cuantitativos no se reducen sin decisión expresa del responsable. No generar contenido masivo no revisado para simular cumplimiento. F2.15 sigue condicionada a CI 834–837; este inventario no declara su cierre ni autoriza release.

### F2.16.7 — Contrato de intercambio de contenidos
Inspección de bank.py, exams.py, stimuli.py, rubrics.py y released.py: no se localiza un contrato general de paquetes portables. Los identificadores de versiones y recursos son locales; no se pueden reutilizar directamente entre instalaciones.
Primera etapa: paquete JSON de preguntas originales docentes autocontenidas, sin referencias externas a imágenes, estímulos o rúbricas, con versión de esquema, código de materia y campos declarativos del modelo Question. Exportación exclusiva de gestor; revisión de derechos antes de compartir. Importación transaccional como borradores, validación de todos los elementos antes de persistir, límites de tamaño y cantidad, rechazo de campos desconocidos y referencias locales. No importar estados de validación, propietarios, eventos ni identificadores externos. No convertir recursos liberados o asistidos por IA en originales mediante exportación. La declaración de origen de un archivo externo no acredita por sí sola la originalidad: registrar origen importado diferenciado y exigir revisión independiente. El objetivo de 1000 originales no debe incrementarse automáticamente por importación.
Segunda etapa: manifiesto de dependencias con claves portables, hashes de medios normalizados, rúbricas y estímulos versionados, resolución de referencias y control de derechos por recurso. No implementar sustitución silenciosa de referencias ni declarar portabilidad integral hasta comprobar esta etapa. Los paquetes no constituyen una copia de seguridad institucional. CI 844–845 positiva general; 846–853 en ejecución en la consulta. Objetivos cuantitativos no acreditados.

### Decisión del responsable — F2.17: Informes
El espacio general de informes se denominará «Informes», no «Informes ETCP» ni «Resultados y mejora». Cada informe indicará expresamente su destinatario (p. ej., ETCP, Dirección, departamentos didácticos, Claustro u otros órganos autorizados), finalidad, alcance y periodo. La selección de destinatario no concede permisos ni implica envío automático. Mantener el identificador interno results y los roles existentes; verificar autorización y minimización de datos por informe. Esta decisión no reduce los requisitos de análisis ni de planes de mejora.

### F2.16.9 — Balance técnico y condiciones de cierre
CI 885/886 positiva para las pruebas de intercambio v1, v2, v3 y paquetes de audio; trabajo integration de 886 inspeccionado, incluidas las etapas de Chromium y HTTPS/security flow. CI 887/888 positiva para consistencia del inventario de preguntas. Reconstrucción oral mediante manifiesto posicional y borrador de entrenamiento, interfaz e identificadores locales implementados; últimas CI 889–897 aún en ejecución en la consulta. No afirmar cierre total hasta comprobar estas ejecuciones.
Persisten límites: intercambio oral en varios pasos y manifiesto manual, no paquete de examen integral; hashes de archivos normalizados no equivalen a detección semántica; procedencia multimedia parcialmente declarativa; no prueba de concurrencia específica; inventarios no consultados contra una instalación real. No se acredita producción de 1000 preguntas originales y 150 audios, derechos de todos los recursos ni aceptación pedagógica. CT02 asociación efectiva de recursos y CT04/CT06 revisión humana siguen abiertos como requisitos de aceptación. Mantener objetivos originales y no publicar release.
### F2.17.1 — Alcance inicial de Estadísticas e Informes
Separar Análisis (consulta interactiva agregada) de Informes (documentos por destinatario y finalidad). Reutilizar corrección y sus reglas de elegibilidad sin duplicar puntuación. Primero contrastar resultados por convocatoria y roles; después agregados por grupo/centro/serie, denominadores y datos ausentes; supresión de grupos pequeños y prevención de inferencia por diferencias; referentes externos únicamente documentados, versionados y comparables. Los resultados del simulador no son resultados oficiales PED. Informes con destinatario, alcance, periodo, metodología, limitaciones, resultados y propuestas de mejora sujetas a revisión humana. Sin envío automático. No ampliar permisos de correctores ni exponer datos individuales a roles de análisis/informes por defecto.

### Decisión del responsable — F3.03/F3.06: organización docente
Tres perfiles funcionales visibles: Administración (cuenta administrativa independiente), Profesorado de gestión (equipo directivo y docentes expresamente autorizados), Profesorado aplicador (docentes responsables de pruebas asignadas; corrección únicamente con autorización específica). Formación y ayuda es transversal. El alumnado mantiene acceso independiente.
Conservar los roles técnicos manager, leadership, analysis, results, applicator y corrector y sus comprobaciones de servidor. Los grupos visuales no conceden permisos. Un docente puede disponer de funciones de ambos grupos. El permiso leadership no implica automáticamente manager, ni applicator implica corrector. El administrador concede o revoca roles y las asignaciones específicas siguen sujetas a las comprobaciones por convocatoria. Mantener el nombre Informes. No introducir una jerarquía de privilegios implícita ni modificar los permisos históricos sin autorización.
Aceptación: comprobar agrupación visible por rol, ausencia de secciones no autorizadas, acceso combinado, revocación y separación de cuenta administrativa y docente. Cualquier delegación de altas docentes o ampliación de permisos requiere decisión explícita y pruebas de seguridad.
