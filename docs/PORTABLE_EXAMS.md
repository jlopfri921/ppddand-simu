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

El endpoint de gestión GET /api/teacher/exam-drafts/{did}/export-package exige expected_revision y admite format=json (predeterminado) o format=zip. Solo exporta borradores propios con preguntas originales validadas y recursos cuya procedencia y revisión cumplen las restricciones existentes. El ZIP contiene exam.json y recursos en media/resource-N.ext; los metadatos conservan SHA-256 y sustituyen data_base64 por file. No se incluyen datos de participantes ni resultados. Límites: 70 recursos, manifiesto de 2 MiB, total descomprimido y archivo de 12 MiB. El JSON admite hasta 17 MiB; ambos mantienen el límite multimedia normalizado de 10 MiB. Las imágenes de unidad se declaran en unit_images y se enlazan mediante image_keys; points_override usa posiciones globales de pregunta desde cero. show_timer, show_progress y warning_minutes conservan preferencias independientes. Los perfiles institucionales versionados siguen bloqueados. Los campos nuevos son opcionales para leer paquetes antiguos; versiones antiguas del servidor pueden rechazar paquetes nuevos. Pendientes: botón de descarga del diseñador y pruebas de ida y vuelta.
