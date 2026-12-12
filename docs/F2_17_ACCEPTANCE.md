# F2.17 — Expediente de aceptación

Estado: candidato en validación. No constituye aprobación de producción.
Base evaluada: 5c45706b2d382c86ab633e4277f47767f380e302.
Rama: feature/initial-architecture; PR #1.

## Evidencias verificadas
- CI #964: motor documental común PDF y DOCX.
- CI #966: exportaciones HTTPS, titularidad y revisiones.
- CI #968: informes extensos y paginación.
- CI #970: separación de perfiles institucionales.
- CI #974: auditoría de exportaciones.
- CI #975–976: revocación de sesiones.
- CI #979–980: privacidad de comparaciones temporales.
- CI #983–984: candidata 997c24f, anterior a los últimos cambios de navegador y presentación Word.

## Matriz de aceptación
| Bloque | Criterio | Evidencia o condición pendiente |
|---|---|---|
| 01–06 | Estadísticas, grupos, materias, competencias y evolución descriptiva | Pruebas existentes; confirmar CI final |
| 07 | Referentes externos e ISEC | Verificar alta, revisión, permisos y ausencia de equivalencias oficiales automáticas |
| 08–09 | Informes y plan de mejora | Pruebas HTTPS; confirmar recorrido Chromium |
| 10 | PDF y DOCX | CI anteriores positivas; confirmar nuevos estilos y regresiones; revisión visual pendiente |
| 11 | Privacidad y permisos | Pruebas HTTPS positivas hasta #984; aceptación institucional pendiente |
| 12 | Integración final | CI de la candidata definitiva, revisión visual y registro de incidencias |

## Puertas de cierre técnico
1. Confirmar CI satisfactoria de la revisión definitiva, incluidos los escenarios Chromium y regresiones documentales; no sustituirla por resultados de commits anteriores.
2. Verificar de forma explícita los referentes estadísticos y sus restricciones.
3. Abrir informes sintéticos PDF y DOCX de una y varias páginas, revisar encabezados, pies, saltos, caracteres españoles, contenido editable y ausencia de truncamiento. Registrar aplicación y versión. No certificar Microsoft Word a partir de una prueba XML.
4. Resolver incidencias bloqueantes y repetir pruebas afectadas.
5. Conservar evidencia de resultados y decisión de aceptación. Mantener main y publicación sin cambios hasta autorización.

## Límites de uso real
Los resultados son del simulador, no de la evaluación oficial. Los referentes declarados no constituyen una escala equiparada. La supresión de celdas no garantiza anonimización. Las comparaciones longitudinales y archivos descargados presentan riesgos residuales. Los plazos de conservación, copias de seguridad y gestión de cuentas desactivadas requieren decisión institucional; véase REPORT_DATA_LIFECYCLE.md. La validación técnica no acredita por sí sola conformidad normativa.

## Decisión
Pendiente. Las ejecuciones #985–990 estaban en curso al preparar este expediente. No se autoriza cierre, fusión ni publicación por este documento.
