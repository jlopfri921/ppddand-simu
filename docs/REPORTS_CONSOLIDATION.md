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
