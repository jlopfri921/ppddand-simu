# Consolidación del análisis estadístico y competencial (F4.10)

## Auditoría inicial

La implementación existente en backend/correction.py contiene aggregate_snapshot, competency_snapshot, analysis_catalog, analysis_comparison y el catálogo versionado de referentes. AnalysisDashboard.tsx y ReportsDashboard.tsx consumen estos servicios.

- La media global utiliza porcentajes individuales de evaluaciones completas y elegibles; no convierte ausencias o correcciones pendientes en ceros.
- La ponderación por unidad se conserva. Los modelos con competencias independientes sin política de agregación no reciben puntuación global.
- Las comparaciones separan convocatorias de una misma versión; no mezclan intentos repetidos.
- El análisis curricular permite referencias documentadas o estimadas por el docente; no representa una escala calibrada.
- La supresión de celdas pequeñas y complementarias debe mantenerse en todas las nuevas vistas, exportaciones y combinaciones de filtros. No garantiza por sí sola anonimización.
- El estado validado/provisional identifica la situación de la corrección; no acredita carácter oficial.

## Riesgos y requisitos de consolidación

1. Incorporar curso académico, nivel educativo, materia y grupo al catálogo; diferenciar datos históricos sin clasificación.
2. Identificar series temporales mediante el identificador de grupo y curso, no únicamente por el nombre del grupo. No inferir seguimiento del mismo alumnado.
3. Definir denominadores y criterios de inclusión para cada indicador de pregunta, unidad y competencia. Diferenciar omitida, incorrecta y pendiente.
4. Aplicar supresión complementaria y revisión del riesgo de reconstrucción antes de añadir distribuciones, filtros cruzados o desgloses por ítem.
5. Conservar la versión inmutable del examen y evitar comparar escalas incompatibles. Los referentes externos no habilitan equivalencia automática.
6. Diferenciar resultados provisionales y validados en cada vista y en las exportaciones.
7. Probar modelos ponderados, competencias independientes, ausencia de entregas, puntuación cero, muestras pequeñas y correcciones incompletas.
8. Probar permisos y respuestas sin datos individuales en espacios de análisis e informes.
9. Verificar rendimiento del catálogo y comparaciones con datos sintéticos representativos antes de aceptar el bloque.
10. Mantener pendientes de aceptación las incidencias de integración de F4.09 hasta que existan ejecuciones satisfactorias.

## Estado

Auditoría estática inicial; no acredita ejecución de pruebas ni aceptación de la versión. No cambia el esquema ni los cálculos existentes.
