# Ensayo local de aceptación · 1.0.0-rc.1

La referencia 12eb4759eb00915464946f6dc10eb1561834cc44 con esquema 0061 es histórica. Para ensayar el esquema 0063, fije la revisión de desarrollo que se va a probar y anote su SHA antes de empezar. Una revisión de trabajo no equivale a una candidata aprobada. Use solo datos ficticios en un entorno aislado.

## Preparación

En una copia de trabajo nueva y autorizada del repositorio, ejecutar:

```powershell
git fetch origin feature/initial-architecture
if ($LASTEXITCODE -ne 0) { throw "No se pudo obtener la rama" }
$revision = git rev-parse --verify "FETCH_HEAD^{commit}"
if ($LASTEXITCODE -ne 0) { throw "Revisión no disponible" }
git checkout --detach $revision
if ($LASTEXITCODE -ne 0) { throw "No se pudo fijar la revisión" }
git rev-parse HEAD
docker version
docker compose version

```

No ejecutar checkout sobre cambios locales sin protegerlos. Ejecutar Iniciar-Simulador.bat desde la copia nueva o seguir INSTALLATION.md para crear .env sin sobrescribirlo. Mantener ambos ingresos en loopback, localhost y puertos 8443/8444. Antes del primer arranque, establecer COMPOSE_PROJECT_NAME=ppdd-local-acceptance-01 en el entorno de la consola y comprobar que el proyecto y sus volúmenes no existen. En este caso lanzar el BAT desde esa misma consola. Seguir INSTALLATION.md para arranque HTTPS, certificado raíz, bootstrap y recuperación. No compartir PDF de recuperación ni .env. Mantener IA desactivada durante el ensayo esencial.

Registrar fecha, SHA, SO, versiones Docker/Compose, RAM/CPU y navegador, sin secretos. No copiar datos reales.

## Pruebas esenciales

| ID | Actuación | Resultado esperado |
|---|---|---|
| L01 | Arranque HTTPS y health | PostgreSQL disponible, esquema 0063, certificado verificado |
| L02 | Inicializar admin y recuperación | 25 códigos privados, acceso solo tras enrolamiento |
| L03 | Configurar centro ficticio, curso y grupo | Identidad visible y aviso no oficial |
| L04 | Crear gestor, aplicador, corrector, analista e informes | Activación independiente, permisos y denegaciones coherentes |
| L05 | Crear rúbrica, pregunta escrita y selección única, publicar modelo | Versiones y puntuaciones preservadas |
| L06 | Preparar dos convocatorias, clásica y moderna | Plantilla guardada antes de apertura |
| L07 | Generar tarjetas, repartir, abrir y realizar intentos | Respuestas confirmadas, revisión, contador y entrega |
| L08 | Suspender y reanudar un intento ficticio | Tiempo y respuesta conservados según autorización |
| L09 | Cerrar y corregir | Automática y manual, omisión diferenciada de ausencia |
| L10 | Analizar cohorte de al menos 8 plazas con resultados completos | Agregados interpretables; supresión cuando corresponda |
| L11 | Generar informe ETCP con acciones y exportar PDF/Word | Ambos legibles, paginación, centro y aviso no oficial |
| L12 | Reiniciar y comprobar datos | Configuración, resultados e informes conservados |

No reutilizar credenciales entre perfiles. Crear otra cohorte pequeña para comprobar supresión. Comparar puntuaciones con cálculo manual previamente anotado.

## Comprobaciones adicionales del esquema 0063

- E2 y E3. Previsualizar una copia de grupos entre dos cursos y verificar que no modifica el destino hasta confirmar. Probar altas colectivas, rechazo de duplicados y revocación de sesiones tras cambiar permisos.
- E4. Abrir la guía en dos pestañas. Guardar en una, editar en la otra y comprobar que el aviso de conflicto protege la primera versión. Descargar la copia privada de la segunda y recuperarla en una guía de prueba. El archivo incluye soluciones. No adjuntarlo al registro de incidencias.
- E4. Guardar la visita al museo con las dos actividades. Tras una pérdida de confirmación, repetir el guardado sin editar y comprobar que solo existe un borrador con sus dos preguntas. Comprobar la papelera y la restauración independiente.
- E5. Comprobar que los modelos A, B y C conservan preguntas y recursos. Programar dos grupos y verificar que ambos siguen cerrados. Probar las dos plantillas con sus cuentas ficticias.
- E6 y E7. Escalonar las entregas y comprobar que la supervisión distingue los puestos activos de los entregados en cada aula.
- E10. La prueba con Ollama real se aplaza por decisión del titular. Mantenerla pendiente y documentar por separado la corrección manual con la integración desactivada.

## Revisión visual y accesibilidad

| ID | Actuación | Resultado esperado |
|---|---|---|
| V01 | Inicio, admin y espacios docentes en claro/oscuro | Texto y controles legibles |
| V02 | Clásica y moderna a 1366x768 y 1920x1080, además de ventana estrecha | Sin recortes que impidan responder o entregar |
| V03 | Navegar con Tab, Shift+Tab, Enter y Espacio | Foco visible, orden comprensible, sin trampas |
| V04 | Zoom 200 % y lector de pantalla (Narrador/NVDA u otro disponible) | Etiquetas, instrucciones, errores y estados comprensibles |
| V05 | Audio y recursos con alternativa textual | Controles accesibles según tipología; registrar barreras |
| V06 | Abrir PDF y DOCX en visor y Word/compatible | Tablas, saltos, caracteres y acciones completos |

Registrar navegador y lector utilizados. No declarar conformidad WCAG integral a partir de este ensayo. Guardar capturas sintéticas sin contraseñas ni códigos.

## IA opcional — ensayo separado

En equipo autorizado con Ollama instalado: comprobar ollama list, elegir modelo instalado y seguir AI_SETUP.md, usando los cuatro archivos Compose (base, HTTPS, alumnado, IA). Activar ambos indicadores solo para comprobar corrección. Usar respuesta, pregunta y rúbrica sintéticas. Registrar modelo y versión, si se obtiene propuesta válida, latencia, revisión humana, rechazo y aceptación/modificación. Verificar que la nota no cambia hasta confirmación. Desactivar ambos indicadores y recrear backend; comprobar corrección manual. Si Ollama no responde o devuelve estructura inválida, registrar fallo, no sustituir por mock ni habilitar en uso real.

## Registro de resultado

Para cada ID: esperado, observado, estado (superado/fallido/bloqueado/no ejecutado), evidencia redactada, incidencia y responsable. No incluir identificadores reales. Los resultados se incorporan al acta solo después de observación. No borrar volúmenes para resolver fallos; detener con stop y consultar BACKUP_RESTORE.md.

Este protocolo no autoriza publicación, cambio de licencia, despliegue institucional ni tratamiento de datos reales.

## Matriz consolidada E1–E12 y seguimiento

Los bloques siguientes complementan los ensayos L/V/IA anteriores; no sustituyen sus evidencias. Comprobar capacidades reales de la candidata, registrar como no aplicable únicamente con justificación y aprobación. No deducir aceptación de un bloque a partir de otro.

| Bloque | Ensayo mínimo y evidencia | Estado comunicado |
|---|---|---|
| E1 | L01; arranque BAT, salud, versión y dos portales HTTPS | Pendiente |
| E2 | L02–L03; configuración, catálogo, mantenimiento y recuperación | Pendiente |
| E3 | L04; activación, asignación, denegaciones, revocación y cierre | Pendiente |
| E4 | L05; banco, estímulos, medios, rúbricas, importaciones compatibles y rechazo atómico | Pendiente |
| E5 | L05–L07; modelos publicados, campaña, convocatorias, plantillas y credenciales | Pendiente |
| E6 | L07 y V02–V05; navegación, guardado, reconexión, entrega y aislamiento | Pendiente |
| E7 | L07–L09; asistencia, supervisión, tiempos individuales, escucha e incidencias | Pendiente |
| E8 | L09; corrección automática/manual/agrupada, tareas, validación y reapertura | Pendiente |
| E9 | L10–L11; indicadores, supresión, comparabilidad, informes PDF/DOCX y mejora | Pendiente |
| E10 | Ensayo IA separado; modelo real, propuestas, revisión humana y continuidad sin IA | Pendiente |
| E11 | L12; respaldo, restauración aislada, actualización y persistencia | Pendiente |
| E12 | V01–V06 y revisión de seguridad, privacidad y calidad | 42/42 declaradas correctas; entorno y SHA no verificados independientemente |

### Registro central de incidencias

Por cada incidencia: ID, bloque, SHA, entorno, pasos reproducibles, esperado, observado, gravedad, evidencia sin secretos, estado, responsable y revisión de corrección. P0 (pérdida de datos o seguridad grave) y P1 (función esencial inutilizable) bloquean publicación; P2 requiere aceptación expresa; P3 puede documentarse; P4 es propuesta de mejora. No hay incidencias comunicadas en E12; E1–E11 aún carecen de resultados comunicados.

### Puerta de salida

Confirmar revisión ensayada, cerrar pruebas esenciales y defectos bloqueantes, revisar evidencias y limitaciones, decidir licencia y derechos de distribución, obtener autorización explícita de publicación. Para uso institucional, además DNS/TLS/ACL, conservación, custodia, autorización de tratamiento y revisión de privacidad. Mantener sin etiqueta, release ni fusión mientras no exista autorización. El acta CANDIDATE_ACCEPTANCE_RECORD.md conserva resultados declarados y evidencia automatizada.

### F4.13 · Revisión de presentación del 14 de diciembre de 2026

Ensayo local en Chromium con datos sintéticos y PostgreSQL desechable. Se midieron 30 vistas a 1366 × 768, 1920 × 1080 y 390 × 844. La portada, el escritorio, Gestor y sus 13 apartados, los otros cuatro espacios docentes y las diez vistas administrativas no presentaron desbordamiento horizontal de página. Para la navegación administrativa se simuló el indicador de instalación configurada.

En el portátil, el área de trabajo de Gestor empezó a 164 px del borde superior frente a los 348 px iniciales. Con 25 registros, la altura de la página del banco de preguntas pasó de 8119 a 4036 px. Los valores dependen de la tipografía, del contenido y del navegador.

Para repetir la comprobación, abra Mis borradores, Historial de modelos y Previsualizar desde Biblioteca multimedia. Compruebe el acceso por teclado, el cierre con Escape, el retorno al control de origen y el desplazamiento interior en móvil. Compruebe la cancelación antes de eliminar un borrador de ensayo. En la plantilla clásica, revise la primera pregunta, el reloj inferior y las estadísticas plegables con zoom y contraste elevado. En la moderna, revise el reparto de columnas. La revisión local no sustituye la aceptación del centro.

## Comprobación de simulacro completo con datos ficticios

Desde el gestor de la muestra, abrir Exámenes → Simulacro completo. Revisar una serie con Inglés en modo moderno y una con Francés en modo clásico, alternando los dos modelos de Matemáticas. Verificar los siguientes puntos y registrar el SHA y el navegador.

- Seis partes de 30 minutos, con 10 preguntas distintas en cada una. Ninguna sesión se abre al crear los borradores. Al repetir la misma elección se recuperan los mismos identificadores.
- El inventario inicial permanece en 100 preguntas. La parte de Matemáticas que continúa la unidad central conserva los recursos. Escuchar en aula el audio de las primeras partes de Lengua e idioma y confirmar que la segunda parte no ordena escucharlo.
- Contrastar en el constructor las referencias curriculares, la solución y la rúbrica de cada actividad con el equipo docente. Registrar tiempos observados en el ensayo. La existencia de códigos no implica conformidad normativa.
- Comprobar la ampliación por plaza y su independencia de la siguiente parte. Verificar lectura, teclado y contraste en ambas plantillas y en el dispositivo previsto.
