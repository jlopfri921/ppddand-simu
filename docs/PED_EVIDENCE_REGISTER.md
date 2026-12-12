# Registro de evidencias PED Andalucía 2025/2026
Consulta de fuentes públicas: 12 diciembre 2026. Perfil and-eso-2025-2026. Simulador independiente, sin integración en Séneca.

| ID | Fuente oficial | Evidencia contrastada en índice o página pública | Pendiente |
|---|---|---|---|
| PED-01 | [Información detallada](https://www.juntadeandalucia.es/educacion/portales/es/web/evaluacion-educativa/informacion-detallada-ped-2025-2026) | Existencia de instrucciones, manuales e informe global | Documentos completos |
| PED-02 | [Portal 2025/26](https://www.juntadeandalucia.es/educacion/portales/es/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico/evaluacion-de-diagnostico-2025-2026) | Videotutoriales de aplicación digital para 2 ESO | Fotogramas y controles concretos |
| PED-03 | [Manuales](https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/w/evaluacion-de-diagnostico-2025-2026-manuales-de-aplicacion-y-correccion) | Publicación de manuales de aplicación y corrección | Obtener ejemplares autorizados y revisar páginas |
| PED-04 | [Recursos liberados](https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico/recursos-liberados) | Fuente identificada; contenido no reexaminado en esta revisión | Inventario y derechos |
| PED-05 | [Instrucciones de 26 enero 2026](https://www.juntadeandalucia.es/educacion/portales/web/educacion/w/instrucciones-de-26-de-enero-de-2026-por-las-que-se-concretan-determinados-aspectos-relacionados-con-la-realizacion-de-la-evaluacion-de-diagnostico-para-el-curso-academico-2025-2026) | Identificación del documento oficial | Lectura por apartado y anexos |
| PED-06 | Informe global enlazado desde PED-01 | Disponibilidad anunciada en portal oficial | Indicadores, escalas y metodología |
| PED-07 | [Aviso de acceso](https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/w/evaluacion-de-diagnostico-2025-2026-url-de-acceso-a-las-pruebas) | Acceso oficial digital por Séneca | Pantalla exacta no verificada; no usar credenciales reales |

## Criterios de evidencia
Verificado: afirmación concreta respaldada por fuente inspeccionada, con página o minuto cuando proceda.
Aproximado: reconstrucción parcial, explícitamente no certificada.
Ampliación: funcionalidad propia del simulador.
No verificado: evidencia insuficiente.

No copiar marcas oficiales ni presentar el simulador como servicio de la Junta. No inferir diseño, campos de acceso, temporizador, códigos de corrección ni equivalencia de escalas a partir de títulos de documentos. Los perfiles futuros conservarán las referencias y la revisión de evidencias. No almacenar credenciales, datos reales ni capturas identificables. El informe global solo se empleará como referencia agregada documentada; las puntuaciones simuladas no son equivalentes sin validación psicométrica.

## D18.12.2 — Acceso del alumnado
Comparación funcional de la referencia PED-07 con frontend/src/Student.tsx (revisión 68663ec). El simulador dispone de convocatoria, usuario ficticio y contraseña individual, recuperación de sesión y pantalla de instrucciones. La correspondencia con los tres campos oficiales es provisional hasta registrar una cita textual verificable de las instrucciones o el aviso de acceso.

| Característica | Simulador | Evidencia y clasificación |
|---|---|---|
| Código común de convocatoria | Campo convocatoria, mayúsculas | PED-07; pendiente contraste textual |
| Usuario y contraseña | Credenciales ficticias de tarjeta | Adaptación de seguridad; nunca solicitar IdEA real |
| Sesión recuperable | Consulta me/exam y heartbeat | Ampliación propia; comportamiento oficial no verificado |
| Pantalla de instrucciones | Confirmación Comenzar | Aproximación; texto y posición oficiales no verificados |
| Orden, tamaños, colores, tipografía | Formulario propio | No verificado |
| Mensajes de error y estados de acceso | Mensajes del backend | No verificado |

Requisitos del perfil configurable: etiquetas, orden de campos, instrucciones, estilo de controles, textos de estado y navegación por teclado. Separar configuración visual de autenticación; ningún perfil puede cambiar el origen local de credenciales, activar autenticación real IdEA ni eliminar el aviso de simulación. Contrastar fotogramas públicos o capturas anonimizadas autorizadas antes de declarar fidelidad visual. No se han inspeccionado fotogramas ni capturas oficiales en esta revisión.

## D18.12.3 — Interfaz de realización
Contraste público 12/12/2026:
- PED-05, [Instrucciones firmadas 26/01/2026, página 6/12](https://www.juntadeandalucia.es/sites/default/files/2026-01/INSTRUCCIONES%20PRUEBAS%20DE%20DIAGNOSTICO%202026%28F%29.pdf#page=6), instrucción duodécima apartados 5 y 7, página inspeccionada visualmente. Confirma reproducción colectiva MP3, comprobación previa de equipos y conectividad, instrucciones del docente, usuario/clave IdEA y código de examen, familiarización previa. Esto completa la evidencia funcional del acceso de D18.12.2, no su apariencia.
- PED-02, página pública de videotutoriales: cuatro vídeos sobre convocatorias, plataforma del alumnado, incidencias y corrección. La página menciona prácticas en Formación de Séneca con perfil de comisión. No se han visualizado los fotogramas.
- PED-03, aviso público: manuales actualizados distribuidos a dirección; no se han obtenido ni inspeccionado los manuales internos.

| Componente | Estado del simulador | Correspondencia oficial |
|---|---|---|
| Cabecera, identidad de sesión | Student.tsx, título y participante ficticio | Apariencia no verificada |
| Estímulo común y actividades | Motor compuesto, recursos visuales y pregunta activa | Distribución exacta no verificada |
| Panel de navegación y revisión | Índice local y marcas de revisión | Aproximación funcional |
| Tiempo y progreso | ExamClock, reloj servidor | Apariencia y controles no verificados |
| Audio colectivo | Reproducción docente, MP3 y registro | Procedimiento respaldado por PED-05 p.6 apartado 5 |
| Familiarización | Rehearsal docente | Necesidad respaldada por PED-05 p.6 apartado 7; acceso directo alumnado pendiente |
| Comprobación técnica | Ensayo docente, instrucciones básicas estudiante | Necesidad respaldada por PED-05 p.6 apartado 7; flujo estudiante incompleto |

Requisitos D18.13: perfiles declarativos para cabecera, columnas estímulo/actividad, anchuras adaptativas, panel de navegación, iconos, textos, controles y estados, con contraste accesible y teclado. No atribuir diseño oficial a la propuesta de dos columnas hasta disponer de fotogramas o capturas autorizadas. Separar configuración visual de reglas de sesión, puntuación y exposición de soluciones. El modo de familiarización debe ser independiente de convocatoria evaluada.

## D18.12.4 — Navegación, temporización y entrega
Referencia PED-05, instrucción sexta: duración máxima ordinaria de 60 minutos por materia en 2025/26. Registrar política temporal por perfil y congelarla al convocar. Adaptaciones autorizadas según necesidades, no un porcentaje fijo. El reloj actual del simulador comienza al abrir convocatoria y es controlado por servidor. La correspondencia del inicio exacto, apariencia del contador, avisos, botones anterior/siguiente, índice, marcas, confirmación de entrega y comportamiento al agotar tiempo requiere observar videotutorial o manual. No presentar estas decisiones propias como equivalencia oficial. Solicitar capturas anonimizadas del videotutorial II de plataforma del alumnado. Mantener separación entre navegación visual y reglas de sesión.

## D18.12.4 — Evidencia visual aportada por el docente (12/12/2026)
Diez capturas del tutorial de plataforma del alumnado, con referencias temporales visibles 1:49, 1:54, 2:04, 2:40 y 3:17. No se incluyen las imágenes originales en el repositorio público porque contienen identificadores visibles. Se documentan únicamente características de interfaz.
- Acceso: tarjeta centrada, usuario, clave, mostrar clave, código del examen, entrar.
- Bienvenida posterior al acceso: título de examen y comenzar.
- Examen: cabecera gris azulada, identificación del participante, índice, revisar marcadas y finalizar; tres barras superiores (contestadas, reserva, pendientes de revisar), estadísticas plegables; panel blanco central, título de pregunta y enunciado, estímulo visual a izquierda y opciones a derecha en el ejemplo; anterior/siguiente, revisar más tarde, limpiar respuesta; botón lateral de audio; reloj inferior hh/mm/ss con control de tiempo restante.
- Entrega: diálogo de confirmación aceptar/cancelar; pantalla final con resumen de contestadas y reserva, reloj y desconectar. El significado exacto del reloj final no se acredita solo por la captura.
- Control docente (3:17): metadatos de convocatoria, duración, inicio/fin, información adicional plegable y tabla de estados por participante. No constituye evidencia de la pantalla de corrección.
- No se ha verificado el contenido de los paneles desplegados, semántica de reservas, tiempos reglamentarios ni todos los tipos de actividad. La demo no determina la duración normativa.

### Identidad propia obligatoria
Nombre del centro configurado, logotipo local opcional cuando esté soportado, denominación Simulador de Pruebas de Diagnóstico y aviso visible de entrenamiento no oficial en acceso, bienvenida, examen y cierre. Identificadores ficticios exclusivamente; nunca logos oficiales ni credenciales IdEA reales. Perfil visual declarativo adaptable por curso; identidad de simulación no desactivable. Para docentes, inspiración funcional con mejoras de accesibilidad y usabilidad, no clon de Séneca. No reproducir imágenes rotas, errores de codificación, textos corruptos ni bajo contraste. Validación UTF-8 y recursos disponibles antes de publicar; alternativa accesible ante fallos.

### D19 — Recursos liberados ZIP
Fuente aportada: https://www.juntadeandalucia.es/educacion/portales/es/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico/recursos-liberados/recursos-educacion-secundaria
Acceso web directo no disponible en esta consulta. El docente indica que los recursos se distribuyen en ZIP; contenido, formatos, cursos y permisos de reutilización pendientes de inspección de archivos reales.
Requisitos: importación local autorizada por gestor, inventario previo de archivos, SHA-256, límites de tamaño comprimido/descomprimido y número de entradas, rechazo de traversal, enlaces, ejecutables, archivos cifrados y formatos no admitidos; sin ejecución de HTML/JS ni macros. Clasificar cuadernillos, audios, imágenes y guías solo después de comprobar contenido. Separar soluciones de recursos del alumnado. Registrar procedencia, licencia o autorización, año, materia y versión; revisión humana y no publicación automática. No redistribuir ZIP originales en GitHub sin permiso comprobado. Conservar banco original y banco de recursos liberados como procedencias distintas.

## D18.12.5–7 / D19 — Inspección inicial de archivos liberados aportados
Archivo local simulador.zip (61.483.560 bytes), inspección 12/12/2026. No se suben archivos oficiales al repositorio público.
- 29 ZIP internos, 27 legibles: LCL 10/10, MAT 8/8, ENG 7/9, FRA 2/2.
- Dos ZIP internos no tienen estructura ZIP completa legible: Inglés R6 Podcast y R7 Real food. Solicitar nueva descarga; no importar parcialmente por defecto.
- 54 PDF (27 materiales y 27 guías según nombres), 10 audios: 4 MP3, 4 WAV, 2 M4A. Los dos M4A R6/R7 de LCL son idénticos por SHA-256; 9 audios únicos. 64 archivos internos, 63 únicos por hash.
- Extracción de texto de materiales con pdftotext -layout: 189 identificadores de ítem distintos detectados por patrón, sin duplicados detectados. Cuatro materiales no reconocidos por dicho patrón (LCL R6/R7, MAT R6/R7); inventario no exhaustivo de ítems. No confundir numeración R del ZIP con identificador curricular interno.
- Ejemplos inspeccionados: El pequeño poeta (selección única y múltiple); Excursión a la Alhambra (tablas y fórmulas); La Saint-Valentin (transcripción de audio y comprensión oral); The Amazing Olympic Games (dos WAV, transcripción y destrezas oral/escrita).
- Metadatos de guías observados: identificador, curso, fecha, destreza, proceso cognitivo, competencias específicas, saberes básicos, dificultad cuando consta, enunciado, respuesta y codificación. Códigos 0 incorrecta, 9 blanco; 1 correcta o parcial según ítem, 2 correcta según ítem. No tratar código como puntuación universal. Se detecta guía con selección única y categoría parcial sin regla suficientemente especificada; revisión humana.
- Algunos estímulos no aparecen en extracción textual (ej. página de estímulo de El pequeño poeta y Alhambra); extracción de texto sola insuficiente. Pendiente inspección visual de PDF y recuperación de imágenes, tablas y ecuaciones. No se han renderizado todos los documentos ni verificado licencias.
- Transcripciones de escucha pueden estar en el material PDF; clasificar como docentes en modo de comprensión oral, no exponer automáticamente al alumnado.
- Requisitos D19: admitir ZIP contenedor con ZIP internos acotados, estructura plana o carpetas, nombres Unicode normalizados sin perder original, errores de nombres detectables, clasificación material/guía con confirmación, asociación por identificador interno y no solo nombre, previsualización, deduplicación por hash de audio con múltiples referencias, M4A como entrada tras validación y transcodificación autorizada, conservación de documento original y trazabilidad por página, revisión de codificación por ítem y derechos antes de publicación. No ejecutar archivos ni incorporar soluciones al contenido público.
- La identidad del simulador seguirá siendo propia y mostrará el centro configurado. No copiar errores de maquetación ni codificación de origen.

## D18.12.5 — Tipologías y codificación: contraste ampliado
Relectura local de guías PDF de simulador.zip, 12/12/2026, extracción por página con PyMuPDF. Se detectaron 251 bloques encabezados por Ítem y con texto de codificación: 149 con menciones explícitas a códigos 0/1/9, 79 con 0/1/2/9, uno con 0/2/9 y 22 sin patrón explícito Código + número. Son recuentos de bloques textuales, no un censo validado de preguntas únicas; no sumar a los 189 identificadores anteriores.
Evidencia localizada:
- LCL R3 El pequeño poeta, guía R3. Codificación.pdf, pp. 2–3: categorías 0/1/9 y 0/1/2/9 respectivamente. El 1 cambia de significado entre ítems.
- LCL R5 Las noches de verano, R04.Guía de codificación.pdf, p.9: 2 correcta, 0 otra respuesta, 9 blanco; no exige código 1.
- LCL R10, R10. Guía de Codificación.pdf, p.2: producción escrita con cuatro criterios A coherencia, B cohesión, C adecuación, D ortografía y códigos 3/2/1/0 por criterio. No reducir a una sola categoría.
- MAT R5 Excursión a la Alhambra, R5.Guía de codificación.pdf, p.2: opciones de respuesta compuestas por tablas y fórmulas, no meramente cadenas de texto.
- ENG R4 Understanding Emotions, guía p.2: selección de dos opciones.
- ENG R9 guía p.2: nivel de dificultad explícito; no inferirlo cuando falte.
Decisiones para D18.14/D19: separar código de respuesta, categoría cualitativa, puntuación local y omisión; reglas versionadas por ítem y por criterio, sin imponer transformación numérica universal. Conservar respuesta en blanco separada de incorrecta incluso cuando tengan misma puntuación. Admitir opciones con tabla, fórmula e imagen accesible, reglas de crédito parcial explícitas y rúbricas multicriterio con códigos propios. Bloquear publicación si faltan recursos o reglas necesarias; no deducir automáticamente reglas ambiguas. Mantener etiquetas curriculares originales y ausencia de metadatos cuando no consten. Los once tipos del motor actual son base técnica, no equivalencia plena. Pendiente inspección visual sistemática y validación individual, permisos de reutilización y diseño de reglas ejecutables seguras. No se incluyen textos completos ni recursos oficiales en repositorio público.

## D18.12.6 — Estímulos y comprensión oral
Inspección local de simulador.zip con PyMuPDF y ffprobe, 12/12/2026. Los 27 PDF denominados Material suman 247 páginas; 166 contienen imágenes y 152 contienen trazados vectoriales (categorías solapadas, incluyen ornamentos y logotipos). No equivale a un recuento de estímulos. La extracción exclusiva de imágenes rasterizadas no conserva necesariamente fórmulas, tablas ni gráficos vectoriales.
Los diez archivos de audio son legibles por ffprobe, duración entre 101,3 y 158,1 segundos. Nueve únicos por el inventario de hash previo. Dos WAV en Welcome to our new future (130,2 y 110,7 s), dos en Olympic Games (104,9 y 128,4 s), MP3 francés R1 (124,6 s), inglés R8 (123,9 s), LCL R8 (134,7 s), Día del libro (158,1 s), M4A LCL R6/R7 (101,3 s cada uno). La duración no acredita calidad acústica ni correspondencia con preguntas.
Requisitos: conservar originales localmente y referencias de página/región; previsualizar composición PDF renderizada, seleccionar regiones de estímulo con revisión docente, excluir soluciones y transcripciones, validar recorte y legibilidad; evitar extracción automática de logotipos como estímulos. Usar recursos semánticos editables cuando se puedan reconstruir sin alterar significado; imagen accesible como alternativa revisada. Validar disponibilidad y dimensiones antes de publicación.
Audio: admitir M4A tras comprobación y conversión controlada, conservar original y hash, asociar varias pistas a unidad con orden explícito y varias unidades a pista sin duplicar almacenamiento; separar transcripción y guías de contenido público. Modo colectivo según PED-05, individual como entrenamiento diferenciado. No deducir número de repeticiones, pausas, tiempo de lectura ni orden a partir de duración o nombre de archivo. Pendiente escucha humana, asociación exacta, inspección visual sistemática y permisos de reutilización. No se publican recursos originales.
