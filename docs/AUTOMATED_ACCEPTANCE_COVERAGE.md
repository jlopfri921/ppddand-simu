# Cobertura de aceptación automatizada — F7.06.01

Inventario de pruebas en `6155cff363dcb44b9e523b9d8d55fea94452bc9c`. 25 archivos bajo tests; revisión de nombres, pasos CI y aserciones seleccionadas, no medición de cobertura de código. Evidencia: CI 49142042593 y workflows de instalación/recuperación del SHA 12eb475. No sustituye aceptación manual.

| Bloque | Evidencia automatizada | Pendiente prioritario |
|---|---|---|
| E1 | candidate-install, installer-checks, health, migraciones | Ejecución real BAT Windows, confianza CA |
| E2 | candidate_admin, test_admin_concurrency | Recorrido administrativo visual completo |
| E3 | test_teacher_roles, test_teacher_concurrency, security_flow | Recorrido de cada perfil en navegador |
| E4 | test_import_boundaries, test_import_roundtrip, test_media_boundaries, test_private_preview | Importación mediante interfaz con plantillas compatibles |
| E5 | security_flow, candidate_admin, test_timing | Recorrido de creación y publicación en interfaz |
| E6 | test_student_ingress, test_distinct_hosts, browser_recovery, security_flow | Navegación real de ambos temas, reconexión y entrega en navegador |
| E7 | test_timing, security_flow, candidate_admin | Supervisión simultánea desde interfaz y escenarios de aula |
| E8 | question_scoring, browser_grouped, security_flow | Contraste manual y recorrido completo de corrector |
| E9 | security_flow, candidate_admin: supresión, comparaciones, PDF/DOCX, revisiones y acciones | Inspección visual de documentos y gráficos; no presumir equivalencia oficial |
| E10 | ai_provider, ai_persistence: inferencia determinista | Ollama real y revisión pedagógica |
| E11 | database-recovery, database-upgrade, candidate_admin | Restauración práctica Windows y custodia institucional |
| E12 | browser_recovery: contraste computado, teclado, responsive, tema; seguridad API y redes | Accesibilidad integral, red institucional; 42/42 declaradas por usuario, sin verificación independiente |

## Hallazgos

- candidate_admin incluye ensayo sintético de 60 participantes en dos grupos, hasta 30 trabajadores concurrentes, y aserciones de medias y persistencia. No es una prueba de capacidad institucional.
- security_flow incluye exportaciones PDF/DOCX multipágina, supresión, permisos, revocación y minimización de credenciales en auditoría. Evitar duplicar estas pruebas sin una razón.
- candidate_admin conserva una aserción literal 0054 en un bloque de restauración: comprobar condiciones de ejecución y vigencia antes de modificar; el workflow independiente de recuperación acredita esquema 0061 en la candidata.
- Prioridad siguiente: inspeccionar pruebas de navegador y añadir recorrido estudiantil real en Chromium para ambas plantillas y entrega si falta, reutilizando fixtures sintéticas. Después ampliar carga con límites explícitos y sin prometer capacidad de producción.

E1–E11 permanecen sin aceptación manual comunicada. No publicar, etiquetar ni fusionar. Mantener congelación funcional y limitar cambios a pruebas salvo defecto demostrado.
