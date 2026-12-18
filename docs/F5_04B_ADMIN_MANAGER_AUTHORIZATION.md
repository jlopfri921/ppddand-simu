# F5.04b — Administración y gestión docente

Base aac7ee82c00a42f96a0300d416b2753151c81bad. Auditoría estática de institution.py, teachers.py, exams.py, campaigns.py, convocations.py, profile_management.py, bank.py, rubrics.py, stimuli.py y media.py. No prueba dinámica.

| Control | Evidencia localizada | Pendiente |
|---|---|---|
| Administración institucional | Depends(require_admin) en router completo | Regresión de todas las operaciones con roles incorrectos |
| Alta y permisos docentes | Dependencias administrativas por endpoint, revocación de sesiones | Autorización de operaciones concurrentes AUTH05 |
| Borradores de examen | owner_id en lista, lectura, edición, exportación, borrado y finalización; revisión optimista | Pruebas con dos gestores |
| Campañas y series | owner_id en lista, detalle y roster | Cruces de identificadores grupo/serie |
| Convocatorias | created_by en edición y cancelación, owned_draft en selección de versión | Pruebas de estados y titularidad |
| Preguntas, rúbricas, estímulos | owner_id en revisiones | Confirmar contrato de lectura compartida |
| Perfiles | owner_id en revisión | Revisar transiciones y aprobaciones |
| Modelos de examen | Banco compartido de gestores explícito en create_next_composite; control de versión | Confirmar alcance de colaboración y publicación |
| Revisión multimedia y preguntas | Separación autor/revisor; asignación de revisión de preguntas cuando existe | Pruebas de asignación y revisión ajena |
| Publicación | Transiciones, revisión esperada, gestor distinto del solicitante para aprobación/devolución, bloqueantes de contenido | Confirmar quién puede iniciar, publicar o archivar modelos compartidos |

## Distinción importante
Los catálogos y versiones compartidos no se deben convertir unilateralmente en recursos privados. En cambio, los borradores, campañas y convocatorias propias exigen titularidad. La lectura de detalle de preguntas, versiones de rúbricas y modelos no filtra por propietario en los puntos inspeccionados; confirmar que este alcance es intencional y no incluye datos privados. No se ha demostrado una fuga ni un acceso indebido.

## Casos de aceptación
B01 administración denegada para cada rol docente y combinaciones; B02 alta y cambios de permisos solo admin; B03 segundo gestor no lee, edita, exporta, publica ni borra borrador privado ajeno; B04 segundo gestor no cambia convocatoria o campaña ajena; B05 revisiones de preguntas/rúbricas/estímulos ajenos denegadas; B06 catálogo compartido accesible solo a gestores y revisiones históricas intactas; B07 aprobación propia denegada y revisión asignada respetada; B08 cambios concurrentes de versión rechazados; B09 revocación y ausencia de efectos no autorizados. Todos pendientes de ejecución específica en candidata definitiva.

No modificar la política de colaboración sin confirmar alcance. F5.04c revisará aplicación y corrección por asignación. S02 sigue abierto. No modificar main ni publicar.
