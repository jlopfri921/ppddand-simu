# F5.06f — Ciclo de vida y conservación

Propuesta técnica pendiente de aprobación institucional. No activa borrados ni fija plazos legales. Referencias internas: BACKUP_RESTORE.md, F5_06A_DATA_MINIMIZATION.md.

| Categoría | Inicio del cómputo propuesto | Acción al vencer el plazo aprobado |
|---|---|---|
| Sesiones y activaciones | Caducidad o revocación | Eliminar registros inutilizables según política |
| Tarjetas y correspondencia nominal externa | Fin de aplicación y resolución de incidencias | Destrucción bajo control del centro |
| Respuestas, correcciones y propuestas IA | Cierre y validación de convocatoria | Revisar necesidad; eliminar datos individuales cuando proceda |
| Seudónimos de serie y asistencia | Fin de serie y revisión | Eliminar vínculos cuando no sean necesarios |
| Informes y planes | Fin de finalidad o revisión institucional | Revisar, conservar o eliminar |
| Estadísticas agregadas | Cierre de curso | Conservar solo si riesgo de identificación aceptable |
| Auditoría | Fecha de evento | Aplicar política específica de seguridad |
| Copias y exportaciones | Creación | Caducidad y eliminación conforme a política |

Cambio de curso no equivale a eliminación. No alterar resultados históricos por activar un nuevo curso. No considerar anónimos los agregados sin revisar riesgo de inferencia. Las copias contienen datos históricos: restaurar en aislamiento, aplicar de nuevo las decisiones de eliminación antes de reabrir, revocar sesiones históricas. Las descargas externas quedan bajo custodia del destinatario autorizado.

## Diseño futuro
Vista administrativa de inventario y simulación de candidatos a eliminación, con recuentos por curso, finalidad y estado, sin datos personales. Política inicialmente sin ejecutar; aprobación expresa del responsable, exclusión de convocatorias abiertas y retenciones autorizadas, revisión de dependencias, confirmación y auditoría sin contenido individual. Operación transaccional e idempotente. No ejecutar SQL destructivo hasta verificar esquema, dependencias, recuperación y autorización. No crear copias indefinidas para eludir eliminación.

## Aceptación
L01 cambio de curso preserva histórico; L02 sesiones caducadas no autentican; L03 previsualización no modifica datos; L04 convocatorias activas excluidas; L05 dependencias y retenciones respetadas; L06 borrado aprobado y repetición segura; L07 agregados conservados solo tras revisión; L08 restauración no reintroduce datos eliminados en servicio; L09 política cubre exportaciones y copias; L10 auditoría sin datos innecesarios. L03–L09 requieren implementación o procedimiento institucional antes de aceptación. S08/S10 permanecen abiertos. No se han ejecutado borrados ni pruebas nuevas.
