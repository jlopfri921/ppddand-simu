# F5.04d — Análisis, informes y privacidad

Base bffc037029c5aca6e302f52979d535303d8c7fe2. Inspección estática de correction.py, sin pruebas dinámicas nuevas.

- analysis/leadership autorizan análisis institucional agregado; results/leadership autorizan informes. El catálogo incluye convocatorias cerradas del centro, no solo las propias. No equivale a acceso de corrección individual.
- Las comparaciones mantienen versión de examen fija y convocatorias separadas. Los informes comparativos restringen curso, nivel, materia y validación.
- MIN_AGGREGATE_SIZE=5. aggregate_snapshot suprime recuentos, porcentajes y media cuando una celda complementaria no vacía es menor de cinco o el grupo es menor de cinco. Distribuciones con celdas pequeñas se ocultan; mediana y dispersión requieren al menos diez valores y distribución no suprimida.
- competency_snapshot e item_analysis_snapshot incluyen supresión complementaria entre indicadores relacionados. No devuelven registros de participantes.
- Borradores: owner_id en lista, detalle, modificación y borrado. Exportaciones PDF/DOCX reutilizan detalle autorizado, exigen revisión esperada, registran evento de auditoría y no-store. Destinatario es metadato, no permiso ni envío.
- report_draft_content reconstruye estadísticas en servidor y verifica evidencia contra versión calculada.

## Riesgos pendientes
REP01: supresión de celdas no garantiza anonimización frente a conocimiento auxiliar, diferencias entre consultas históricas o cohortes solapadas. Revisar inferencia longitudinal y alcance institucional.
REP02: borradores persistidos conservan una instantánea; revisar retención y exportación tras cambios en resultados o política de privacidad. No afirmar que revisión del borrador implica actualidad de resultados.
REP03: campos de texto libre en informes y planes pueden contener identificadores introducidos manualmente. Revisar aviso, minimización y revisión humana; no confiar solo en supresión numérica.
REP04: verificar que PDF/DOCX no reintroducen datos suprimidos, incluidos gráficos, tablas y metadatos. Los documentos descargados quedan fuera de revocación del servidor.
REP05: comprobar que roles exclusivos de análisis/informes no acceden a endpoints de corrección individual y que otro titular no accede a borradores.

## Aceptación
D01: grupos de 0–4; D02: complementos pequeños con grupo mayor; D03: distribuciones pequeñas y mediana/dispersion; D04: indicadores competenciales y unidades relacionados; D05: comparación fija y validada; D06: dos titulares de informes, lectura/edición/borrado/exportación ajenos denegados; D07: revisión desactualizada; D08: PDF y DOCX preservan supresión; D09: revisión de texto libre y retención; D10: roles separados. Registrar resultados y SHA. No declarar anonimización ni conformidad normativa. S02 y S08 siguen abiertos.
