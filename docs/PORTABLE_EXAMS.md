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

Cada unidad tiene title y question_positions (índices desde cero). Cada pregunta aparece exactamente una vez. Máximo 100 preguntas y 20 unidades. Opcionalmente: stimulus_key (declarado y enlazado desde preguntas), weight (todos los pesos suman 100), tables, charts, geometries, expressions. Los audios y rúbricas conjuntas aún no están soportados por este formato.

Las preguntas de selección única usan correct_index desde cero; las numéricas usan numeric_value y numeric_tolerance; las abiertas requieren rubric_key. Consulte el modelo Question de backend/bank.py para otras tipologías. Los niveles de una rúbrica empiezan en cero y aumentan estrictamente; su máximo total no supera 100.

## Instrucción para una IA generadora

Utiliza uno de los JSON de ejemplo como contrato de estructura. Genera exclusivamente un objeto JSON válido, sin bloques Markdown, sin identificadores locales y sin referencias inventadas a normativa. Crea preguntas originales, soluciones verificables y rúbricas con descriptores concretos. Identifica la clasificación curricular estimada mediante mapping_basis=teacher_estimate; no afirmes equivalencia oficial. Asigna cada pregunta a una única unidad mediante posiciones desde cero. El código de prueba debe ser nuevo. No incluyas datos personales ni materiales de terceros sin autorización. Devuelve el archivo para revisión docente.

## Límites de esta entrega

Los ejemplos requieren validación contra el servidor antes de considerarse aceptados. La confirmación de derechos no acredita por sí sola una licencia. Word, Excel y ZIP son extensiones pendientes. No reintente una importación cuyo resultado de red sea incierto sin consultar los borradores.
