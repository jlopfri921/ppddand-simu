# F5.06g — Evidencias y puertas de aceptación

Consulta de workflows push realizada el 13-12-2026. Estados observados, no predicción.

| Commit | CI | Otros workflows |
|---|---|---|
| c9ea80a | 49115748083 success | secretos, recursos y recuperación success |
| fd96aeb | 49115820496 success | secretos, recursos y recuperación success |
| a5a3eb3 | 49115963837 success | secretos, recursos e instalación limpia success |
| 0ab5543 | 49116130560 success | secretos, recursos e instalación limpia success |
| 0687bcc | 49116449407 in_progress | secretos, recursos e instalación limpia success |
| 57339d0 | 49116582461 in_progress | secretos y recursos success; instalación 49116582522 in_progress |
| 40b9ff0 | 49116671406 in_progress | secretos y recursos success |

Total: 23 success, 4 in_progress. Los resultados se refieren a los SHA consultados, no a una certificación global ni a una instalación institucional.

## Puertas abiertas
- AUTH02–05: limitación de autenticación y revocación concurrente; AUTH06: separación real de redes.
- COR01: decidir política de reparto exclusivo frente a colaborativo. No cambiar semántica sin aprobación.
- S04/S06: completar pruebas de estructuras, archivos malformados y límites extremos; revisar resultados de los commits de pruebas específicos.
- S08: aprobar tratamiento, retención y custodia externa; no hay purga automática implementada.
- S09: verificar eventos de auditoría nuevos, protección y conservación.
- IA: aislamiento del proveedor, revisión humana y límites por proceso; validar CI del control de edición.
- S07/S10: DNS, TLS, ACL, restauración independiente y aceptación en infraestructura real.
- S11: revisar dependencias y evidencias de escaneo en F5.07.

No declarar F5 cerrado ni publicar 1.0.0 con puertas críticas abiertas. Sin modificaciones funcionales en esta actuación. Mantener rama feature/initial-architecture.
