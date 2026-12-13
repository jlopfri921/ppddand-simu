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

## Alcance autorizado y revisión F7.06.06e (2026-12-13)

La modalidad inicial autorizada por el titular es código fuente y recetas de construcción local, no imágenes precompiladas. La tabla anterior es histórica: el manifiesto backend/requirements.txt de `bb037410033de35a93bc2fdbcbed79075ca77e18` incluye además Pillow 13.0.0 y openpyxl 3.1.5. No se asigna a openpyxl una licencia basándose en el inventario histórico que no lo recoge; verificar el inventario actualizado y sus dependencias transitivas. Se conservan las obligaciones de avisos de materiales efectivamente incorporados al paquete fuente; las obligaciones de binarios e imágenes se mantienen abiertas para la modalidad diferida. La descarga directa de dependencias durante la instalación no equivale por sí sola a redistribución de esos binarios por el proyecto.

[Source package checks 49167052480](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167052480) superó 7/7 pasos para `bb037410033de35a93bc2fdbcbed79075ca77e18`, incluidos cuatro grupos de pruebas y verificación de ZIP y SHA-256. El documento de avisos es obligatorio en el paquete; su presencia no demuestra suficiencia jurídica. No se conservó el ZIP como artefacto descargable. Se solicita una nueva auditoría de dependencias con identificación del commit y comprobación de huellas de evidencias. No cerrar los avisos pendientes hasta revisar sus resultados y textos originales.

## Inventario actualizado — 2026-12-13

[Dependency inventory 49167498619](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167498619), commit `29912efe2d2ea8853cefeca582080f5ceb3b1426`: ejecución superada; 52 registros instalados, 51 con avisos localizados, 59 archivos de aviso verificados, cero registros sin metadatos declarados y cero dependencias npm de producción sin evidencia. Se verifica asimismo commit.txt mediante SHA-256. Openpyxl 3.1.5 declara MIT; Pillow 13.0.0 MIT-CMU; ReportLab 4.4.0 sigue con declaración BSD genérica. Sigue pendiente el aviso de @esbuild/linux-x64 0.25.12. Evidencias conservadas temporalmente en el artefacto dependency-inventory; no se han revisado individualmente todos los textos. No equivale a aprobación de distribución.

## F7.06.06g — Evidencia upstream de esbuild

Se ha recuperado el texto MIT original de [esbuild v0.25.12](https://github.com/evanw/esbuild/blob/v0.25.12/LICENSE.md), blob Git `2027e8dcf3787f5aac9fcd835e2b80cb75a39211`, coincidente en versión con @esbuild/linux-x64 0.25.12 del inventario. Se conserva íntegro a continuación como evidencia de procedencia upstream. No se afirma que el paquete npm de plataforma contenga dicho archivo ni que este texto cubra por sí solo todos los componentes incorporados al binario. Mantener el registro de aviso ausente en el paquete instalado y verificar alcance efectivo antes de distribuir binarios. La modalidad fuente no incluye node_modules por diseño.

```text
MIT License

Copyright (c) 2020 Evan Wallace

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
