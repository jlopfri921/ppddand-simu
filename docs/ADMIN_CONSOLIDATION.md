# F4.12 — Administración general

Auditoría estática de Admin.tsx, AdminTeachers.tsx e institution.py, 2026-12-13.

## Existente
- Cuenta técnica independiente, instalación y recuperación desde consola.
- Menú lateral plegable, panel de control, centro, cursos, grupos, materias, profesorado, capacidad y mantenimiento.
- Configuración institucional con nombre, código, localidad, provincia y correo.
- Alta de cursos y activación exclusiva mediante bloqueo transaccional; formato curso 2026-2027.
- Grupos ficticios por curso y nivel, reclasificación protegida y capacidad autorizada.
- Alta de materias e idiomas; búsqueda.
- Alta docente con código de activación privado, filtros, perfiles combinables, revocación de sesiones al guardar permisos.
- API institucional protegida por require_admin y auditoría de mutaciones.

## Carencias y consolidación
1. Agrupar navegación por funciones, mejorar accesibilidad y diseño responsive, conservar separación del portal alumno y gestión docente.
2. Separar configuración guardada de edición local; evitar pérdida de cambios por recarga y navegación. Revisar tratamiento de errores de carga y expiración de sesión (actualmente se silencia cualquier error de load inicial).
3. Confirmar activación de curso cuando cambie el contexto operativo; conservar histórico y no trasladar convocatorias automáticamente.
4. Filtrar grupos por nivel; mejorar alta múltiple con prevalidación, sin datos reales de alumnado.
5. Gestionar materias activas e inactivas sin romper referencias históricas. Revisar permisos para cambios de perfiles y evitar cambios no guardados en otros docentes.
6. Inventariar importadores y exportadores existentes antes de crear duplicados. No ofrecer cargas arbitrarias de SQL ni operaciones de recuperación desde la web.
7. Diagnóstico administrativo de solo lectura y sin secretos; mantener copias y recuperación en consola.
8. Validar permisos de servidor, sesión expirada, concurrencia, navegación, instalación limpia, accesibilidad y regresiones.

La auditoría no supone aceptación técnica. Las incidencias de F4.09–F4.11 y del portal alumnado permanecen abiertas. No se modifican main ni releases.
