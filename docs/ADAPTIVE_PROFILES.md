# Perfiles adaptables de evaluación
## Requisito de aceptación 1.0
Reproducir la experiencia visual, funcional, metodológica y procedimental de la evaluación de diagnóstico digital, con identificación inequívoca de simulador independiente. La referencia inicial será 2025/26, contrastada mediante documentación y tutoriales oficiales; ninguna apariencia o regla sin evidencia se presentará como oficial.
## Separación de responsabilidades
- Motor común: seguridad, sesiones, respuestas, puntuaciones, auditoría y persistencia.
- Perfil de presentación: tokens de color, tipografía disponible, tamaños, iconos, distribución y componentes permitidos por una lista segura; variantes de pantalla mediante componentes propios.
- Perfil estructural: materias, unidades, estímulos, tipos de preguntas, navegación, orden, duración, avisos, reglas de escucha y entrega.
- Perfil metodológico: competencias, criterios, niveles de dificultad, distribución de tareas, rúbricas, códigos de corrección y escalas con procedencia y límites de comparabilidad.
- Perfil procedimental: preparación, credenciales ficticias, apertura, supervisión, incidencias, corrección, informes y guías por rol.
## Gestión y evolución
Cada perfil tiene identificador, curso, revisión, versión de esquema, referencias, fecha de contraste, estado borrador/revisión/aprobado/archivado y capacidades soportadas. Edición visual por gestores autorizados, aprobación independiente, vista previa, comparación y comprobaciones de compatibilidad. Importación/exportación declarativa validada sin HTML/JS/CSS ejecutable ni URL arbitraria. Nuevas interacciones no soportadas requieren un componente probado; no prometer adaptación universal sin programación.
Las convocatorias fijan un snapshot inmutable de perfil y examen; los cambios no alteran pruebas anteriores. Las nuevas convocatorias pueden seleccionar un perfil aprobado. Migraciones explícitas y reversibles cuando sea posible; recuperación de perfiles anteriores. Separar modalidad fiel de entrenamiento libre.
## Matriz de correspondencia
Registrar requisito, evidencia oficial, fecha, versión de referencia, pantalla o procedimiento, estado verificado/aproximado/no verificado/no aplicable y prueba de aceptación. No utilizar credenciales reales, datos personales de alumnado ni identidad gráfica que induzca a confusión. Revisar cambios al publicarse documentación nueva; no actualizar automáticamente perfiles aprobados.
## Hoja de ruta
- D18.12: auditoría visual e inventario de evidencias.
- D18.13: motor de presentación y perfiles configurables.
- D18.14: estructura y metodología versionadas.
- D18.15: procedimientos de aplicación y supervisión.
- D18.16: procedimientos de corrección y códigos.
- D18.17: manuales y formación integrados por perfil.
- D18.18: gestor de perfiles, diferencias, importación/exportación, matriz de correspondencia.
- D18.19: pruebas de fidelidad, aislamiento histórico, compatibilidad, accesibilidad y familiarización.
## Aceptación
Demostrar dos perfiles diferentes con el mismo motor, cambiar configuración sin recompilar en capacidades soportadas, preservar una convocatoria previa al activar un perfil nuevo, rechazar configuraciones incompatibles, probar las interfaces de los tres roles principales y documentar las diferencias con la referencia oficial. Pendiente implementación y contraste documental.

## F2.12.6 — Contrato temporal y matriz de aceptación

Estado registrado el 12 de diciembre de 2026. Perfil de referencia and-eso-2025-2026; simulador independiente, no certificación oficial.

- La política fiel admite 30 minutos por parte independiente y 60 por modelo completo; el valor predeterminado histórico sigue siendo 60.
- El catálogo conserva duration_minutes y añade allowed_duration_minutes, part_duration_minutes y complete_duration_minutes.
- Una serie nueva puede contener seis modelos de 30 minutos, dos por jornada, para LEN, MAT y ENG o FRA. No se reescriben versiones ni convocatorias anteriores. La compatibilidad con series históricas de 60 minutos por parte no constituye una recomendación pedagógica para nuevas series.
- El descanso es orientativo, no impone un bloqueo temporal de acceso; sí se impide comenzar la segunda parte con una primera activa del mismo participante.
- El servidor determina vencimientos; el navegador presenta la cuenta atrás a partir del plazo y tiempo del servidor. La pérdida de comunicación no pausa automáticamente el intento. La pausa y reanudación requieren autorización del aplicador.

| ID | Criterio | Evidencia automatizada | Estado al registrar |
|---|---|---|---|
| T01 | Duraciones fieles 30/60, límites y avisos | tests/security_flow.py; 4ca3bec | CI 636/637 superada |
| T02 | Selector temporal del constructor | frontend/src/CompositeBuilder.tsx; tests/browser_grouped.mjs; dbaacb5 | CI 646/647 superada; API simulada |
| T03 | Catálogo compatible | tests/security_flow.py; be4a449 | CI 634/635 superada |
| T04 | Seis partes nuevas y seis históricas | tests/security_flow.py; 4ca3bec | CI 636/637 superada |
| T05 | 1800 s ordinarios, 2700 s adaptados, vencimiento e independencia | tests/security_flow.py; 18e1fce | CI 638/639 superada |
| T06 | Recarga Chromium con plazo fijo | tests/browser_grouped.mjs; 6bf152b | CI 640/641 superada; API simulada |
| T07 | Inactividad, pausa, reanudación y respuestas persistentes | tests/security_flow.py; c328bad | CI 642/643 superada; inactividad sintética |

Condiciones de cierre: CI verde en la revisión consolidada, revisión de fallos y prueba de aceptación del centro con datos ficticios. El corte físico de red, la ejecución completa de las seis sesiones de 30 minutos sin acelerar el reloj, y el contraste de la duración con documentación oficial no quedan acreditados por estas pruebas. La prueba de 45 minutos es una adaptación sintética, no una prescripción oficial. No se modifica la política de publicación ni se habilita material original por esta fase.

### Cierre técnico automatizado F2.12.6.6
La revisión dbaacb558807da40d4669141856c8e4b4cbb49e2 supera CI 646 y 647 (https://github.com/jlopfri921/ppddand-simu/actions/runs/48985688985). T01–T07 cuentan con evidencia automatizada positiva. Se cierra la validación automatizada del contrato temporal, no la aceptación del centro ni la certificación de fidelidad oficial. La CI documental 645 seguía en ejecución al consultar; la revisión posterior 647 ya estaba superada.

Bloqueos de aceptación 1.0 que deben revisarse separadamente: contraste visual y procedimental oficial; perfiles declarativos versionados y aislamiento histórico; revisión individual de materiales liberados y autorización de reutilización; validación pedagógica de reglas de corrección y publicación; ensayo de despliegue, copia/restauración y aceptación con datos ficticios. El estado de implementación de cada bloqueo debe contrastarse con el código actual antes de declararlo pendiente o completado. No se autoriza publicación ni promoción a main mediante este registro.

## F2.13 — Matriz de aceptación de la interfaz del alumnado
Registro 12/12/2026, revisión funcional 2026fc010f15d2e53120f63d4fa47dc2d62bdd2f. La implementación de los ocho bloques está incorporada; cierre de aceptación pendiente de CI consolidada.

| ID | Criterio | Evidencia | Estado observado |
|---|---|---|---|
| V01 | Identidad institucional antes y después de autenticación; aviso no oficial | Student.tsx, main.tsx; d696622 | CI 652 superada |
| V02 | Acceso ficticio, instrucciones y duración asignada | Student.tsx; 612db17 | CI 653/654 superada |
| V03 | Estímulo y actividad en columnas adaptables | Student.tsx, style.css; 4b15976 | CI 659/660 superada |
| V04 | Estados accesibles y protección de navegación | Student.tsx, style.css; 06e4b11 | CI 663/664 superada |
| V05 | Resumen previo, confirmación y pantalla final | Student.tsx, style.css; 8a07a7a | CI 667/668 superada |
| V06 | Comprobación técnica opcional antes de acceso | Student.tsx, style.css; 96f571e | CI 671/672 superada |
| V07 | Avisos de salida y estilos accesibles | Student.tsx, main.tsx, style.css; 1df8c77 | CI 673–677 superada |
| V08 | Recorrido Chromium, cuatro resoluciones y dos temas | tests/browser_grouped.mjs; 2026fc0 | CI 678–681 fallida; corregida en 033df21, CI 682/683 superada |

Las CI anteriores a V08 son evidencia de regresión general, no certificación específica de cada requisito visual. V08 usa API sintética, dos tipos de pregunta y comprobación de desbordamiento de documento; no sustituye pruebas de todos los tipos, dispositivos físicos, lector de pantalla ni auditoría WCAG. El tono de prueba requiere confirmación humana. Los avisos beforeunload dependen del navegador; no se garantiza recuperación de borradores sin guardar. El resumen de vencimiento usa el estado conocido por el navegador; falta contraste definitivo del servidor. La familiarización con preguntas independientes y sin convocatoria no queda cubierta por el panel técnico. La disposición de dos columnas y los colores son decisiones propias, no fidelidad oficial acreditada. No se declaran completos los perfiles visuales declarativos versionados por este rediseño.

Cierre: comprobar CI 678/679 y corregir regresiones; conservar identidad inequívoca; registrar aceptación humana con datos ficticios. No promover a main ni publicar automáticamente. Siguiente revisión: F2.14, fidelidad metodológica y competencial, contrastando primero implementación existente y evidencias PED.

### Cierre técnico automatizado F2.13.12
La revisión 033df21ab0010ca408b168d5227bb1f95e94e24c supera CI 682/683 (https://github.com/jlopfri921/ppddand-simu/actions/runs/48987856292). La incidencia de Chromium se resolvió esperando el guardado asíncrono del control radio y comprobando la respuesta recibida por la API sintética. V01–V08 disponen de evidencia automatizada positiva, con los límites descritos arriba. No equivale a aceptación humana, certificación WCAG o fidelidad visual oficial. Se mantiene la rama de desarrollo y la prohibición de promoción automática a main.

## F2.14.1 — Auditoría metodológica inicial
Inspección de backend/bank.py, backend/exams.py y PED_EVIDENCE_REGISTER.md en revisión 033df21. El banco ya dispone de competency, criterion, content_area y difficulty (basic/intermediate/advanced), revisión pedagógica y reglas de puntuación. El constructor compuesto conserva estos metadatos en instantáneas y admite rúbricas agrupadas. Los bloques competency_only tienen una barrera explícita de publicación en exams.py, pendiente de integración de resultados y autorización. No retirar dicha barrera sin pruebas de corrección, informes y aislamiento histórico.
Carencias por contrastar con el resto del código: metadatos estructurados de saberes básicos y procesos cognitivos, distinción entre código cualitativo y puntuación, dificultad no informada frente a dificultad estimada, procedencia curricular por ítem y equilibrio de unidades. No deducir códigos ni distribuciones oficiales de etiquetas genéricas. Mantener compatibilidad con preguntas históricas y no introducir obligatoriedad retroactiva. Siguiente paso: inventario de esquemas, editores, persistencia y pruebas antes de implementar cambios.

## F2.14.5 — Auditoría de unidades y situaciones competenciales
Inspección de backend/exams.py (UnitInput, CompositeModel, compose_units) y frontend/src/CompositeBuilder.tsx en revisión fa4811d. Ya existen unidades ordenadas (máximo 20), hasta 100 preguntas por modelo, estímulo común versionado, recursos visuales y audio, ponderaciones, rúbricas agrupadas, traslado de preguntas y recuperación de borradores/versiones. No se requiere un segundo motor de unidades. La pertenencia a una unidad no acredita por sí sola una situación competencial válida.
Propuesta de siguiente implementación: resumen docente derivado exclusivamente de las versiones seleccionadas, con recuento de preguntas con/sin clasificación, competencias, saberes, destrezas, procesos y dificultad con fundamento conocido/desconocido. Mostrar perfiles mezclados y metadatos ausentes sin bloquear modelos históricos ni inventar distribuciones oficiales. No sumar recuentos de categorías múltiples como si fueran número de preguntas; no confundir cobertura con puntuación. Mantener el bloqueo de publicación de rúbricas competency_only. La implementación funcional queda condicionada al resultado de CI 703/704 y resolución de regresiones. No se modifica la aplicación en este registro.

## F2.14.9 — Matriz de aceptación técnica competencial
Registro 12/12/2026. Revisión candidata ba0e814. Estado observado, no aprobación pedagógica ni autorización de publicación.

| ID | Requisito | Evidencia y revisión | Estado observado |
|---|---|---|---|
| C01 | Auditoría del modelo y guías | PED_EVIDENCE_REGISTER.md; b40e847 | Auditada documentalmente |
| C02 | Competencias, criterios, saberes y procedencia | bank.py, exams.py, QuestionBank.tsx, security_flow.py; fa4811d | CI 703/704 superada |
| C03 | Procesos cognitivos y destrezas | mismos archivos; db0f5fe, fa4811d | CI 703/704 superada |
| C04 | Dificultad y fundamento, aislamiento histórico | security_flow.py; fa4811d | CI 703/704 superada |
| C05 | Cobertura por unidad y examen, datos históricos y perfiles mixtos | CompositeBuilder.tsx, browser_grouped.mjs; c9a7366 | CI 709/710 superada; API sintética |
| C06 | Código cualitativo separado de puntos y privacidad | bank.py, exams.py, correction.py, QuestionBank.tsx, Correction.tsx, security_flow.py; c6df321 | CI 719/720 superada |
| C07 | Códigos por criterio, corrección individual y agrupada | rubrics.py, Rubrics.tsx, correction.py, Correction.tsx; 0f7ccbd; pruebas b4bb0d4 | CI 727/728 general superada; 729/730 específica pendiente |
| C08 | Equilibrio descriptivo de tipologías, duración, unidades y rúbricas | CompositeBuilder.tsx, browser_grouped.mjs; ba0e814 | CI 731–734 pendiente |
| C09 | Aceptación y cierre | presente matriz | Pendiente CI consolidada y revisión humana |

Criterios de cierre técnico: confirmar 729/730 y 733/734, resolver regresiones, comprobar revisión final de la rama y registrar resultados con sus enlaces. Criterios de aceptación humana: revisar una prueba sintética completa por cada competencia/parte aplicable, verificar referencias curriculares, coherencia entre estímulo y preguntas, reglas de crédito parcial, correspondencias de códigos, rúbricas, omisiones, tiempos y accesibilidad; registrar discrepancias y aprobación identificable por el centro. No usar datos personales reales. No afirmar equivalencia oficial ni retirar barreras de publicación sin evidencia y autorización.

Limitaciones: cobertura y equilibrio son descriptivos, no baremos oficiales ni distribución de puntuaciones por competencia; el tiempo medio no descuenta estímulos/escucha. La CI no sustituye el contraste de cada ítem liberado, los permisos de reutilización, la revisión de códigos ambiguos, ni la validación del centro. Los códigos de respuesta faltantes se indican sin inventarlos; las rúbricas multicriterio no infieren niveles por omisión. Pendientes específicos: casos explícitos de código ausente e incorrecto, pruebas de navegador de los editores de códigos y visualización multicriterio, exportación descargable de códigos, contraste de puntuación por unidad, y política de publicación para competency_only. No elevar estas limitaciones a funcionalidades verificadas. No se modifica la aplicación ni se promueve a main en esta matriz.

### F2.14.11 — Cierre técnico automatizado (12/12/2026)
La revisión funcional e5f80eb2a146ba5e38a75b80318dbbcedd3bd96d supera CI 755 y 756 (https://github.com/jlopfri921/ppddand-simu/actions/runs/48992810180). La ejecución 756 acredita todos los pasos de integración, incluido Chromium, HTTPS, flujo positivo de seguridad, persistencia IA y recursos privados. Las regresiones de 743–754 se resolvieron en el entorno de pruebas mediante selectores accesibles y respuestas sintéticas completas de revisión y configuración/lotes IA. No se eliminan pruebas.
C07: 729/730 y 755/756 superadas. C08: 733/734 y 755/756 superadas. C09: cierre técnico automatizado registrado; aceptación humana pendiente. Casos de código incorrecto y parcial sin código (cffca9a, 411a401) verificados; visualización multicriterio (0483943), editores (37891f6 y correcciones posteriores), exportación CSV (123ccb6, 09c3923), distribución de máximos (16cbefe, 8187945) incluidos en la revisión verde. Chromium usa API sintética; el CSV se descarga realmente y se comprueba su contenido y neutralización de fórmula, no su apertura en todas las aplicaciones ofimáticas. Los máximos se contrastan con preguntas individuales y rúbricas agrupadas actuales/históricas; no se acredita toda combinación posible de ponderaciones, overrides o competencias independientes en esa interfaz. No se retira la barrera de publicación competency_only. Se conservan las limitaciones pedagógicas y de derechos de la matriz anterior. CI 757–760 documental en curso al consultar. Se cierra F2.14 a nivel de desarrollo y regresión automatizada, no la aceptación del centro ni la 1.0.0. Siguiente: F2.15, contraste de perfiles declarativos y fidelidad con evidencias disponibles. No promover a main ni publicar.

## F2.15.1 — Contraste inicial de perfiles declarativos
Revisión documental 0781a79. El requisito original exige dos perfiles distintos con el mismo motor, configuración sin recompilar, aprobación independiente, importación/exportación segura y conservación histórica. La inspección de exams.py identifica EvaluationPolicy con identificador Literal and-eso-2025-2026, modos faithful/training, duración y avisos, catálogo GET /evaluation-profiles estático y restricciones de escucha colectiva. Esto es una política estructural parametrizada, no un registro declarativo versionado completo. timing.py no contiene referencias directas al identificador de perfil. El motor y las instantáneas de examen existentes deben reutilizarse.

| ID | Capacidad | Estado inicial |
|---|---|---|
| P01 | Identificador y catálogo estructural | Parcial: referencia única estática |
| P02 | Revisión y versión de esquema | No acreditada en política actual |
| P03 | Presentación declarativa segura | No acreditada por el rediseño F2.13 |
| P04 | Estructura y metodología | Parcial: políticas temporales y metadatos F2.14 |
| P05 | Procedimientos por rol | Auditar implementación y fuentes |
| P06 | Gestión y aprobación independiente | Auditar persistencia y rutas |
| P07 | Instantánea histórica de perfil | Auditar vínculo examen/convocatoria y exposición pública |
| P08 | Importación/exportación validada | No acreditada |
| P09 | Dos perfiles y compatibilidad | Pendiente demostración |

Siguiente: inspeccionar modelos/migraciones, composición y proyección pública del examen antes de diseñar el esquema. Conservar compatibilidad del identificador y política histórica; no inferir nuevas reglas oficiales ni permitir CSS/HTML/JS ejecutable. El segundo perfil podrá ser sintético de entrenamiento y deberá identificarse como tal, sin atribuirlo a una convocatoria oficial. La aceptación visual/procedimental necesita documentación y contraste humano. No se modifica código funcional ni se aprueba publicación en este inventario.

### F2.15 — Referencia visual aportada por el responsable del proyecto (12/12/2026)
Nueve capturas de un vídeo de Séneca Exámenes Online aportadas en conversación. Registrar únicamente patrones de interfaz; no incorporar las capturas al repositorio, nombres, identificadores, credenciales ni códigos visibles. No reproducir logotipos oficiales ni sugerir afiliación. Mantener permanentemente «Simulador de Pruebas de Diagnóstico», nombre del centro configurado e indicación no oficial.

| ID | Elemento observado | Adaptación requerida |
|---|---|---|
| VIS01 | Acceso: tarjeta blanca centrada, fondo gris claro, cabecera azul grisácea, usuario, clave, mostrar clave, código de examen, Entrar | Credenciales ficticias exclusivas del simulador, mostrar clave opcional, identidad propia |
| VIS02 | Pantalla previa con materia/parte y botón Comenzar | Inicio explícito; contrastar cuándo comienza realmente el plazo del servidor |
| VIS03 | Barra superior con identificación, índice, revisar marcadas y finalizar | Identificador ficticio, controles accesibles con texto/etiquetas, identidad del centro |
| VIS04 | Tres barras de estadísticas: contestadas, reserva, pendientes de revisar; sección plegable | Contadores derivados de respuestas persistidas; reserva solo si existe soporte real, nunca inventar preguntas de reserva |
| VIS05 | Tarjeta de pregunta amplia, título azul, enunciado arriba, recurso a la izquierda y respuestas a la derecha | Variante de columnas con adaptación móvil, contraste y tamaño legible |
| VIS06 | Anterior y siguiente en extremos; marcar revisión y limpiar respuesta en el centro | Mantener guardado confirmado y advertencias de pérdida; verificar semántica de limpieza |
| VIS07 | Tiempo restante centrado en franja inferior plegable; control de audio lateral | Plazo del servidor; audio solo cuando corresponda, accesible por teclado |
| VIS08 | Confirmación modal de finalización irreversible, cancelar/aceptar | Confirmación accesible y conservación del resumen previo |
| VIS09 | Pantalla final con materia/parte, contestadas, reserva, tiempo y desconectar | Resumen fiable del servidor; no inferir si el tiempo mostrado es consumido o restante sin documentación adicional |

Las capturas muestran una variante de escritorio de un tutorial; no acreditan normativa temporal, reglas de reserva, funcionamiento interno, accesibilidad ni curso de referencia exacto. No replicar recursos gráficos rotos ni defectos de codificación de texto visibles en el vídeo. La variante azul grisácea, las tarjetas blancas y el fondo gris son patrones de referencia, no una copia de identidad institucional. Contrastar VIS01–VIS09 con Student.tsx, ExamClock.tsx, Listening.tsx y style.css antes de activar la variante declarativa. Mantener las salvaguardas de F2.12–F2.14. 

### Decisión del responsable: selección de plantilla por prueba
La plantilla clásica (inspirada en las capturas de referencia) o moderna se seleccionará por el gestor autorizado durante la configuración de cada prueba, antes de su apertura al alumnado. No será una preferencia modificable por el estudiante ni un ajuste global obligatorio del centro. El selector debe ofrecer vista previa de ambas variantes. La selección efectiva se conservará en la configuración histórica de la prueba; una vez abierta, no podrá cambiarse para esa ejecución. La plantilla es independiente de la modalidad fiel/entrenamiento, materia, contenidos, duración, puntuaciones y corrección. Reutilizar el motor común y la identidad visible del simulador y del centro. Mantener compatibilidad histórica: pruebas sin plantilla explícita conservan su presentación anterior. La elección de tema claro/oscuro es independiente. Pendiente implementación del selector, persistencia, bloqueo tras apertura y pruebas de aislamiento histórico; este registro no acredita esas funciones.

### F2.15.9e — Matriz de evidencias y límites de aceptación (12/12/2026)

| ID | Evidencia | Resultado observado |
|---|---|---|
| P01–P02 | Contrato declarativo y migración 0049; versiones inmutables | CI 811–814 positiva, pruebas de ciclo de vida |
| P03 | Plantillas por convocatoria, migración 0050; selector y bloqueo; Chromium | CI 791–798 positiva; parámetros adicionales 62b247f, e354649, 2334221 y matriz f67c94a pendientes de resultado |
| P04 | Política temporal, modalidades, escucha y restricciones de perfil aprobado | CI 821–822 positiva en integración de perfiles y snapshots; no equivale a baremo oficial |
| P05 | Procedimientos por roles existentes y transición de revisión | CI 811–814 positiva; no acredita procedimiento oficial íntegro |
| P06 | Gestión, aprobación independiente, historial y archivado | CI 811–814 positiva; interfaz específica 9a1aac5 pendiente |
| P07 | Snapshot de perfil en modelo de examen y rechazo de archivado para nuevos modelos | CI 821–822 positiva |
| P08 | Exportación JSON declarativa e importación local como borrador | CI 823–824 positiva general; prueba específica 9a1aac5 pendiente |
| P09 | Referencia integrada, perfil sintético aprobado y dos plantillas | CI 795–798 y 821–822 positiva; selector específico 79d9170 pendiente |

Evidencias CI: https://github.com/jlopfri921/ppddand-simu/actions/runs/48996987561 (812), https://github.com/jlopfri921/ppddand-simu/actions/runs/48997418550 (822), https://github.com/jlopfri921/ppddand-simu/actions/runs/48997517525 (824). Regresión de empaquetado 801–810: módulos nuevos ausentes del Dockerfile; corrección ee29926 comprobada en 811–812. Al consultar, 825–835 en ejecución. No declarar cierre automatizado definitivo antes de confirmar la última revisión funcional.

Límites: la plantilla clásica es una adaptación, no reproducción oficial; acceso común, inicio del reloj según política existente, sin preguntas de reserva, confirmación no modal y aceptación visual humana pendiente. La plantilla efectiva es independiente del perfil y se fija por convocatoria. La matriz CSS de 48 combinaciones usa atributos DOM en Chromium, no 48 convocatorias reales; no certifica WCAG ni contraste exhaustivo. La importación no conserva aprobaciones externas; límite de 64 KiB en cliente, validación declarativa en servidor; no equivale a copia de seguridad integral. El perfil sintético no acredita reglas oficiales de cursos futuros. No se ha verificado reinicio específico con ambas plantillas ni aplicado el selector de perfiles al editor de actividad escrita. No promover a main, publicar ni declarar aceptación institucional.

### F2.15.9f — Cierre técnico automatizado (12/12/2026)
CI 825–826 positiva (editor, importación/exportación y revisión con API sintética), 827–828 positiva (selector y política enviada), 829–833 positiva (implementación visual), 834–835 positiva sobre f67c94aa951a315e6ce1319ee291b3d4b16cf391 (matriz de estilos). Evidencia: https://github.com/jlopfri921/ppddand-simu/actions/runs/48997912381. Se cierra el bloque funcional F2.15 a nivel de regresión automatizada; siguen vigentes todos los límites de F2.15.9e. CI documental 836–839 aún en ejecución en la consulta. No equivale a aceptación institucional, certificación WCAG ni reproducción íntegra de la prueba oficial. No publicar ni promover a main. Continuar F2.16 conforme a los controles CT01–CT07 de REQUIREMENTS.md.
