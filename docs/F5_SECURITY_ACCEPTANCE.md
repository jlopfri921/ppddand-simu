# F5.01 — Registro de riesgos y aceptación de seguridad

Base documental: abf633411f3ed5d39bf272274716b034068470a9. Alcance: candidata interna, datos sintéticos, sin publicación. Este inventario no es un pentest ni acredita controles nuevos. Las evidencias históricas de F3_02_CANDIDATE_ACCEPTANCE.md deben repetirse en el SHA definitivo.

## Límites de confianza

Navegador del alumnado, navegador docente y administración son clientes no confiables. El servidor autoriza cada operación y objeto; ocultar enlaces no es autorización. Separar origen/entrada del alumnado de gestión: retirar o modificar /prueba no debe llevar al acceso docente. Revisar configuración efectiva de gateway, frontend y API, no solo el menú. PostgreSQL, recuperación y copias permanecen privados. Ollama es opcional, local y desactivado por defecto. Los contenidos importados y las respuestas son entradas no confiables.

## Registro inicial

| ID | Riesgo a comprobar (no vulnerabilidad confirmada) | Prioridad | Evidencia requerida |
|---|---|---|---|
| S01 | Acceso del alumnado a gestión por URL, navegación directa o API | Bloqueante | Pruebas de origen, rutas, API, enlaces y recursos estáticos |
| S02 | Escalada de roles y acceso a objetos ajenos | Bloqueante | Matriz negativa por rol, titularidad, convocatoria y curso |
| S03 | Sesiones persistentes tras revocación, activación o recuperación | Bloqueante | Pruebas de caducidad, invalidación y uso único |
| S04 | Fuga de soluciones, rúbricas privadas, credenciales o respuestas ajenas | Bloqueante | Centinelas en JSON, exportaciones, medios, errores y caché |
| S05 | Manipulación del tiempo, entrega o guardado concurrente | Bloqueante | Pruebas de autoridad servidor, carreras e idempotencia |
| S06 | Importaciones malformadas, XSS, rutas de archivo y agotamiento | Alta | Límites, validación, rechazo atómico y renderizado seguro |
| S07 | Exposición de servicios, secretos, TLS y configuración insegura | Bloqueante | Inspección Compose efectivo, gateway y revisión de secretos |
| S08 | Datos identificables en informes, logs o IA | Bloqueante | Minimización, supresión, controles de exportación y proveedor |
| S09 | Auditoría insuficiente o manipulable | Alta | Registro de cambios críticos, acceso restringido, ausencia de secretos |
| S10 | Copia no recuperable o migración con pérdida de datos | Bloqueante | Ensayo aislado y restauración en SHA candidato |
| S11 | Dependencias vulnerables o distribución no autorizada | Alta | Inventario, revisión de avisos y licencia/distribución |
| S12 | Abuso de autenticación y operaciones costosas | Alta | Límites, concurrencia, errores uniformes y carga controlada |

Todos los controles quedan pendientes de validación en la candidata definitiva. No se asigna CVSS sin hallazgo reproducible.

## Secuencia de cierre

F5.02: aislamiento del alumnado y rutas públicas.
F5.03: autenticación, sesiones, activación y recuperación.
F5.04: matriz de permisos y acceso a objetos.
F5.05: protección de contenidos, respuestas, importaciones y exportaciones.
F5.06: privacidad, auditoría, IA y configuración de despliegue.
F5.07: dependencias, regresión y decisión de aceptación.

## Condiciones de aceptación

Cada caso debe registrar ID, SHA, entorno, precondición, resultado esperado/observado, evidencia saneada y estado (pendiente/superado/fallido/bloqueado/no aplicable justificado). Probar por HTTP real además de comprobaciones unitarias; los mocks no sustituyen integración. Repetir tras cambios relevantes. Ningún acceso indebido, fuga de soluciones, pérdida de datos ni fallo crítico puede quedar abierto. Riesgos altos requieren corrección o decisión explícita documentada del responsable, sin levantar los bloqueantes. Mantener autorización institucional, revisión de privacidad y derechos de distribución como puertas independientes. No usar datos reales ni habilitar exposición pública.

## Pendientes que no desaparecen con F4

Contrastar inventario de 1000 preguntas originales y 150 audios, objetivo de carga 250 usuarios, revisión humana de accesibilidad y documentos, Ollama real, licencia propia y derechos de materiales. Las pruebas históricas de 60 alumnos y restauración sintética no acreditan el objetivo de carga ni recuperación externa. Ver REQUIREMENTS.md, BACKUP_RESTORE.md y DISTRIBUTION_CHECKLIST.md. No modificar main, etiquetar ni publicar por este registro.
