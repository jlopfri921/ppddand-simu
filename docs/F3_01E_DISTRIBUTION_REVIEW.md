# F3.01e — Revisión de licencias y distribución

Fecha: 2026-12-12. Estado: revisión parcial; no autoriza distribución.

## Fuentes contrastadas

- ReportLab 4.4.0: https://pypi.org/project/reportlab/4.4.0/ y https://docs.reportlab.com/developerfaqs/ confirman BSD; extraer license.txt del artefacto exacto antes de determinar SPDX y conservar avisos.
- Psycopg: https://github.com/psycopg/psycopg/ declara LGPL-3.0; el inventario del proyecto declara LGPL-3.0-only para 3.2.9. Verificar textos del artefacto exacto.
- Psycopg Binary 3.2.9: https://pypi.org/project/psycopg-binary/3.2.9/ y https://github.com/psycopg/psycopg/blob/master/docs/basic/install.rst. Incluye libpq; inventariar todas las bibliotecas realmente incorporadas y sus avisos.

## Condiciones de aceptación pendientes

1. Extraer textos y atribuciones de los paquetes exactos instalados y del bundle frontend; conservarlos en la distribución.
2. Inventariar licencias y procedencia de paquetes del sistema de las cuatro imágenes efectivas, incluidas bibliotecas de audio y PDF y etapas scratch.
3. Revisar obligaciones LGPL/GPL aplicables, disponibilidad del código fuente correspondiente y posibilidad de sustitución de bibliotecas según modalidad de distribución.
4. Separar derechos de recursos educativos, fuentes, audios e imágenes de la licencia de código.
5. Obtener decisión explícita del titular sobre licencia del código propio.
6. Verificar avisos y materiales de cumplimiento en artefactos finales vinculados a sus huellas; registrar aceptación antes de publicar.

No se modifica la licencia del código propio, no se certifica cumplimiento jurídico y no se autoriza redistribuir recursos oficiales ni imágenes de contenedor mediante este documento. Mantener el inventario existente en THIRD_PARTY_INVENTORY.md y BASE_IMAGES.md como evidencias complementarias.
