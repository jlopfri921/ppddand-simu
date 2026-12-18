# F5.04c — Aplicadores y correctores

Inspección estática de convocations.py y correction.py en base e9bb04301960ad748dc75fe8e8eb79767cb87a91. Sin pruebas dinámicas nuevas.

## Aplicación
Las dependencias reader admiten manager/applicator; accessible y supervision_access comprueban titularidad del gestor o asignación del aplicador y estado de convocatoria, bajo bloqueo de fila. Edición, plantilla, generación de credenciales y asignación de aplicadores requieren manager propietario. Cierre, supervisión, temporización, asistencia, incidencias y recuperación revisados a nivel de guardas principales. Revisar individualmente delegaciones de audio y exportaciones en F5.04e.

## Corrección
access comprueba titularidad del gestor o asignación del corrector. Asignación de correctores, distribución de tareas, validación y reapertura requieren gestor propietario. manual_question y grouped_question verifican convocatoria cerrada y existencia del elemento. La IA exige adicionalmente corrector activo y asignado.

Hallazgo COR01: correction_tasks distribuye trabajo, pero manual_question y grouped_question no consultan dicha tabla. Por tanto la asignación de tarea es actualmente organizativa y no una restricción de acceso individual. No confundirla con la asignación de convocatoria, que sí es una restricción. list_tasks, results y correction_history tienen alcance de convocatoria para correctores asignados. Confirmar política: colaboración dentro de convocatoria frente a reparto exclusivo. No imponer exclusividad sin definir sustituciones, revisión de discrepancias y acceso a tareas ya corregidas. Si se adopta exclusividad, aplicar a lectura, escritura, propuestas IA y listados coherentemente, preservar acceso del gestor propietario y modo compartido; comprobar mezclas de roles.

COR02: ai_assigned_question bloquea docente antes de convocatoria; revisar orden de bloqueos con asignaciones y cambios de permisos. No se afirma interbloqueo demostrado.
COR03: guardas de sesión en conexión separada de transacción de negocio; revisar revocación concurrente AUTH05.

## Aceptación pendiente
C01 aplicador no asignado no accede a convocatoria ni audio; C02 aplicador asignado no genera credenciales ni cambia plantilla; C03 participante ajeno rechazado; C04 corrector no asignado no lee ni modifica respuestas; C05 corrector no valida/reabre; C06 reparto compartido y exclusivo según política aprobada; C07 IA sin corrector activo denegada; C08 revocación concurrente; C09 protección de estados y revisiones. Usar datos ficticios. Mantener S02 abierto. No modificar main ni publicar.
