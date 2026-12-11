# Estado 0.1.0-dev
Infraestructura inicial en desarrollo. PostgreSQL privado, API de salud y catálogo de espacios, frontend informativo. No hay autenticación ni operaciones sobre datos personales. No exponer fuera de localhost hasta completar seguridad y HTTPS.
## Arranque
Copiar .env.example a .env y sustituir POSTGRES_PASSWORD por un secreto aleatorio. Ejecutar docker compose up --build -d. Abrir http://127.0.0.1:8080. Consultar docker compose logs si falla.
## Pendientes
Migraciones Alembic, configuración institucional, bootstrap admin restringido, recuperación PDF, docentes, convocatorias, motor de pruebas, corrección, contenidos, análisis y ayuda.

## A2 — Persistencia
Migración 0001: institución, cursos académicos, materias/idiomas y grupos de hasta 33 plazas. Catálogo precargado LEN/MAT/ENG/FRA. Sin datos reales ni endpoints públicos de escritura. La administración editable queda bloqueada hasta implementar autenticación y bootstrap seguro. CI pendiente de validación.
