# Avisos de terceros / Third-party notices

Estado: borrador de cumplimiento, no apto como único documento de redistribución. Fecha: 2026-12-12.

PPDDAND-SIMU es un simulador educativo no oficial. Los componentes de terceros conservan sus licencias originales. Este documento no otorga derechos adicionales. La licencia del código propio se encuentra en LICENSE.

## Componentes principales

| Componente | Licencia declarada | Alcance |
|---|---|---|
| React, React DOM, Scheduler | MIT | Bundle frontend |
| Vite, esbuild, Rollup | MIT | Compilación |
| TypeScript | Apache-2.0 | Compilación |
| FastAPI, SQLAlchemy, Alembic, Pydantic, Argon2 | MIT | Backend |
| Uvicorn | BSD-3-Clause | Backend |
| Psycopg y Psycopg Binary 3.2.9 | LGPL-3.0-only | Backend; revisar bibliotecas incorporadas |
| ReportLab 4.4.0 | BSD (declaración genérica) | Backend; texto exacto pendiente de contraste |
| PostgreSQL | PostgreSQL License | Base de datos |
| Nginx | BSD-2-Clause | Frontend; revisar módulos |
| Caddy | Apache-2.0 | Gateway; revisar módulos |
| FFmpeg | LGPL/GPL según compilación | Backend; revisar configuración efectiva |
| Poppler | GPL, versión y condiciones exactas pendientes | Backend |

Lista orientativa, no exhaustiva. Consultar [inventario de dependencias](docs/THIRD_PARTY_INVENTORY.md), [imágenes base](docs/BASE_IMAGES.md) y [revisión de distribución](docs/F3_01E_DISTRIBUTION_REVIEW.md).

## Evidencias verificadas

- [Dependency inventory #5](https://github.com/jlopfri921/ppddand-simu/actions/runs/49023729686): 50 registros instalados, 49 con archivos de aviso localizados. Falta @esbuild/linux-x64 0.25.12, herramienta de compilación; verificar ausencia de su ejecutable en la imagen final y recuperar su licencia original.
- [Container inventory #34](https://github.com/jlopfri921/ppddand-simu/actions/runs/49023507870): 288 registros APK, 286 con licencia declarada; .postgresql-rundeps y .python-rundeps son agrupaciones pendientes de confirmación de procedencia. 35 archivos de aviso localizados; PostgreSQL y gateway sin archivos en las rutas examinadas. No implica ausencia de obligaciones.
- Los artefactos de CI son temporales. Antes de distribuir, conservar los textos originales y avisos completos, los inventarios y sus huellas vinculadas a la distribución exacta.

## Condiciones previas a la distribución

1. Incorporar los textos originales completos y atribuciones exigibles, incluyendo dependencias transitivas y bibliotecas binarias.
2. Resolver las obligaciones de código fuente correspondiente y sustitución de bibliotecas cuando proceda según GPL/LGPL y modalidad de distribución.
3. Revisar las licencias efectivas de paquetes del sistema, módulos y binarios de las cuatro imágenes.
4. Mantener separados los recursos educativos oficiales, audios, imágenes y modelos de IA externos. No se relicencian mediante este documento.
5. Decisión del titular registrada el 2026-12-13: Apache-2.0 para código propio; comprobar titularidad y exclusiones.
6. Verificar los materiales de cumplimiento del artefacto final y registrar aceptación antes de publicar.

Este índice provisional no sustituye los textos originales de licencias ni una revisión jurídica. No autoriza la publicación de imágenes Docker ni de recursos educativos.
