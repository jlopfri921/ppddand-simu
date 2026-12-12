# Estado 0.1.0-dev
Infraestructura inicial en desarrollo. PostgreSQL privado, API de salud y catálogo de espacios, frontend informativo. No hay autenticación ni operaciones sobre datos personales. No exponer fuera de localhost hasta completar seguridad y HTTPS.
## Arranque
Copiar .env.example a .env y sustituir POSTGRES_PASSWORD por un secreto aleatorio. Ejecutar docker compose up --build -d. Abrir http://127.0.0.1:8080. Consultar docker compose logs si falla.
## Pendientes
Migraciones Alembic, configuración institucional, bootstrap admin restringido, recuperación PDF, docentes, convocatorias, motor de pruebas, corrección, contenidos, análisis y ayuda.

## A2 — Persistencia
Migración 0001: institución, cursos académicos, materias/idiomas y grupos de hasta 33 plazas. Catálogo precargado LEN/MAT/ENG/FRA. Sin datos reales ni endpoints públicos de escritura. La administración editable queda bloqueada hasta implementar autenticación y bootstrap seguro. CI pendiente de validación.

## A4–A6 — Seguridad inicial
Migración 0002, Argon2id, sesiones de dos horas con cookies Secure/HttpOnly/SameSite Strict, limitación global de intentos y revocación al salir. El bootstrap es exclusivamente por consola del servidor (`docker compose exec backend python bootstrap.py`): admin/admin no es una credencial web. La contraseña nueva se guarda como hash. **La cuenta permanece deshabilitada hasta completar la recuperación y el asistente.** No ejecutar el bootstrap todavía en una instalación definitiva. HTTPS y pruebas de seguridad pendientes. No se habilitan escrituras institucionales.

## A7–A8 — Recuperación privada
Migración 0003. En consola del servidor: `docker compose exec backend python recovery.py enroll --pdf /tmp/ppdd-recovery.pdf` después del bootstrap. Copiar mediante `docker compose cp backend:/tmp/ppdd-recovery.pdf ./ppdd-recovery.pdf`, custodiar fuera del servidor y eliminar la copia temporal. Nunca subir el PDF al repositorio. La regeneración exige contraseña vigente, invalida códigos anteriores y revoca sesiones. Recuperación con pregunta y código de un uso: `docker compose exec backend python recovery.py recover`. La pregunta no sirve como mecanismo único. Sin recuperación pública web. HTTPS y panel visual pendientes; no desplegar en red aún.

## A3/A10 — Administración institucional inicial
Panel visual con login, aviso de instalación por consola, edición de centro, creación y activación de cursos, alta de materias/idiomas y grupos ficticios. Todas las rutas institucionales requieren sesión de administrador. No hay todavía edición/borrado de grupos o materias, alta docente ni HTTPS. No usar fuera de entorno de desarrollo.

## A9 — Registro docente (backend inicial)
Migración 0004. Alta protegida, roles, activación por código aleatorio de un uso válido 24 horas, contraseña independiente Argon2id, reemisión previa a activación, deshabilitación y revocación de sesiones. No se integra IdEA. Pendientes: login docente, aplicación efectiva de roles a módulos, interfaz, SMTP opcional, pruebas positivas y HTTPS. No usar datos reales aún.

## A9 — Acceso docente
Migración 0005, login, sesiones de dos horas, revocación, protección de espacios por roles, pantalla de activación e identificación. Los espacios aún son marcadores sin operaciones funcionales. Limitación global de intentos provisional (riesgo de bloqueo colectivo); pendiente limitar por cuenta y origen, pruebas positivas, panel de altas, HTTPS y validación de seguridad.

## A9 — Panel administrativo docente
Alta por identificador y correo, selección de perfiles, listado, estado de activación, habilitación/deshabilitación, edición de permisos y regeneración de códigos pendientes. Código visible temporalmente, sin almacenamiento local en navegador. Entrega manual; SMTP y recuperación docente pendientes. No usar datos reales hasta HTTPS y validación integral.

## A11–A12 — HTTPS y pruebas positivas
Perfil opcional local: `docker compose -f compose.yml -f compose.https.yml up --build -d`. Requiere Compose compatible con !reset. Caddy usa CA interna, publica 8443 en localhost y retira el puerto HTTP directo del frontend. Importar únicamente el certificado raíz de la instalación autorizada en clientes de prueba; no compartir su clave privada. Acceder por https://localhost:8443. Para red institucional hace falta configurar nombre DNS, certificado de confianza y autorización del centro. CI añade pruebas positivas de login, alta, activación de un uso, aislamiento de roles y revocación por cambios y deshabilitación. Pendientes: verificación CI, protección por cuenta/origen, recuperación integral y revisión de seguridad. No producción.

## B1–B4 — Convocatorias iniciales
Migración 0006. API para crear, listar, editar y cancelar borradores propios de gestores. Catálogos de grupos del curso activo y materias activas. Fecha con zona horaria, duración 5–240 minutos, parte y título. Sin nombres de alumnado. No se permite abrir convocatorias hasta implementar modelo de prueba versionado, asignaciones de aplicadores, credenciales y sesiones. Interfaz pendiente. CI añade ciclo positivo de creación, edición y cancelación.

## B1–B3 — Interfaz de convocatorias
El gestor dispone de catálogo activo, formulario de alta/edición, listado propio y cancelación confirmada. La fecha se convierte desde la zona local del dispositivo a ISO y se muestra en hora peninsular. No se asignan todavía aplicadores ni modelos. Pendientes pruebas de interfaz en navegador, selección de modelo y credenciales.

## B5–B7 — Preparación de credenciales
Migración 0007. Asignación de aplicadores activos, acceso restringido por convocatoria, generación de hasta 33 credenciales aleatorias de 128 bits con hash SHA-256, PDF privado en memoria y control de reparto. Regeneración invalida claves anteriores y se bloquea mientras haya tarjetas marcadas como repartidas. Sin login de alumnado ni apertura de prueba todavía. Interfaz pendiente. No incluir PDFs de tarjetas en GitHub ni datos reales. 

## B5–B7 — Interfaz de preparación
Gestor: asignación de aplicadores, generación y descarga de PDF privado, confirmación de regeneración y reparto individual. Aplicador: consulta de convocatorias asignadas y reparto sin acceso a las contraseñas. No se guarda el PDF en navegador de forma persistente por la aplicación; el archivo descargado queda bajo custodia del docente. Pendientes: pruebas de navegador y aislamiento positivo de aplicadores, modelos versionados, apertura, vigilancia y sesiones de alumnado.

## B4/C1 — Modelos versionados iniciales
Migración 0008: catálogo de modelos y versiones JSONB; cuatro ejemplos originales de comprensión escrita o razonamiento, dos ítems de selección única por modelo (8 total). Estado technical_only: no son pruebas oficiales ni contenidos pedagógicamente validados. API protegida de catálogo, previsualización y asignación a borradores propios con materia compatible. La edición de convocatoria desvincula el modelo para evitar incompatibilidades. No hay rutas de edición de versiones existentes ni acceso de alumnado; pendientes editor, rúbricas, multimedia, interfaz y motor de sesiones. CI añade pruebas de selección y rechazo de modelos incompatibles.

## B4 — Selector visual de modelos
Selección filtrada por materia, versión, número de preguntas, previsualización de estímulo y opciones, soluciones ocultas por defecto con visualización docente explícita y vinculación persistente al borrador. Sin apertura de pruebas ni edición de modelos. Pendiente validación de CI y navegador.

## B8/C1 — Apertura y acceso ficticio
Migración 0009. Apertura manual autorizada con modelo, participantes y aplicador activo obligatorios. Cierre revoca sesiones. Login del alumnado por convocatoria, usuario y clave aleatoria de tarjeta; cookie independiente, una sesión por plaza, caducidad común desde apertura. No se sirve aún contenido al alumnado. La fecha programada es informativa y la apertura manual define el plazo. Pendientes: limitación de intentos/origen, navegador, comprobación técnica, respuestas, supervisión y cierre automático. No despliegue en producción.

## C1–C10 — Primer motor de examen de selección única
Migración 0010: respuestas y marcas de revisión persistentes, entrega definitiva, acceso de estudiante sin soluciones mediante lista explícita de campos. Interfaz de login, instrucciones básicas, estímulo, navegación, guardado confirmado, contador sincronizado inicialmente con servidor y entrega. Gestor y aplicador pueden abrir/cerrar desde interfaz. El tiempo expirado bloquea escrituras; falta cierre automático y consolidación de entregas por expiración. No hay cola offline, audio, otros tipos de ítem, ni comprobación técnica real. Pendientes CI, pruebas positivas de alumno, navegador y seguridad de producción.

## C11–C13 — Supervisión inicial
Migración 0011: actividad reciente por heartbeat, progreso sin soluciones, bloqueo que revoca sesión y desbloqueo que permite nuevo login, incidencias categorizadas sin texto libre, resolución y cierre manual con consolidación de participantes iniciados. Panel de aplicador con consulta periódica cada 5 s; heartbeat cada 10 s. No WebSocket aún. Pendientes: cierre automático, tests positivos alumno y supervisión, carga, pruebas navegador, comprobación técnica y recuperación offline. 

## C14 — Caducidad y recorrido integral
Worker de cierre cada 5 s, idempotente mediante bloqueo de filas PostgreSQL. Conserva respuestas, consolida participantes iniciados, distingue entrega voluntaria, cierre docente y tiempo agotado, revoca sesiones. CI amplía pruebas con credenciales extraídas del PDF real, reconexión, persistencia, bloqueo/desbloqueo, incidencias, entrega irreversible, ausencia de soluciones y expiración acelerada en BD desechable. Pendiente resultado CI; no constituye prueba de navegador, carga o auditoría. 

## C14.1 — Corrección de cookie de sesión
CI 48860490499 falló en el primer login positivo del alumnado: Starlette exige datetime con timezone.utc para serializar Expires en GMT; psycopg devuelve un objeto de zona distinto aunque su desplazamiento sea cero. Normalización explícita a timezone.utc antes de emitir la cookie. Se conserva la prueba positiva y se mejora el diagnóstico de errores HTTP no JSON sin imprimir secretos. Pendiente nueva CI.

## D1–D3 — Corrección automática inicial
Migración 0012: asignación de correctores, ejecución idempotente sobre convocatoria cerrada y versión vinculada, puntuación de selección única, omisiones diferenciadas de errores y ausencias sin nota. Ítems no soportados quedan pendientes sin puntuación. Persistencia por ítem y auditoría. API protegida para gestor propietario y corrector asignado; CI amplía pruebas de puntuación y aislamiento. Pendientes: interfaz, corrección manual, rúbricas, puntuación parcial real, consolidación y eliminación de datos individuales tras generar agregados. No usar para calificación oficial.

## D8–D9 — Escritorio de corrección
Interfaz de asignación de correctores activos, consulta de asignaciones existentes, escritorio de convocatorias cerradas, ejecución confirmada, filtros de resultados y detalle de puntuaciones por ítem. Gestor propietario y corrector asignado; permisos en servidor. Pendientes CI y navegador, rúbricas, manual y agregación con purga.

## D4.1 — Respuestas textuales
Migración 0013: respuesta corta/abierta de hasta 8000 caracteres, separación de respuesta textual y selección, recuperación, progreso y omisión diferenciada de pendiente manual. Interfaz con guardado explícito y bloqueo de navegación si hay texto sin guardar. No hay todavía modelos textuales publicados, rúbricas, corrección manual ni autoguardado textual. No introducir datos personales. Pendiente CI y prueba positiva de ítems textuales.

## D5–D6 — Biblioteca de rúbricas
Migración 0014: rúbricas por materia con propietario, versiones inmutables mediante API, edición optimista con versión esperada, criterios y niveles con descriptores y puntuación decimal creciente desde cero. Total máximo 100 puntos. Gestores consultan biblioteca, duplican y editan únicamente rúbricas propias. Editor visual e historial. Pendiente asociar versión a ítems, corrección manual, modelos de ejemplo y pruebas de navegador. CI amplía pruebas de creación, historial y conflicto de versión.

## D4.2 — Vinculación y corrección manual
API de creación de modelos originales de una pregunta abierta/corta vinculada a versión de rúbrica compatible con materia. Copia de rúbrica en versión de examen. Migración 0015: niveles seleccionados, puntuación parcial, autor, fecha y revisión optimista. API de detalle y corrección manual con cálculo de puntos en servidor; omisiones no se corrigen manualmente. Pendientes interfaz de autoría y corrección manual, prueba integral textual, códigos configurables y revisión pedagógica. No se incluyen modelos adicionales precargados.

## D4.3 — Interfaz de autoría y corrección manual
Gestor crea modelo de un ítem escrito y selecciona última versión disponible de rúbrica por materia. Corrector consulta texto, descriptores y selecciona niveles por participante o pregunta; puntuación provisional en interfaz, definitiva calculada en servidor. Recarga para conflictos de revisión, revisión manual identificada en resultados. Pendiente CI, prueba integral de respuesta escrita, navegación real, códigos configurables y autoría de múltiples ítems.

## D4.4 — Prueba integral de corrección manual
Amplía el flujo HTTPS con una segunda convocatoria escrita independiente: creación de rúbrica y modelo, incompatibilidad de materia, código duplicado, conservación de rúbrica al editarla, tarjetas reales, ausencia de soluciones en alumnado, persistencia textual, omisiones, ausencia, puntuación parcial decimal, límites, revisiones concurrentes, idempotencia, retirada de acceso. Pendiente ejecución CI; no sustituye pruebas de navegador ni evaluación pedagógica.

## D13–D14 — Banco de preguntas
Migración 0016: banco independiente de modelos, propiedad docente, versiones de contenido, clasificación local por materia, competencia, criterio, ámbito, dificultad, etiquetas y procedencia original. API protegida de creación, revisión, historial y búsqueda paginada. Validación de opciones y rúbricas, copia de rúbrica en versión escrita, conflicto de edición. Estado inicial borrador; flujo de revisión y editor visual pendientes. No se han importado preguntas oficiales ni añadido contenido permanente. CI integral anterior 48864077322 superada tras reejecución por incidencia Docker Hub; nueva CI pendiente.

## D15 — Editor visual del banco
Gestor crea preguntas originales reutilizables con selección única (2–8 opciones, solución y puntos) o respuesta textual con rúbrica versionada. Formulario de clasificación, etiquetas y procedencia, vista previa sin soluciones, filtros y paginación, edición propia como nueva versión, duplicación e historial. Los nuevos contenidos se guardan en borrador. Pendientes CI, navegador, revisión pedagógica, estímulos compartidos y constructor de pruebas. No se incluyen nuevas preguntas permanentes.

## D16.1 — Estímulos textuales compartidos
Migración 0017, API de biblioteca por materia, creación, historial y revisión por propietario. Preguntas pueden vincular una versión de estímulo compatible con materia; se conserva una copia textual y referencia relacional. Pendiente editor visual, pruebas integrales específicas, multimedia y revisión pedagógica. No se crean contenidos permanentes.

## D16.2–D16.4 — Editor y reutilización de estímulos
Interfaz de biblioteca con creación, edición, duplicación, lectura, historial, filtro y paginación. Selector de versiones de estímulo por materia en el banco; texto vinculado de solo lectura y copia histórica preservada. Pruebas API de creación, dos preguntas vinculadas a una versión, revisión posterior, conflicto y conservación del contenido. Pendientes CI y navegador, multimedia y constructor de pruebas. No se añaden contenidos permanentes.

## D17.1 — Infraestructura multimedia local
Migración 0018, almacenamiento binario PostgreSQL de recursos inmutables, catálogo docente, carga base64 con límite de 10 MiB, identificación y normalización de PNG/JPEG/WAV PCM, eliminación de metadatos de imágenes por recodificación, hash SHA-256, descripción y transcripción de audio obligatoria. Acceso solo gestor; límite específico Nginx de 14 MiB para carga. Pruebas API de WAV, rechazo y descarga. Pendientes CI, interfaz, vinculación a estímulos y acceso restringido de alumnado, MP3/OGG, cuotas globales, revisión de seguridad y pruebas de imagen. Sin audios permanentes ni generación IA.

## D17.2 — Política de escucha común a la prueba del centro
Configuración opcional e inmutable en exam_versions.content.listening: individual o colectiva, 1–5 reproducciones, lectura previa y pausas de 0–300 segundos, identificadores de audio local de la misma materia. Se valida en creación de modelos escritos; ninguna convocatoria puede sobrescribir la política de su versión. Todos los grupos que utilicen esa versión comparten la configuración. Pendiente interfaz del diseñador, constructor general, acceso multimedia del alumnado/aplicador, temporización y control efectivo de reproducciones, y mecanismo de campaña de centro para garantizar que todos los grupos seleccionen la misma versión. No equivale todavía a reproducción funcional.

## D17.3–D17.5 — Condiciones versionadas de evaluación
Primer perfil histórico Andalucía ESO 2025/2026, modos faithful/training, duración por defecto 60 minutos, validación de escucha colectiva en modo fiel y duración configurable en entrenamiento. Política temporal guardada en versiones nuevas, aplicada al vincular modelo a convocatoria; modelos antiguos conservan comportamiento anterior. Selector visual en actividad escrita, API de consulta de perfil y pruebas de ambos modos. Perfil inicial codificado, pendiente gestión editable de perfiles anuales, campañas obligatorias, aplicación de avisos y opciones visuales al alumnado, audio efectivo y separación estadística. CI anterior 48867207711 falló por 504 externo Docker Hub; nueva CI pendiente.

## D17.6 — Contador sincronizado y proyección
Alumno: temporizador MM:SS, progreso, avisos configurados en versión, sincronización en heartbeat y avance mediante performance.now (reloj monotónico del navegador). Supervisión: plazo y hora del servidor, contador de aula, vista proyectable y pantalla completa sin respuestas ni identificadores. Se corrige recuento de respuestas escritas en el alumno. No se reinicia al reconectar. Pendientes CI y validación visual, tratamiento de latencia y desconexiones prolongadas, ampliaciones autorizadas, avisos sonoros opcionales. No se promete guardado de texto sin guardar al expirar: únicamente respuestas ya persistidas. La CI precedente continúa pendiente.

## D17.7 — Campañas de centro (backend inicial)
Migración 0019, creación atómica de convocatorias por grupos seleccionados del curso activo, misma versión de modelo, duración y modo, fechas independientes. Listado y detalle para gestor propietario; bloqueo de edición genérica y sustitución del modelo en convocatorias de campaña. Se mantienen preparación, asignaciones y apertura por convocatoria. Pruebas API de permisos, duplicados, duración y bloqueo de cambios. Pendientes interfaz visual, selección masiva de todos los grupos objetivo, gestión de calendario y cancelaciones, pruebas multigrupo específicas y CI. No implica todavía aprobación institucional ni cierre de condiciones en todos los flujos futuros. CI anterior del contador interrumpida por HTTP 500 Docker Hub; CI de modos y duración superada.

## D17.7.2 — Escritorio de campañas
Creación visual por materia y modelo con política versionada, modo, duración y modalidad de escucha visibles, selección masiva o individual de grupos, horarios comunes o independientes, confirmación, listado y detalle. Convocatorias de campaña ocultan los controles de cambio de modelo y duración. CI 48868568767 superada; nueva CI y pruebas de navegador pendientes. No existe aún filtro de nivel en catálogo de grupos ni edición de horarios de campañas ya creadas.

## D17.8 — Interfaz multimedia y política de escucha
Biblioteca visual con importación PNG/JPEG/WAV PCM, límites de tamaño, descripción, procedencia, transcripción, filtros, paginación y vista previa docente con imagen/audio nativos. Selector de audio y condiciones de escucha en creación de actividad escrita, modo fiel colectivo y entrenamiento configurable. Selector inicial limitado a los primeros 100 recursos de materia; pendiente búsqueda/paginación específica de audios, MP3/OGG, asociación de imágenes, reproductores de pruebas, cuotas y validación de navegador. CI pendiente.

## D17.9 — Reproducción de audio autorizada
Endpoints de audio WAV para alumnado en modo individual (sesión activa, no entregada, recurso vinculado) y aplicador/gestor autorizado en modo colectivo (convocatoria abierta y plazo vigente). El alumnado colectivo recibe instrucciones sin identificadores de audio; no se envían transcripciones ni soluciones. Reproductores nativos con controles, lectura/pausas/repeticiones informativas: NO se impone aún el límite efectivo de reproducciones, ni se impide descargar audio autorizado o continuar escuchando bytes ya recibidos. Pendientes control de reproducción, pruebas específicas, MP3/OGG y validación de navegador. CI de campañas superada 48869124476; últimas CI pendientes.

## D17.10 — Autorizaciones persistentes de escucha
Migración 0020, registro de autorizaciones por convocatoria, audio y participante (posición cero para aula colectiva), validación bajo bloqueo de convocatoria, espera inicial desde apertura y pausa tras duración calculada del WAV, límite de reproducciones y plazo de examen. Reproductor solicita bytes por POST y consulta estado, sin controles nativos de avance. Una autorización consumida no equivale a escucha completa; errores de red o autoplay pueden consumirla y requieren futura recuperación auditada. Pausas y límites por audio, no secuencia global entre audios; no es DRM ni impide reproducir copias ya recibidas. Pendientes pruebas específicas, CI, accesibilidad, recuperación, eliminación de registros individuales al consolidar, MP3/OGG. CI anterior 48869674336 superada.

## D17.11 — Restitución auditada de escuchas
Migración 0021, una restitución por autorización consumida y por incidencia de audio abierta del mismo ámbito, posterior a la autorización. Solo gestor propietario/aplicador asignado, prueba abierta y plazo vigente. Se conserva registro original y pausa, se resuelve incidencia y se registra auditoría. Interfaz de supervisión para seleccionar incidencia y reproducción. Pruebas iniciales de permisos y espera; pendiente prueba positiva de restitución, CI y navegador. No equivale a certificar escucha física ni limita el número de incidencias legítimas que pueda registrar un aplicador; pendiente revisión de controles contra abuso y retención de datos ficticios.

## D17.12 — MP3 y OGG
Migración 0022, importación MP3/OGG con decodificación local FFmpeg acotada y recodificación a mono 24 kHz, MP3 96 kbps u OGG Vorbis. Sin metadatos de origen, duración máxima cinco minutos, límite de 10 MiB. Selección y reproducción autorizada de los tres formatos de audio. Decisión: normalizar formatos comprimidos preservando el formato de salida, no conservar originales bit a bit. FFmpeg instalado en imagen backend. Pendientes CI, pruebas específicas de formatos, rendimiento (duración comprimida se decodifica bajo bloqueo durante autorización; optimizar mediante metadato persistente), instalación nativa y revisión de seguridad. No se generan audios didácticos permanentes.

## D17.13 — Imágenes en modelos escritos
Selección visual de hasta diez imágenes de la misma materia, vista previa docente y referencias inmutables con texto alternativo en la versión del modelo. El alumnado recibe únicamente imágenes vinculadas, con endpoint protegido por sesión activa y no entregada. Pendiente CI, pruebas específicas de permisos, revisión de accesibilidad pedagógica, asociación individual por pregunta y constructor de unidades múltiples. Los modelos antiguos siguen funcionando sin imágenes.

## D17.14 — Tablas de datos editables
Editor visual de tablas rectangulares, título, encabezados, celdas, filas/columnas, orden de tablas y vista previa. Hasta cinco tablas por estímulo, 12 columnas y 40 filas por tabla. Validación backend y persistencia en versión JSON del modelo, sin migración. Renderizado semántico con caption y encabezados en vista docente y alumnado. Pendientes CI, pruebas específicas, importación CSV/TSV, asociación por pregunta y reutilización en biblioteca.

## D17.15 — Gráficos estadísticos básicos
Editor y renderizador SVG local de barras, líneas y sectores, hasta 5 gráficos por estímulo y 12 categorías por gráfico. Valores finitos, negativos en barras/líneas, validación de sectores, unidad, título, leyenda y tabla accesible. Snapshot en versión del modelo y allowlist alumnado. Sin dependencia externa ni migración. Pendientes CI y pruebas específicas, series múltiples, dispersión, climogramas, pirámides, importación de datos y revisión de adecuación de tabla accesible a la competencia evaluada.

## D17.16 — Recursos matemáticos básicos
Editor parametrizable de rectángulo, triángulo base/altura, círculo y prisma rectangular esquemático. Medidas, unidad, descripción accesible, SVG local; expresiones textuales, fracciones, potencias y raíces cuadradas con representación semántica. Hasta 10 figuras y 20 expresiones por estímulo; validación y snapshot JSON. No se evalúa código ni se interpretan fórmulas arbitrarias. Pendientes CI, pruebas específicas, revisión pedagógica de descripciones y esquemas, editor avanzado de fórmulas anidadas, figuras libres, coordenadas y asociación por pregunta. El generador de gráficos estaba aún en CI al comenzar.

## D17.17 — Cobertura multimedia integral
Se amplía CI con fixtures PNG, MP3 y OGG generados dentro del contenedor, importación/descarga, rechazo de recursos incompatibles y estructuras inválidas, snapshot de tablas/gráficos/geometría/expresiones, allowlist alumno, acceso a imagen antes y después de entrega, escucha colectiva con espera, autorización, restitución y nueva escucha. Manipulación temporal exclusivamente en base desechable CI. Pendiente ejecución de nueva CI, escucha individual positiva, pruebas de navegador y rendimiento. No se incluyen recursos didácticos permanentes.

## D18.1 — Composición de unidades (backend)
Nuevo endpoint POST /api/teacher/exam-models/composite. Construye un modelo inmutable a partir de versiones existentes de preguntas y estímulos de la misma materia, hasta 20 unidades y 100 preguntas. Conserva puntuaciones, rúbricas, soluciones y metadatos de clasificación en servidor; rechaza duplicados y estímulos incompatibles. Mantiene el motor de respuestas y corrección plano mediante IDs únicos. El payload alumno incluye unidades y textos por pregunta mediante allowlist. Pendiente interfaz del constructor y visualización de unidades en alumno/corrector; NO utilizar aún modelos compuestos en convocatorias reales de simulación. Pendiente incorporar multimedia por unidad, audio, versionado posterior, revisión editorial y pruebas específicas. CI multimedia aún en curso al iniciar este bloque.

## D18.2 — Navegación y contexto de unidades
Alumno: estímulo común y específico de pregunta, navegación por unidades con recuento y bloqueo de navegación si existe texto sin guardar. Vista docente y corrección manual incluyen contexto textual de unidad. Se corrige la aserción PNG de CI (firma binaria mediante bytes.fromhex, no literal escapado). Pendientes CI y pruebas de composición con varias unidades, visualización multimedia por unidad y constructor docente. No hay certificación de uso final.

## D18.3 — Constructor visual inicial
Gestor puede crear modelos compuestos, seleccionar materia, código, título, instrucciones y condiciones, añadir/reordenar unidades y preguntas, buscar banco paginado, seleccionar estímulo común y consultar recuento y puntuación. Persistencia mediante API composite. Pendientes CI, prueba de navegador, persistencia de borradores, revisión pedagógica, recursos multimedia por unidad y paginación de estímulos (primeros 100). La CI anterior seguía en ejecución al iniciar.

## D18.4 — Reorganización de preguntas
Traslado entre unidades conservando ID de versión, orden de las restantes y puntuación. Prevención de incompatibilidad del estímulo común; selector de destino accesible por teclado. Paginación de estímulos (50 por página) con conservación de selecciones previas. CI y prueba de navegador pendientes. Una unidad vacía impide guardar el modelo. Sin migración.

## D18.5.1 — Puntuación personalizada por pregunta
El constructor permite sobrescribir el máximo de cada pregunta (0,01–100 puntos, dos decimales) sin modificar el banco. Conserva la puntuación original y la efectiva en el snapshot. La corrección cerrada usa el máximo efectivo; la manual escala proporcionalmente los niveles de la rúbrica y redondea a cuatro decimales, conservando el estado según la rúbrica original. Vista corrector muestra máximo y provisional efectivos. Las puntuaciones siguen a la pregunta al trasladarla. Pendientes CI y pruebas específicas, pesos explícitos por unidad, escalas normalizadas y desglose analítico. Sin migración.

## D18.5.2 — Pesos por unidad
Ponderación opcional, todos los pesos positivos con hasta dos decimales y suma exacta 100. Snapshot de pesos y cálculo de aportaciones a partir de puntuaciones efectivas. Resultados brutos permanecen intactos; puntuación ponderada /100 solo al completar corrección. Desglose por unidad en corrector. Pendientes CI y pruebas específicas, escalas configurables y agregación institucional. Sin migración.

## D18.5.3 — Escalas internas normalizadas
Escala lineal opcional 0–10, 0–100, 0–500 o 0–1000, almacenada en versión compuesta. Se aplica a proporción bruta o ponderada según configuración, únicamente con corrección completa y denominador positivo. Se conserva puntuación bruta y ponderada, redondeo a cuatro decimales en backend y presentación a dos. Constructor y corrector muestran escala interna explícita, no oficial ni psicométrica. Pendientes CI y pruebas específicas de puntuaciones y escalas. Sin migración.

## D18.5.4 — Pruebas de puntuación compuesta
CI ampliada con creación de modelo de dos unidades, pesos 25/75, máximos personalizados 2/10, escala 500, validación de entradas inválidas, protección de soluciones, respuestas completas, omitidas y no realizadas, corrección manual proporcional y comprobaciones de puntuación bruta, ponderada y normalizada. Pendiente ejecución de nueva CI. No cubre todavía todas las escalas ni navegador. Sin migración.

## D18.6.1 — Selección múltiple
Migración 0023 con array de índices y exclusión de respuesta textual/simple. Banco con 3–8 opciones, al menos dos correctas y una incorrecta; corrección exacta o parcial max(0,aciertos−errores)/correctas. Snapshot en constructor; alumno selecciona, recupera y borra; supervisión cuenta respuestas y vista docente muestra soluciones. Pendientes CI y pruebas específicas, revisión pedagógica de penalización y navegador.

## D18.6.2 — Verdadero o falso
Tipo explícito true_false, opciones fijas Verdadero/Falso, solución binaria, editor y previsualización, alumno y corrección automática. Reutiliza almacenamiento de selección única, constructor y ponderaciones. Varias afirmaciones pueden agruparse como preguntas independientes bajo un estímulo común; no se incluye todavía una matriz de afirmaciones en una sola pregunta. CI y pruebas específicas pendientes. Sin migración.

## D18.6.3 — Emparejamiento textual
Correspondencias uno a uno de 2–8 elementos, orden independiente de columnas, solución por permutación, corrección exacta o proporcional. Reutiliza array choices de migración 0023 preservando orden y -1 para huecos; validación de índices únicos y omisión total. Editor docente y selectores alumno accesibles; snapshot y vista previa. Pendientes CI y pruebas específicas, imágenes, arrastre y revisión de usabilidad. Sin migración adicional.

## D18.6.4 — Ordenación de elementos
Tipo ordering de 2–8 textos distintos, solución como permutación, corrección exacta o proporcional por posición. Reutiliza choices con orden preservado y huecos -1, valida longitud e índices únicos, omisión total sin selección. Editor y selectores alumno; vista previa docente. Sin migración adicional. Pendientes CI y pruebas específicas, arrastre y revisión de usabilidad. El orden inicial lo fija el autor, no se aleatoriza.

## D18.6.5 — Completar huecos
Tipo cloze con 1–8 marcadores ___, hasta 8 alternativas de 200 caracteres por hueco. Editor docente, respuesta inline, guardado explícito, recuperación, corrección exacta o proporcional con NFC y recorte exterior; mayúsculas configurables, tildes significativas. Se almacena JSON en answer_text para este tipo, sin nueva migración; las soluciones no salen por API alumno. Pendientes CI y pruebas específicas, revisión de vista previa integral, validación de navegador.

## D18.6.6 — Respuesta numérica
Tipo numeric, solución Decimal y tolerancia absoluta no negativa, hasta doce decimales; acepta coma/punto decimal y signo, no separador de miles, notación científica ni fracciones. Reutiliza answer_text, validación servidor y corrección exacta/tolerante sin float. Editor docente, vista previa básica y alumno con guardado explícito. Solución y tolerancia solo en snapshot docente. Pendientes CI y pruebas específicas, revisión de formatos y unidades de medida. Sin migración.

## D18.6.7 — Arrastrar y soltar
Componente reutilizable SequenceInteraction en ordenación y emparejamiento: arrastre HTML5, selección táctil/teclado seguida de botón Colocar y desplegables. Reasignación intercambia elementos sin duplicados. Conserva respuesta y corrección existentes; no crea nuevo tipo persistente ni migración. Pendientes CI y pruebas de navegador, especialmente arrastre táctil nativo (la alternativa es pulsar y colocar).

## D18.6.8 — Selección sobre imágenes
Tipo hotspot de selección única, 2–8 zonas rectangulares relativas, sin solapamiento, etiquetas accesibles y descripción obligatoria. Imagen local de la misma materia, autorización por versión de examen, solución solo docente. Editor por coordenadas porcentuales y previsualización, alumno mediante botones superpuestos o alternativa textual. Sin migración. Pendientes CI y pruebas específicas, dibujo gráfico de zonas y revisión responsive.

## D18.6.9 — Completar tablas
Tipo table_fill con 2–8 columnas, 1–12 filas y 1–8 celdas de respuesta, texto fijo, alternativas textuales o resultado decimal con tolerancia. Editor estructurado, tabla semántica del alumno, guardado JSON existente, corrección exacta o por celda. Soluciones excluidas de API alumno. Sin migración. Pendientes CI, pruebas específicas y previsualización docente integral.

## D18.6.10.1 — Empaquetado y pruebas de puntuación
Corregida la omisión de numeric_answers.py del Dockerfile, causa de ModuleNotFoundError en CI 48876971837 y 48877253714. Se añade paso CI dentro de la imagen para comprobar importaciones, corrección de todos los tipos persistentes y formatos numéricos. Pendiente ejecución CI y pruebas de API/navegador.

## D18.6.10.2 — Integración de preguntas objetivas
Añadido escenario HTTPS con ocho tipos nuevos, banco, composición, convocatoria, respuestas inválidas, persistencia tras nuevo inicio de sesión, ausencia de claves, imagen autorizada, supervisión y corrección total/normalizada. Pendiente ejecución CI; no equivale a prueba de navegador.

## D18.6.10.3 — Previsualización de modalidades
CI 48878918369 satisfactoria: resuelto empaquetado numérico y comprobaciones de puntuación. Nuevo QuestionPreview común al banco y selector de modelo, controles interactivos para todas las modalidades y soluciones docentes opcionales. Corrige patrón de arrastre que buscaba una barra invertida literal. CI de integración 48879222949 todavía pendiente al iniciar este bloque. No se ha ejecutado navegador.

## D18.7.1 — Recursos visuales por unidad
CI integral objetiva 48879222949 superada. Unidades compuestas admiten imágenes locales de materia, tablas, gráficos, geometrías y expresiones con límites existentes. Snapshot y entrega al alumno, autorización de imágenes por examen y editor reutilizado. Pendientes CI y pruebas específicas. Audio por unidad queda separado por requerir ámbito de reproducción propio.

## D18.7.2 — Audio por unidad: servidor
Migración 0024 añade ámbito unit_id a reproducciones (vacío para modelos históricos). Política inmutable por unidad, restricción colectiva fiel, validación de medios de materia, rutas específicas individual/colectiva y contador por unidad; alumno visualiza reproductor correspondiente. Pendientes selector docente, panel colectivo, pruebas de aislamiento y temporización de lectura desde apertura global (no inicio de unidad). CI pendiente.

## D18.7.3 — Editor docente de escucha por unidad
Selector paginado de audios locales, orden, eliminación, muestra y transcripción docente, repeticiones, lectura, pausa y modalidad. Cambio al perfil fiel fuerza escucha colectiva; no permite guardar unidad de escucha vacía. Pendiente CI, panel colectivo y pruebas de navegador. La ordenación configura presentación, no obliga a reproducir en secuencia.

## D18.7.4 — Supervisión de audio por unidad
Panel del aplicador con lista de unidades auditivas y un reproductor colectivo activo, selección de unidad con aviso de interrupción, contadores y pausas del servidor, indicación de escucha individual y recuperación de incidencias con identificación del ámbito. La API de supervisión no entrega preguntas, transcripciones ni soluciones. Pendientes CI y pruebas específicas de aislamiento y navegador. Sin migración adicional.

## D18.7.6 — Exportación MP3 individual
Conversión local WAV/OGG a MP3, descarga directa de MP3 existente, rutas de biblioteca gestor y convocatoria para gestor propietario/aplicador asignado, limitadas a audios colectivos vinculados a versión incluso antes de apertura. Auditoría de descargas sin consumir escuchas. Enlace en editor y catálogo API de descargas. Pendiente panel de convocatoria, ZIP, registro manual externo, pruebas y revisión de estados permitidos. CI 48880879302 superada.

## D18.7.7 — ZIP de audios colectivos
Exportación por unidad o convocatoria en ZIP con nombres ASCII seguros, orden y carpetas numeradas; conversión local MP3, máximo 100 pistas y 100 MiB, auditoría y autorización existente. Panel de descargas en gestión y supervisión. No consume escuchas. Pendientes CI, acceso anticipado desde pantalla específica del aplicador y pruebas de autorización/ZIP. Sin migración.

## D18.7.8 — Paquete de aplicación externo
Opción application=true del ZIP autorizado: MP3 ordenados y PDF de instrucciones, pausas, lectura, casillas de escuchas e incidencias. No incluye respuestas, transcripciones, credenciales ni datos de alumnado. Registro de exportación; no sincroniza marcas impresas. Pendiente CI, validación de PDF y control manual de escucha externa. Sin migración.

## D18.7.9 — Escucha externa declarada
Migración 0025, inicio/finalización por aplicador autorizado, contador común, una escucha externa pendiente por convocatoria, bloqueo de nuevos inicios colectivos mientras esté pendiente, auditoría y finalización previa a restitución. No verifica el dispositivo físico. Pendientes CI y pruebas; la pausa se conserva desde autorización original, pendiente ajuste desde finalización real.

## D18.7.10 — Consolidación de pausas y auditoría
Espera compartida por convocatoria y posición, incluso entre audios/unidades; la finalización externa conserva el límite original y añade como mínimo la pausa desde el final declarado. Auditoría de autorizaciones internas. Pendientes CI y pruebas específicas. Lectura previa sigue referida a la apertura general.

## D18.7.11 — Pruebas multimedia integrales
Escenario HTTPS con dos unidades que comparten audio, exportación MP3/ZIP/PDF anticipada, control de roles, recursos visuales y ocultación de identificadores colectivos al alumno, escucha externa, bloqueo y pausa transversal, reproducción interna y restitución aislada por unidad. Pruebas registradas; CI pendiente. No prueba dispositivo físico ni navegador.

## D18.8.1 — Ensayo docente de examen completo
Vista navegable local desde selector de modelos, reloj orientativo, marcado para revisión, conservación de respuestas en memoria mientras se navega, recursos por unidad y muestras de audio docentes, finalización y reinicio sin convocatoria ni escrituras. No simula autorización real de escucha ni temporizador servidor. Pendientes CI y navegador. CI 48882997444 superada; integración multimedia pendiente.

## D18.8.2 — Experiencia de ensayo del alumnado
Comprobación local de teclado, tono y legibilidad, indicadores de respuesta por pregunta, progreso y resumen previo a entrega con retorno a cada actividad. Sin persistencia ni resultados reales. CI 48883319905 de integración multimedia superada; nueva CI pendiente. Comprobación técnica orientativa, no certificación física ni prueba de navegador.

## D18.8.3 — Entrenamiento del aplicador
Cinco casos ficticios autocorregidos sobre desconexión, audio, bloqueo, reproducción externa y cierre temporal. Explicaciones y resultado local, accesible desde selector de modelos. Sin escrituras ni datos reales. Pendiente CI, acceso directo desde espacio del aplicador y laboratorio operativo de supervisión.

## D18.8.4 — Entrenamiento del corrector
Cuatro casos originales de Lengua, Matemáticas, Inglés y Francés. Aplicación de rúbricas por criterio, comparación con referencia ilustrativa, retroalimentación y coincidencia de niveles. Estado local sin escrituras. Acceso desde selector de modelos; pendiente acceso directo desde espacio corrector, casos editables y CI/navegador. CI 48883767116 superada.

## D18.9.1 — Borradores persistentes del constructor
Migración 0026 y API privada por gestor, guardado de documentos incompletos hasta 512 KiB, cuota 100, revisiones optimistas, recuperación y borrado. Finalización transaccional mediante validación CompositeModel y snapshot inmutable de versión inicial; no cambia convocatorias ni implica aprobación pedagógica. Pendientes CI, pruebas específicas, interfaz/autoguardado y creación de versiones sucesivas de un modelo existente. CI 48884179599 superada.

## D18.9.2 — Autoguardado del constructor
Activación explícita mediante creación de borrador, guardado manual y automático tras 1,5 s, revisión optimista, estado de guardado, aviso de salida y bloqueo ante errores para evitar sobrescritura. Materia fija mientras se edita. Pendientes recuperación desde listado, finalización por API de borrador, pruebas de navegador y CI. La copia independiente requiere confirmación y guardado manual.

## D18.9.3 — Recuperación de borradores
Listado privado con fecha, materia y revisión; restauración de estructura, identificadores de versiones, audios, recursos, pesos y puntuaciones; eliminación con revisión y confirmación, excepto borrador activo. Recuperación desde servidor y aviso de descarte. Pendiente hidratación de metadatos de versiones fuera de la página del banco, normalización estable del snapshot y pruebas. CI 48885175078 superada.

## D18.9.4 — Versiones sucesivas
API de creación de versiones compuestas sucesivas con bloqueo por modelo y comprobación de versión esperada, historial de versiones y auditoría. Banco compartido entre gestores; materia, código y título fijos, copia para cambiarlos. Solo inserta snapshots nuevos; conserva versiones y convocatorias previas. Pendientes interfaz de edición, duplicación, pruebas específicas y CI.

## D18.9.5 — Historial visual y duplicación
Constructor con listado de versiones, apertura de modelos compuestos, edición sucesiva desde la última versión y duplicación histórica con código independiente. Conserva referencias, recursos, pesos y puntuaciones. Autoguardado desactivado durante edición sucesiva hasta incorporar destino persistente. Pendientes hidratación de metadatos, pruebas y CI.

## D18.9.6 — Pruebas de borradores y versiones
Escenario HTTPS para documentos incompletos, recuperación, roles, revisiones obsoletas, finalización validada, versiones sucesivas, historial, copia independiente y eliminación sin alterar snapshots. CI 48885602653 y 48885776640 superadas. Nueva CI pendiente; no sustituye pruebas de navegador ni concurrencia paralela real.

## D18.10.1 — Motor de revisión pedagógica de preguntas
Migración 0027, historial por versión y transiciones transaccionales con estado esperado. Autor solicita revisión; otro gestor valida o devuelve con justificación; autor archiva borrador o validada con motivo. No cambia contenido ni snapshots previos. La validación no equivale a aprobación oficial. Pendientes asignación de revisores, listas de control, interfaz, pruebas y revisión de modelos. CI 48886098303 superada.

## D18.10.2 — Interfaz de revisión pedagógica
Panel por versión en el banco de preguntas, estado e historial, solicitud por autor, validación/devolución independiente y archivo con justificación. Confirmaciones y actualización del listado. CI 48886309241 superada. Pendiente CI nueva, asignación de revisores, listas de control y pruebas de navegador.

## D18.10.3 — Asignación de revisores
Migración 0028, asignación/reasignación por autor de versión en revisión a otro gestor activo y activado; control optimista, auditoría, restricción de decisiones al asignado cuando existe y cola personal filtrable por materia. Panel de asignación en QuestionReview. Pendiente interfaz de cola, pruebas específicas y CI; las revisiones no asignadas permanecen abiertas a otros gestores. CI 48886508952 superada.

## D18.10.4 — Bandeja personal de revisión
Cola de asignaciones por materia, consulta de la versión exacta (incluidas históricas), clasificación curricular, procedencia, previsualización con soluciones y rúbrica, decisión y observaciones mediante panel existente, actualización de cola. Rúbrica mostrada como JSON provisional; pendientes presentación visual, listas de control, comentarios estructurados y CI. CI 48886830606 superada.

## D18.10.5 — Lista de comprobación pedagógica
Migración 0029: checklist JSONB en cada decisión. Doce dimensiones, validación requiere todas conformes o no aplicables solo para rúbrica/media; el servidor exige rúbrica en abiertas y media en hotspot. Devolución admite comprobaciones parciales. Formulario e historial por versión. No equivale a evaluación oficial. Pendiente CI, pruebas específicas y validación multimedia ampliada. CI 48887181480 superada.

## D18.10.6 — Revisión lingüística y multimedia
Migración 0030, evaluación humana independiente por recurso inmutable, once comprobaciones de audio y seis de imagen, historial, bloqueo optimista y justificación. Panel en biblioteca multimedia junto a reproducción y transcripción. No genera audios ni certifica automáticamente el idioma; pendiente CI, pruebas y exigencia de recursos validados para publicación interna. CI 48887437907 superada.

## D18.10.7a — Publicación interna por versión
Migración 0031 y API de diagnóstico y decisiones auditadas. Requiere validación vigente de preguntas del banco y medios asociados para aprobar/publicar; decisión independiente del solicitante. No modifica snapshots ni convocatorias. Pendientes interfaz, filtro de catálogo publicado, comprobación de autoría del modelo (distinción solicitante/autor), bloqueo coordinado de cambios en dependencias y pruebas específicas. Los modelos técnicos permanecen disponibles para ensayos.

## Requisito transversal — Fidelidad adaptable
La versión 1.0 exige fidelidad visual, funcional, metodológica y procedimental documentada, con perfiles versionados por curso y configuración separada del motor. Véase ADAPTIVE_PROFILES.md. Nueva fase D18.12–D18.19 antes del cierre del constructor. No implica implementación ni verificación oficial.

## D18.10.7b — Interfaz de publicación interna
Panel de diagnóstico, decisiones justificadas e historial por versión. Catálogo con estado y filtro de publicados, conservando modelos técnicos para ensayos. Pendientes CI y pruebas específicas, control efectivo de vigencia de dependencias en catálogo/vinculación, autoría y acceso desde gestión independiente de convocatorias.

## D18.10.8 — Pruebas de revisión y publicación
Escenario HTTPS con segundo gestor ficticio, asignación, cola, prohibición de autovalidación, checklist incompleto/desfavorable, revisión multimedia independiente, conflictos de decisión, publicación, filtro y archivo sin alterar el snapshot, bloqueo de aprobación con preguntas pendientes. CI 48889712126 superada. Nuevas pruebas pendientes; no sustituyen revisión humana de contenidos, pruebas de navegador ni validación de concurrencia paralela.

## D18.11.1 — Motor opcional de IA
Adaptador Ollama controlado por configuración del servidor, desactivado por defecto, lista explícita de modelos, comprobación de conectividad reservada a gestores, JSON estructurado, límites de entrada/salida, tiempo de espera de socket y exclusión de solicitudes simultáneas por proceso. Sin URL introducida por el navegador, redirecciones ni proxy ambiental. No hay aún endpoint de generación de preguntas ni persistencia automática. Pendientes configuración Docker Compose, interfaz, validación de esquema de contenidos, pruebas de proveedor simulado y Ollama real. No se envían datos de alumnado. Proveedores externos no implementados.

## D18.11.2 — Configuración e interfaz Ollama
Overlay Compose opcional, variables de despliegue, guía de configuración segura y panel docente de conectividad y modelos autorizados. No modifica la configuración desde navegador ni genera preguntas todavía. Pendientes CI, prueba real con Ollama y conexión con generación de contenidos.

## D18.11.3 — Plantillas por materia y perfil
Migración 0032, plantillas iniciales LEN/MAT/ENG/FRA y alternativa genérica, API de consulta, historial y revisión optimista por gestor. Perfil inicial 2025/26, sin afirmar alineación oficial verificada. Instrucciones comunes de seguridad separadas. Pendientes interfaz de edición, generación efectiva, pruebas y perfiles dinámicos. CI 48890773815 superada.

## D18.11.4a — Generación individual de preguntas
Endpoint de generación con siete tipos autocontenidos, plantilla versionada y contexto por materia, validación Pydantic del contenido, rechazo de referencias inventadas, clasificación solicitada por docente y persistencia exclusivamente como borrador con procedencia IA y auditoría. Recomprueba permisos y versión de plantilla tras inferencia. Pendiente interfaz, pruebas de proveedor simulado y real, conservación de procedencia en revisiones sucesivas y comprobaciones de originalidad pedagógicas. CI 48890983272 superada.

## D18.11.4b — Generador visual de preguntas
Formulario por materia, modelo autorizado, siete tipos, dificultad, contexto y clasificación; consulta y edición versionada de plantilla compartida, generación explícita y vista de borrador con soluciones. Pendientes CI, pruebas reales de Ollama, edición posterior con procedencia conservada y perfiles dinámicos. CI 48891218920 superada.

## D18.11.5a — Generación de unidades competenciales
API para estímulo común y 2–5 preguntas autocontenidas de tipos elegidos, validación de estructura, rechazo de duplicados exactos y estímulos incompatibles, persistencia transaccional y procedencia IA. Pendientes interfaz y pruebas reales/simuladas; no garantiza coherencia semántica ni calidad pedagógica. El contrato inicial reutiliza GenerateQuestion y requiere también el campo kind, aunque kinds determina los tipos de la unidad.

## D18.11.5b — Constructor visual de unidades IA
Formulario unificado de pregunta/unidad, selección ordenada de 2–5 tipos, generación explícita, previsualización de estímulo común y todas las actividades con soluciones, identificación de borradores y actualización del banco. No crea ni publica modelos automáticamente. Pendientes CI, navegador, inferencia real y traslado directo al constructor de exámenes.

## D18.11.6a — Generación de actividades escritas y rúbricas
API de respuesta corta/abierta con respuesta de referencia y rúbrica analítica validada (1–6 criterios, 2–5 niveles), creación transaccional de rúbrica versionada y pregunta borrador, procedencia IA y auditoría. Pendientes interfaz, conservación de referencia y procedencia al editar, comprobación explícita de no filtración de respuestas y pruebas de inferencia. No realiza corrección automática por IA. CI 48892157611 superada.

## D18.11.6b — Interfaz de actividades escritas IA
Generación individual de respuesta corta y abierta, presentación docente de respuesta de referencia y rúbrica analítica en tablas con puntuación máxima. Las unidades mixtas siguen limitadas a tipos objetivos. Edición posterior mediante bibliotecas existentes y vinculación explícita de nueva versión de rúbrica. Pendientes CI, navegador, conservación de procedencia y referencia al revisar, y pruebas de no filtración. CI 48892344391 superada.

## D18.11.7a — Guiones de comprensión oral
Migración 0033 y generación de guiones privados como borradores, diálogos/narraciones/avisos, 1–4 locutores, duración objetivo 20–180 segundos, texto separado de dirección y ambiente, transcripción y procedencia. No sintetiza audio ni verifica duración real. Pendientes interfaz, edición, exportación, CI y pruebas de inferencia.

## D18.11.7b — Interfaz de guiones
Formulario y biblioteca personal de guiones en recursos multimedia, exportación TXT/JSON con turnos y ambiente. Pendientes edición versionada, síntesis externa, CI y navegador.

## D18.11.8a — Planificación persistente de lotes IA
Migración 0034, creación de planes privados de 1–50 actividades, validación de materia/modelo/plantilla comunes, rechazo de entradas idénticas, consulta de progreso y detalle por actividad. La creación del plan no ejecuta inferencia. Pendientes ejecución individual recuperable y transaccional, deduplicación del contenido, interfaz y pruebas. No se generan preguntas automáticamente al crear lotes.

## D18.11.8b — Ejecución recuperable de actividades de lote
Ejecución explícita por actividad, bloqueo asesor PostgreSQL por intento durante inferencia, máximo cinco intentos, recuperación de estado running tras interrupción, persistencia atómica de pregunta y resultado, repetición idempotente de actividad completada, rechazo de enunciado idéntico normalizado dentro de materia. No hay trabajador en segundo plano ni deduplicación semántica. Pendientes interfaz y pruebas de recuperación, concurrencia y proveedor real.

## D18.11.8c — Gestor visual de lotes
Planificación por temas, selección común de materia, tipo, dificultad y modelo, lista de lotes privados, progreso y ejecución secuencial explícita, detención entre solicitudes y recuperación individual. No ejecuta en segundo plano. Pendientes CI y pruebas de navegador e inferencia real; clasificación individual avanzada disponible en API pero no en este formulario inicial.

## D18.11.9a — Procedencia en revisiones
Conservación de metadatos de generación y enlace a versión precedente al revisar preguntas, estímulos y rúbricas. La respuesta escrita anterior se conserva marcada como pendiente de revisión, no como solución vigente. Pendientes editor explícito de referencia, presentación docente, revisión de filtración a alumnado y pruebas de regresión. Las versiones históricas permanecen intactas.

## D18.11.9b — Referencia escrita y trazabilidad visual
Editor docente muestra modelo, plantilla y perfil, y permite introducir una referencia revisada en una nueva versión escrita. Se mantiene la referencia anterior pendiente si no se introduce otra. Pendientes revisión de copias, protección de respuestas y pruebas de regresión.

## D18.11.10a — Pruebas deterministas del proveedor IA
Pruebas integradas en CI sin red ni modelos reales: desactivación, lista de modelos, URL con credenciales rechazada, límites de entrada, exclusión simultánea, JSON inválido, validación de preguntas, unidades, rúbricas y planes de lote. Pendientes pruebas transaccionales y de autorización de endpoints, recuperación y no filtración de soluciones, además de inferencia real y navegador. No equivale al cierre integral del módulo.

## D18.11.10b — Pruebas de persistencia IA
CI incorpora comprobaciones HTTPS de permisos y desactivación, y prueba PostgreSQL con inferencia simulada: lote privado, ejecución idempotente, rechazo de duplicados, recuperación de intento interrumpido, persistencia de borradores y procedencia entre versiones. Las llamadas directas a funciones prueban transacciones, no sustituyen pruebas HTTP completas. Pendientes CI, protección específica de referencias escritas en examen, generación real, navegador y copia de procedencia.

## D18.11.10c — Referencias privadas en modelos compuestos
Conservación de referencia vigente y procedencia en instantánea docente del examen compuesto; no se copia referencia anterior obsoleta. Prueba HTTPS con referencia centinela en versión escrita y examen real de alumnado: ausencia de referencia y metadatos privados en respuesta pública, denegación de rutas docentes. Pendiente resultado CI y revisión de exposición en otros canales, interfaz de corrección y Ollama real. CI 48894551918 superada.

## D18.12.1 — Inventario de evidencias oficiales
Registro de fuentes públicas 2025/26 en PED_EVIDENCE_REGISTER.md. No se certifica fidelidad visual ni se han inspeccionado manuales completos.
