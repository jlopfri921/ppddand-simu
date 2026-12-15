# Historial de cambios

## 1.0.0 · preparación para distribución

- Acceso docente por perfil con tareas, filtros y convocatorias compactas.
- Simulacro de 2.º ESO con Lengua, Matemáticas e idiomas simultáneos. Reparto por clase, seis partes por alumno y credenciales por plaza.
- Corrección automática, manual y agrupada. Ollama se incluye en beta. Requiere configuración del servidor y permiso del centro. La validación con modelo real queda pendiente.
- Esquema 0064. La actualización desde 1.0.0-rc.1 con esquema 0064 no cambia el esquema. Las revisiones siguientes son históricas.


## 1.0.0-rc.1 — candidata interna pendiente de aceptación

Versión anterior: 1.0.0-rc.1. No publicada ni etiquetada. Sin fecha de release, etiqueta ni publicación 1.0.0.

### Funcionalidades incorporadas

- Planificador de 2.º ESO con vista previa y creación conjunta de dos o seis borradores de 30 minutos a partir de los modelos instalados. Reutiliza preguntas, rúbricas, audios y recursos. No publica automáticamente.
- Indicadores por parte de criterios y competencias vinculados, preguntas pendientes de validación y escucha colectiva. Pruebas de reversión, reintentos y conservación del banco.

- Administración institucional independiente y permisos docentes granulares, activación y revocación de sesiones.
- Banco de preguntas versionado, estímulos, rúbricas, recursos multimedia y revisión privada de recursos liberados autorizados.
- Perfiles de evaluación, constructor de modelos, campañas y convocatorias; elección de plantilla clásica/moderna antes de apertura.
- Motor de examen con tipologías variadas, temporización, escucha, respuestas persistentes, entrega y supervisión de incidencias.
- Corrección automática, manual y agrupada, ponderaciones y escala interna; asistencia IA opcional con decisión humana.
- Análisis agregado y curricular, referencias contextualizadas, supresión por privacidad, informes y planes de mejora, exportación PDF/DOCX.
- Instalación Docker, HTTPS local, documentación por responsabilidades y procedimientos de recuperación.

### Integridad y pruebas

- Migración 0054: revisión de resultado obligatoria para propuestas IA aceptadas o modificadas, sin reescribir la migración anterior.
- Actualización 0050 a 0054 y recuperación de copia previa verificadas en Database upgrade #8.
- Candidata #35: instalación limpia, recorrido sintético, integridad SQL, persistencia, restauración y dos aulas de 30 alumnos sin errores.
- CI #1410: regresión completa superada en e7e7b7283ff3f7a38f9552f92102c07609a8b246.

- Candidata #36: recuperación administrativa mediante código de un solo uso, revocación de sesiones y cambio de contraseña comprobados con datos sintéticos.

### Consolidación de seguridad y administración (esquema 0061)

- Migraciones 0055–0059: niveles educativos, tareas e historial de corrección, validación de resultados y preferencias institucionales.
- Migraciones 0060–0061: limitación de intentos de autenticación por cuenta docente y participante, con guardas independientes para credenciales desconocidas y activaciones.
- Revocación de sesiones y comprobación transaccional de autorización en escrituras docentes.
- Portal estudiantil independiente con gateway HTTPS y rutas restringidas, sin enlaces de gestión.
- Importación estructurada JSON, ZIP, Word y Excel; validación previa y límites de archivos y multimedia.
- Panel administrativo de mantenimiento y conservación agregada, sin purgas automáticas.
- Nuevas pruebas de concurrencia, aislamiento, privacidad, integridad de importación y auditoría; validación automatizada integral superada en la revisión indicada a continuación.

### Pendientes antes de publicación

- Validación automatizada: 12/12 workflows superados en `12eb4759eb00915464946f6dc10eb1561834cc44`.
- E12: 42/42 resultados declarados correctos por el usuario; entorno no verificado independientemente. E1–E11, incluido Ollama real, pendientes.
- Apache-2.0 para código propio y modalidad fuente/Docker autorizadas el 2026-12-13. Cumplimiento de terceros y publicación pendientes.
- Autorización institucional y revisión específica antes de cualquier tratamiento de datos reales.

Véase [registro de aceptación](docs/CANDIDATE_ACCEPTANCE_RECORD.md). Estas notas describen trabajo incorporado en la rama de desarrollo y no constituyen una release.
