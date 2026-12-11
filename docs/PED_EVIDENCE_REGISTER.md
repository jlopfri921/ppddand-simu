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
