# Importación de pruebas completas (esquema 1)

En Gestión → Constructor de exámenes → Importar prueba completa, seleccione un archivo JSON, revise el resumen, confirme los derechos de uso e importe como borrador. Después abra el borrador y revise sus preguntas y rúbricas. No se publica automáticamente.

## Ejemplos originales sintéticos

- [Lengua](../examples/portable-exams/len.json)
- [Matemáticas](../examples/portable-exams/mat.json)
- [Inglés](../examples/portable-exams/eng.json)
- [Francés](../examples/portable-exams/fra.json)

Cada ejemplo contiene dos preguntas y una rúbrica; no constituye una prueba oficial ni un examen completo de duración ordinaria. Los códigos de materia deben existir y estar activos en la instalación.

## Contrato de intercambio

Objeto raíz: schema_version=1, code (3–40 caracteres, mayúsculas, dígitos, guion o guion bajo), title, instructions, duration_minutes (5–240), mode (training o faithful; este último solo 30 o 60 minutos), result_scale (10, 100, 500, 1000 o null), package y units.

package usa el formato de preguntas enlazadas: schema_version=2 (sin imágenes, máximo 1 MiB) o 3 (con imágenes, máximo 16 MiB), subject_code, rights_confirmed=true, questions, stimuli, rubrics, images. Cada entrada de questions contiene question y, cuando proceda, stimulus_key, rubric_key, image_key u option_image_keys. No emplee identificadores de la base de datos. Cada dependencia declarada debe estar referenciada y los recursos gráficos necesitan SHA-256, base64, descripción accesible y procedencia.

Cada unidad tiene title y question_positions (índices desde cero). Cada pregunta aparece exactamente una vez. Máximo 100 preguntas y 20 unidades. Opcionalmente: stimulus_key (declarado y enlazado desde preguntas), weight (todos los pesos suman 100), tables, charts, geometries, expressions. Las unidades admiten grouped_rubrics con title, question_positions, rubric y competency_only. La raíz admite audio con objetos PortableAudio; cada unidad listening contiene mode, repetitions, reading_seconds, pause_seconds y audio_positions. Las posiciones son índices desde cero.

Las preguntas de selección única usan correct_index desde cero; las numéricas usan numeric_value y numeric_tolerance; las abiertas requieren rubric_key. Consulte el modelo Question de backend/bank.py para otras tipologías. Los niveles de una rúbrica empiezan en cero y aumentan estrictamente; su máximo total no supera 100.

## Instrucción para una IA generadora

Utiliza uno de los JSON de ejemplo como contrato de estructura. Genera exclusivamente un objeto JSON válido, sin bloques Markdown, sin identificadores locales y sin referencias inventadas a normativa. Crea preguntas originales, soluciones verificables y rúbricas con descriptores concretos. Identifica la clasificación curricular estimada mediante mapping_basis=teacher_estimate; no afirmes equivalencia oficial. Asigna cada pregunta a una única unidad mediante posiciones desde cero. El código de prueba debe ser nuevo. No incluyas datos personales ni materiales de terceros sin autorización. Devuelve el archivo para revisión docente.

## Límites de esta entrega

Los ejemplos requieren validación contra el servidor antes de considerarse aceptados. La confirmación de derechos no acredita por sí sola una licencia. Word, Excel y ZIP cuentan con importadores implementados; su aceptación integral sigue pendiente. Los documentos tabulares deben seguir las plantillas suministradas, no son conversores de documentos arbitrarios. No reintente una importación cuyo resultado de red sea incierto sin consultar los borradores.

## Formato tabular Excel y Word (implementado, pendiente de aceptación)

Libro con hojas `Prueba`, `Unidades`, `Preguntas`, `Opciones`, `Rubricas` y `Niveles`. Las referencias entre hojas son claves textuales únicas, nunca identificadores locales. Prueba: código, materia, título, instrucciones, duración, modalidad y escala. Unidades: clave, orden, título, estímulo y peso. Preguntas: clave, unidad, orden, tipo, título, enunciado, puntos, respuesta numérica, tolerancia, rúbrica, competencia, criterio, saber y dificultad. Opciones: pregunta, posición, texto, indicador de solución. Rubricas: clave, título, competencia. Niveles: rúbrica, criterio, orden, etiqueta, descriptor y puntos. Primera versión: selección única/múltiple, verdadero/falso, numérica y abierta con rúbrica; las demás tipologías y multimedia permanecen en JSON/ZIP hasta disponer de una representación tabular inequívoca. Rechazar fórmulas, macros, vínculos externos, claves repetidas, referencias inexistentes y hojas desconocidas. Los importadores convierten a PortableExam y reutilizan su validación e importación transaccional. No publicar automáticamente.

## Auditoría F4.12.9a — 2026-12-13

- La interfaz ExamPackageImport ofrece JSON, ZIP, XLSX y DOCX, selección de archivo, confirmación de derechos y apertura del borrador creado. Límites de interfaz: JSON 17 MiB, ZIP 12 MiB, XLSX/DOCX 2 MiB. No equivale a validación integral previa del servidor.
- JSON muestra un resumen local; los binarios muestran nombre y tamaño. Falta prevalidación completa sin escritura para todos los formatos.
- Excel y Word se generan desde seis tablas de autoría. Word requiere seis tablas identificadas y excluye imágenes, campos, objetos y celdas combinadas; no interpreta un examen libre o escaneado. Se conserva el formato estructurado para evitar conversiones ambiguas.
- Los endpoints de importación se reservan al gestor docente. El administrador técnico no adquiere automáticamente derechos de autoría. El banco ya dispone de importación/exportación de paquetes simples y enlazados.
- Pendientes de consolidación: prevalidación servidor sin persistencia, mensajes de error accionables sin revelar datos privados, exportación completa portable con dependencias, CSV de estructura académica y pruebas de regresión de formatos. Mantener revisión de licencias, límites de archivos y prohibición de publicación automática.
- Los ZIP de recursos liberados de terceros no se presumen compatibles con el contrato ZIP propio. Requieren conversión/revisión y autorización de uso.

## Exportación portable JSON y ZIP

El endpoint de gestión GET /api/teacher/exam-drafts/{did}/export-package exige expected_revision y admite format=json (predeterminado) o format=zip. Solo exporta borradores propios con preguntas originales validadas y recursos cuya procedencia y revisión cumplen las restricciones existentes. El ZIP contiene exam.json y recursos en media/resource-N.ext; los metadatos conservan SHA-256 y sustituyen data_base64 por file. No se incluyen datos de participantes ni resultados. Límites: 70 recursos, manifiesto de 2 MiB, total descomprimido y archivo de 12 MiB. El JSON admite hasta 17 MiB; ambos mantienen el límite multimedia normalizado de 10 MiB. Las imágenes de unidad se declaran en unit_images y se enlazan mediante image_keys; points_override usa posiciones globales de pregunta desde cero. show_timer, show_progress y warning_minutes conservan preferencias independientes. Los perfiles institucionales versionados siguen bloqueados. Los campos nuevos son opcionales para leer paquetes antiguos; versiones antiguas del servidor pueden rechazar paquetes nuevos. El diseñador ya permite descargar ambos formatos desde una revisión guardada. Las pruebas de serialización JSON/ZIP están incorporadas y han superado CI; quedan pruebas de ida y vuelta por HTTP con todos los recursos.

## F4.12.9j — Registro de aceptación provisional (2026-12-13)

Evidencia verificable: CI 49112533219 y 49112537900, revisión 408ac21, completados con éxito; instalación limpia 49112533230, revisión de secretos 49112533176 y distribución 49112537894, satisfactorias. Recuperación de base de datos 49112254430 completada sin fallos de pasos. Estas evidencias corresponden a revisiones concretas, no certifican automáticamente cambios posteriores.

| Alcance | Estado |
| --- | --- |
| Compilación, Chromium, HTTPS, roles, persistencia IA y recursos privados | CI superado en 408ac21 |
| Serialización JSON/ZIP y referencias multimedia | CI superado en 408ac21 |
| Prevalidación JSON sin escrituras e importación con preferencias | Flujo HTTPS superado en 408ac21 |
| CSV de grupos: permisos, vista previa, creación y duplicados | Flujo HTTPS superado en 408ac21 |
| Cuota común de borradores | Implementada en 27ca5b0; CI pendiente al registrar |
| Concurrencia de última plaza e importaciones con cuota agotada | Pruebas añadidas en 5fb00fd; CI pendiente al registrar |
| Exportación e importación inversa HTTP con todos los medios, validación visual y archivos hostiles | Pendiente de evidencia específica |

La prevalidación del servidor está disponible para JSON, ZIP, XLSX y DOCX, y la interfaz exige resultado favorable y confirmación de derechos antes de importar. No es una certificación de composición definitiva ni una acreditación de licencia. La administración dispone de importación CSV de grupos por curso (200 registros y 64 KiB), plantillas CSV/XLSX y exportación de estructura; Excel se convierte a CSV UTF-8 antes de importar. No se incluyen datos del alumnado.

No se concede aceptación definitiva de F4.12.9 ni autorización de publicación 1.0.0 hasta verificar la cuota, las pruebas pendientes y la revisión final. Los ZIP de la Junta no se consideran automáticamente paquetes portables propios; los documentos Word libres o escaneados no se convierten automáticamente. Los perfiles institucionales versionados siguen excluidos de la exportación. La idempotencia de importaciones y la comprobación de concurrencia de otros procedimientos quedan pendientes.

## Colección inicial de Matemáticas de 2.º de ESO

Desde Acceso docente → Mis perfiles → Gestor → La Campiña en cifras, pulse «Crear borrador y cargar banco» una vez por instalación. El gestor que realiza la carga conserva el borrador privado en Constructor de exámenes → Mis borradores. Los recursos se incorporan al banco compartido. Eliminar el borrador no reinstala ni elimina los recursos.

Se proponen 60 minutos y cinco unidades de cuatro actividades con datos ficticios. Cada unidad suma cinco puntos, uno de elección, dos de cálculo y dos de justificación. Las preguntas abiertas requieren corrección docente. Los cinco estímulos, cinco gráficos y cinco rúbricas se conservan por separado. La colección generada con IA queda pendiente de revisión de soluciones, accesibilidad y correspondencia curricular. No publica un modelo ni abre una convocatoria.

Referencias para la revisión docente

- [Decreto 102/2023 de Andalucía](https://www.juntadeandalucia.es/boja/2023/90/3).
- [Orden de 30 de mayo de 2023, anexo II de ESO](https://www.juntadeandalucia.es/boja/2023/104/36).
- [Evaluación de diagnóstico de la Junta de Andalucía](https://www.juntadeandalucia.es/educacion/portales/es/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico).

La elección de 20 preguntas, su peso y duración son decisiones de diseño del simulacro. El paquete del servidor contiene soluciones y debe permanecer en el entorno docente.

## Gestor y creación guiada · revisión 0062

El selector del banco de simulacros ofrece cinco borradores originales de 2.º de ESO. Cada modelo se instala de forma independiente una vez por centro. La duración de 60 minutos y el reparto de ítems son propuestas de entrenamiento. Antes de usarlos hay que revisar las transcripciones privadas, el ritmo de la voz sintética, las soluciones, la accesibilidad y la vinculación local al currículo.

| Modelo | Unidades | Automáticas | Con rúbrica |
|---|---:|---:|---:|
| La Campiña en cifras | 5 | 15 | 5 |
| Un día en la costa | 5 | 15 | 5 |
| Voces del barrio | 4 | 16 | 4 |
| Around town | 4 | 16 | 4 |
| La vie du quartier | 4 | 16 | 4 |

Cada examen lingüístico incorpora una escucha individual con dos reproducciones y tres lecturas. El audio se sintetizó con eSpeak NG a partir de guiones originales. Los emparejamientos y las secuencias requieren la solución completa. Las rúbricas abiertas admiten 0, 1 o 2 puntos.

En Gestor → Creación guiada, indique materia, título, duración, diseño y estímulo común. Añada actividades de elección única o de respuesta abierta. Revise las opciones o edite los descriptores de la rúbrica. La selección de un criterio rellena la competencia específica y se mantiene con la pregunta. La lista ofrece ejemplos abreviados del anexo II de la Orden de 30 de mayo de 2023. No cubre todos los criterios ni sustituye la matriz del marco de diagnóstico. El banco permite completar los saberes y procesos. Consulte también el [Real Decreto 217/2022](https://www.boe.es/buscar/act.php?id=BOE-A-2022-4975).

El último paso guarda el conjunto como borrador. Antes de ese paso los cambios solo existen en pantalla. Para añadir más unidades, usar otros formatos o incluir audios, abra el borrador en el constructor. Al vincular una versión a una convocatoria individual se aplica su plantilla si se ha definido. Revísela antes de abrir la convocatoria. Los modelos sin preferencia conservan la plantilla de la convocatoria.

## Desde la preparación hasta la corrección · revisión 0063

1. En Gestor → Creación guiada puede empezar con la visita al museo o redactar una situación propia. Añada preguntas de elección o de respuesta abierta. Revise la solución o los tres niveles de la rúbrica. La guía ofrece una selección abreviada para 2.º de ESO. Añadir un código vincula su competencia según la numeración introducida. Contraste cada asociación con el anexo aplicable antes de validar.
2. Espere a ver «Guardado en el servidor» antes de cerrar. Cada gestor dispone de una guía en curso. Si aparece un conflicto entre pestañas, copie los cambios pendientes antes de recargar. El último elemento quitado se puede reponer dentro de la guía. La papelera del escritorio permite recuperar los últimos 30 borradores eliminados por el usuario como copias independientes.
3. En Generar desde el banco, elija materia y nivel. Puede filtrar por criterio y marcar favoritas. La propuesta evita enunciados idénticos tras normalizar espacios y mayúsculas. Se consultan hasta 2000 preguntas recientes y se recuperan unidades de los borradores propios. Las unidades con ponderaciones especiales, rúbricas conjuntas o recursos importados sin contexto precisan revisión en el constructor.
4. Los modelos A, B y C rotan las unidades o, si hay una sola, sus preguntas. Comparten contenido y soluciones. Compruebe la secuencia, los estímulos, los tiempos y la vista del alumnado antes de publicar cada versión.
5. En Programar simulacro → Convocar un modelo active Asignar responsables ahora y elija una versión publicada, grupos del curso activo, fecha, diseño y responsables. Cada convocatoria se crea en borrador. El horario no abre automáticamente el acceso. Prepare las tarjetas y los tiempos desde Convocatorias.
6. Durante la aplicación, salga del modo aula con Escape o el botón de salida. Para mostrar un reloj al alumnado use la proyección específica. Reserve la supervisión para el personal responsable.
7. Revise las respuestas abiertas con la rúbrica. En el área de evaluación use Ctrl+Intro para guardar y avanzar. En Informes compruebe el seguimiento de las medidas de mejora. La asistencia de Ollama es opcional y requiere configuración y validación aparte.
