# F4.11 — Informes y exportaciones institucionales

## Inventario comprobado en el código
- Catálogo de convocatorias cerradas y destinatarios (dirección, ETCP, Claustro, departamento y otro autorizado).
- Vista previa con lectura consistente de estadísticas y referencias curriculares, estado de validación y advertencia de simulación no oficial.
- Borradores versionados y actuaciones vinculadas a evidencias mediante token; recalculado de evidencia al guardar.
- Exportación PDF (ReportLab) y DOCX editable (OOXML), contenido compartido mediante render_report_content, pie no oficial y numeración.
- Descarga por revisión explícita y registro de exportación en auditoría.
- Supresión de indicadores protegidos, sin exportar tokens de evidencia en documentos.

## Consolidación
1. Incorporar contexto académico e identificación del centro a la instantánea del informe, con compatibilidad con borradores antiguos.
2. Incorporar mediana, dispersión, participación, finalización y distribución respetando supresión; incluir preguntas/unidades solo bajo los mismos controles del servidor.
3. Mantener coherencia de contenido entre vista previa, PDF y Word; diferenciar no calculable, cero y dato protegido.
4. Mejorar jerarquía, tablas y gráficos accesibles, paginación y presentación A4; validar con documentos sintéticos multipágina y lectores reales.
5. Conservar destinatario y finalidad; no conceder permisos ni enviar informes automáticamente. No introducir datos personales.
6. Confirmar cambios de contexto cuando haya ediciones no guardadas; distinguir borrador guardado de cambios locales y revisión desactualizada.
7. Mantener planes de mejora como propuestas bajo responsabilidad docente; validar fechas y evidencias sin convertir una propuesta en aprobación.
8. Probar permisos, supresión complementaria, revisiones concurrentes, exportación de históricos, integridad de archivos, auditoría y ausencia de tokens internos.
9. No declarar aceptación hasta superar integración y verificación visual. Las incidencias abiertas de F4.09 y F4.10 siguen pendientes.

Auditoría estática inicial; no modifica el esquema ni los documentos generados.

## Auditoría de cierre F4.11.14 — 2026-12-13

Implementados en la rama: contexto institucional, selección de contenidos, resumen ejecutivo, estadísticas ampliadas, análisis de ítems/unidades, gráficos de barras PDF y tablas editables DOCX, comparación de convocatorias validadas, seguimiento declarado de actuaciones, estilos documentales y protección frente a cambios locales no guardados.

Evidencias CI: ejecuciones 49103702294 y 49103698155 superan arquitectura, temporización, recursos, compilación/arranque, privacidad de errores, matriz docente y consistencia OpenAPI; fallan en Verify packaged modules and scoring. La ejecución 49103570681 había superado las pruebas de cálculos, supresión y exportación con control de revisión, pero falló en la comparación textual de Word (línea 314). El commit ef44222 adapta esa comparación a celdas nativas y añade regresiones. Ejecuciones 49103856502 y 49103852117 todavía en curso al consultar. Instalación limpia 49103698163 superada; revisión de secretos y distribución de ef44222 superadas.

No se concede aceptación técnica. Pendientes: confirmar regresiones nuevas, integración Chromium completa, pruebas visuales PDF/DOCX multipágina y apertura en lectores reales, conflictos de edición y navegación interna. Los gráficos comparativos/evolutivos no están implementados en exportaciones; las comparaciones son textuales/tabulares. El historial recuperable de todas las revisiones no está implementado. El seguimiento de actuaciones es declarado, no una aprobación institucional. No hay publicación ni cambios en main.

F4.12 puede comenzar como inventario de administración sin dar por cerradas las incidencias anteriores. La aceptación de 1.0.0 exige resolverlas y registrar evidencias sobre una misma revisión candidata.
