# F5.04a — Inventario de autorización

Base 8b8cd6ea0510e408d0931c31714a58bc6eae41e5. Inspección estática de los 15 routers registrados en app.py; el recuento de decoradores identifica 215 rutas, excluye rutas públicas de app.py y no sustituye inventario dinámico de FastAPI.

| Módulo | Rutas | Guardia localizada |
|---|---:|---|
| security | 4 | require_admin en me, login/status/logout con contrato propio |
| institution | 15 | require_admin en router |
| teachers | 9 | require_admin, require_teacher y ciclo de autenticación |
| convocations | 44 | manager; reader manager/applicator |
| exams | 22 | manager |
| profile_management | 7 | manager |
| student | 12 | validación de sesión dentro de funciones |
| correction | 38 | manager, reader manager/corrector, corrector, analyst analysis/leadership, report_reader results/leadership |
| rubrics | 4 | manager |
| bank | 15 | manager |
| stimuli | 4 | manager |
| media | 9 | manager |
| campaigns | 8 | manager |
| ai_provider | 14 | manager |
| released | 10 | manager |

La presencia de Depends no acredita autorización de objetos. No se localizaron rutas docentes de negocio sin Depends en el patrón inspeccionado; activate/login/logout son excepciones esperadas. Revisar guardas internas, rutas públicas y contratos de sesión por separado.

## Criterios de auditoría

- Administración independiente; leadership no implica administrador ni manager.
- Gestor: distinguir catálogos compartidos autorizados de borradores y convocatorias propias.
- Aplicador: solo convocatorias asignadas; revisar temporización, asistencia, incidencias, audio, credenciales y exportación. reader no equivale a acceso universal.
- Corrector: asignación de convocatoria y tarea/participante cuando proceda; revisar cambios de puntuación, validación, reapertura y propuestas IA.
- Analista/dirección: resultados agregados, sin acceso individual implícito.
- Informes/dirección: titularidad de borradores, revisión esperada, exportación y borrado. Destinatario no concede acceso.
- Alumnado: sesión vinculada a participante y convocatoria, sin acceso docente ni claves de soluciones.
- Revisar combinaciones de roles y cambios concurrentes, no solo perfiles simples.

## Plan de pruebas
F5.04b administración y gestión: acceso anónimo, rol incorrecto, titularidad y operaciones críticas.
F5.04c aplicación/corrección: asignación, tareas, retirada de permisos y operaciones fuera de estado.
F5.04d análisis/informes: minimización, grupos pequeños, borradores ajenos y exportación.
F5.04e controles por objeto: identificadores cruzados, versiones, recursos, pertenencia a convocatoria y curso.
F5.04f regresión HTTP y decisión de aceptación en SHA definitivo.

No se declaran vulnerabilidades confirmadas ni pruebas nuevas ejecutadas. Mantener abiertos AUTH02–06 y S02. No modificar main ni publicar.
