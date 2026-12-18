# Lista de aceptación de distribución — 1.0.0

Estado: abierta. No autoriza publicación ni constituye una certificación jurídica.

## Modalidades y condiciones

| Modalidad | Condiciones mínimas | Estado |
|---|---|---|
| Código propio y recetas de instalación | Licencia autorizada, avisos de archivos incorporados, revisión de recursos privados, CI y aceptación funcional | Pendiente |
| Imágenes Docker precompiladas | Lo anterior más avisos completos, fuentes correspondientes exigibles, inventario de binarios y revisión de capas | Pendiente; no publicar |
| Recursos oficiales | Permisos específicos y atribuciones; aprovisionamiento local separado por defecto | Excluidos del paquete público previsto |

## Evidencias de la candidata exacta

- Registrar commit, versión, modalidad, fecha y responsable de aceptación.
- Obtener inventarios de dependencias y contenedores de la misma candidata; comprobar sus huellas y conservar las evidencias fuera de la retención temporal de Actions.
- Verificar inventory/SHA256SUMS y license-evidence/review-index.json; revisar todos los registros marcados review_required. La ausencia de avisos npm de producción provoca fallo de la auditoría, pero el éxito no implica cobertura legal completa.
- Revisar avisos del bundle realmente generado y de las dependencias Python efectivas, incluidas bibliotecas binarias y paquetes del sistema. El inventario Python del entorno CI no equivale al contenido exacto del contenedor.
- Completar las fuentes y materiales exigibles conforme a SOURCE_COMPLIANCE.md, y verificar su disponibilidad si se distribuyen binarios.
- Comprobar RESOURCE_RIGHTS.md y auditorías de rutas Git e imágenes. Revisar también contenido, capas y exclusión de datos reales.
- Ejecutar CI integral, pruebas de instalación, recuperación y aceptación de la candidata. Registrar resultados y limitaciones.
- Obtener autorización expresa del titular para la licencia propia y para la publicación. No usar la mera existencia de este documento como aprobación.

## Referencias

- [Avisos de terceros](../THIRD_PARTY_NOTICES.md)
- [Revisión de distribución](F3_01E_DISTRIBUTION_REVIEW.md)
- [Cumplimiento de código fuente](SOURCE_COMPLIANCE.md)
- [Derechos de recursos](RESOURCE_RIGHTS.md)

Las comprobaciones de versiones previas son antecedentes, no sustituyen evidencias de la candidata final.

## Evidencia de integridad — F3.01e.07d

[Dependency inventory #6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025054216), commit d0378928d9fbe08519ee86145fec6fc190176908: 50 registros instalados, 49 con avisos localizados, 55 archivos verificados mediante SHA-256, cero registros sin metadatos declarados y cero dependencias npm de producción sin evidencia de aviso. Pendiente @esbuild/linux-x64 0.25.12 (compilación): recuperar texto original y confirmar alcance de distribución. El índice y SHA256SUMS son evidencia provisional, no un paquete definitivo de licencias.

[Resource distribution review #11](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025102501) y [Secret review #65](https://github.com/jlopfri921/ppddand-simu/actions/runs/49025102434) superadas para e76b16a75016dd7daca8f7211efec8f8b75d7417. CI general #1295 todavía sin conclusión confirmada. Mantener abiertas las obligaciones de fuentes correspondientes, avisos de las imágenes finales, licencia propia y aceptación de publicación. No son evidencias de una candidata única final.

## Propuesta de alcance de la primera versión — F3.01e.07e

Priorizar la instalación local mediante código y recetas Docker Compose, sin publicación de imágenes precompiladas ni incorporación de recursos oficiales al paquete. Esta propuesta requiere aceptación del titular y no concede licencia propia. La instalación local construye imágenes y descarga dependencias de terceros; comprobar qué componentes se entregan efectivamente en cada modalidad, incluidas las recetas y los archivos incorporados. No confundir aceptación funcional interna con autorización de redistribución.

| Puerta | Criterio | Situación |
|---|---|---|
| A: aceptación técnica interna | CI integral de candidata, instalación, recuperación, pruebas funcionales y recursos privados | Abierta |
| B: publicación de código y recetas | A + licencia propia autorizada, avisos de contenidos realmente incluidos, revisión de derechos y autorización de publicación | Bloqueada hasta aceptación |
| C: publicación de imágenes | B + inventario de binarios exactos, avisos completos, fuentes correspondientes exigibles, verificación de capas y mecanismos LGPL aplicables | Diferida; no autorizada |
| D: distribución de recursos oficiales | Permisos específicos de cada recurso, atribuciones y revisión independiente | Excluida por defecto |

Se puede avanzar en F3.01h y pruebas internas de A sin declarar cerrado F3.01e ni aprobar B, C o D. Mantener el porcentaje histórico de F3.01e hasta completar sus criterios o aprobar explícitamente una redefinición de alcance. Secret review #66 y Resource distribution review #13 superadas para 9c7616337384836c3710d77668eaa91821e572d6; CI #1297 aún en ejecución al registrar este apartado.

## Preparación de paquete fuente reproducible — F7.04

Propuesta pendiente de autorización, no publicación. Código evaluado: 12eb4759eb00915464946f6dc10eb1561834cc44 (1.0.0-rc.1, esquema 0061). Evidencias de los doce workflows en CANDIDATE_ACCEPTANCE_RECORD.md. Los commits documentales posteriores no se confunden con el código ensayado.

1. Seleccionar SHA exacto autorizado; revisar árbol completo y cambios desde la candidata. Usar una copia limpia, no una carpeta de trabajo con datos.
2. Revisar todos los archivos versionados y atributos de exportación, incluyendo ejemplos, pruebas y documentación. Excluir secretos, respaldos, certificados privados, recursos oficiales, datos reales, modelos y binarios externos; no confiar exclusivamente en .gitignore ni en extensiones. Revisar también historial si se abre el repositorio.
3. Solo tras autorización de licencia y revisión del contenido, generar el ZIP fuente mediante git archive --format=zip --prefix=ppddand-simu/ --output=ppddand-simu-source.zip SHA_AUTORIZADO (sustituir el marcador por el SHA completo). No incluir .git ni archivos sin seguimiento. Registrar versión de Git y SHA; reproducibilidad binaria requiere mismo entorno y opciones.
4. Inspeccionar listado y contenido del ZIP, verificar rutas relativas, ausencia de enlaces inesperados y archivos privados. Comparar contra árbol y exclusiones autorizadas. Calcular SHA-256 del archivo final (PowerShell Get-FileHash -Algorithm SHA256 o sha256sum); guardar nombre, digest, SHA de código y versión en manifiesto separado. Repetir generación y comparar huellas en mismo entorno. No anunciar huellas hasta calcularlas.
5. Extraer en entorno nuevo, comprobar instalación y recuperación con datos sintéticos, validar avisos y licencias realmente incluidos. Conservar evidencia de inventarios y revisiones. El ZIP de GitHub no equivale por sí solo a paquete aprobado.
6. No generar etiqueta, release, publicación de imágenes ni cambio de visibilidad sin aprobación expresa. Apache-2.0 para código propio y distribución inicial solo de fuente son propuestas, no decisiones autorizadas.

Estado: procedimiento preparado; archivo final no generado ni verificado; aceptación E1–E11 pendiente, E12 declarada correcta (42/42). Licencia propia y derechos de distribución pendientes.

## Decisión de licencia y alcance — 2026-12-13

Decisión del titular comunicada el 2026-12-13: Apache-2.0 para el código propio sobre el que pueda conceder derechos; distribución inicial mediante código fuente y recetas Docker; recursos oficiales de la Junta excluidos del paquete; imágenes Docker precompiladas diferidas. No autoriza publicación estable, etiqueta, fusión ni cambio de visibilidad. Los derechos y avisos de terceros, el paquete exacto y la aceptación E1–E11 siguen pendientes.

Texto íntegro en [LICENSE](../LICENSE). Las referencias anteriores a una decisión pendiente son antecedentes históricos; no se da por cerrada la revisión de cumplimiento.

## Inspección preliminar del árbol tras la decisión de licencia

SHA inspeccionado: `552065135fb911bfdd6e04109ba4041cb725c8fe`. Árbol Git recursivo no truncado: ninguna entrada de archivo con extensiones ZIP, PDF, MP3, WAV, PNG, JPG, JPEG, DOCX, XLSX, PEM, KEY, CRT, SQL, ONNX o GGUF. Esta inspección por extensión es preliminar y no demuestra ausencia de contenido privado, recursos codificados, archivos con otros nombres o materiales en el historial. Mantener revisión de contenido, auditorías de secretos y recursos, inventarios y avisos del paquete exacto. No se ha generado ni autorizado una release. La decisión de licencia y alcance está cerrada; la aceptación de distribución no.

## Herramienta interna de empaquetado

Desde una copia Git autorizada con Python 3, ejecutar `python tools/build_source_package.py --commit SHA_COMPLETO --output ../ppdd-source-check` (sustituir SHA y elegir un directorio nuevo fuera del repositorio). Genera ZIP, SHA256SUMS y manifest.json; compara dos archivos y verifica todos los miembros contra blobs Git. Rechaza rutas restringidas, enlaces y colisiones de nombres. Un fallo puede dejar un directorio parcial: no distribuirlo. Workflow Source package checks comprueba rutas y empaquetado sin subir artefactos ni publicar. Es una nueva herramienta de distribución, no una prueba de derechos, contenido privado o aceptación funcional. Estado interno no aprobado hasta completar puertas de publicación.

## F7.06.06a — Delimitación del paquete fuente (2026-12-13)

Revisión documental del árbol Git no truncado de `1f0c85bbf63e7177cfed1615b9a07bb645dce6b3` y de frontend/Dockerfile, frontend/Dockerfile.student, backend/Dockerfile, THIRD_PARTY_NOTICES.md y SOURCE_COMPLIANCE.md. No se ha inspeccionado el contenido de cada blob ni generado un ZIP de esta revisión.

| Elemento | Evidencia y alcance | Pendiente |
|---|---|---|
| Código y recetas | LICENSE Apache-2.0; manifiestos npm y Python, Dockerfiles y Compose versionados | Confirmar procedencia de código, fragmentos, CSS, documentación y ejemplos; conservar avisos originales si se incorporaron materiales ajenos |
| Dependencias npm | Ambos Dockerfiles ejecutan npm ci y copian únicamente dist o dist-student al nginx final | Revisar avisos del bundle si se distribuye; comprobar ausencia efectiva de esbuild en imágenes, no inferirla solo de la receta |
| Dependencias Python y APK | Dockerfile descarga dependencias y ffmpeg/poppler-utils, copia la etapa de construcción a scratch | Inventario efectivo y obligaciones de binarios si se distribuyen imágenes; scratch no elimina obligaciones |
| Ejemplos educativos | Cuatro JSON versionados en examples/portable-exams; eng.json declara material sintético no oficial | Revisar los cuatro contenidos y su procedencia; la declaración no acredita por sí sola derechos |
| Recursos oficiales | No se observan archivos de recursos oficiales por nombre en el árbol examinado | Inspeccionar contenido, rutas y exclusiones del ZIP exacto y revisar historial antes de abrir visibilidad |
| Paquete fuente | Herramienta reproducible existente; no incluye dependencias descargadas durante instalación por diseño | Verificar ZIP exacto, avisos incorporados, SHA-256 y extracción limpia |

**Puerta B (fuente):** mantener abierta hasta revisar procedencia y avisos de archivos efectivamente entregados, revisar recursos, verificar paquete exacto y completar aceptación y autorización de publicación. **Puerta C (imágenes):** diferida, no autorizada; conservar abiertas todas las obligaciones de avisos y fuentes correspondientes. Las evidencias históricas sobre @esbuild/linux-x64, ReportLab, Psycopg, FFmpeg y Poppler permanecen pendientes; no se declara compatibilidad jurídica global. No cambiar visibilidad, publicar, etiquetar ni fusionar.

## F7.06.06b — Revisión de ejemplos educativos (2026-12-13)

Inspección íntegra de los cuatro JSON en examples/portable-exams/ del commit `86a7b10ef8b271ca686e17cda3e7805a37c4c1e4`: eng.json (huerto escolar), fra.json (club de lectura), len.json (biblioteca escolar), mat.json (consumo de agua). Cada archivo contiene dos preguntas, una rúbrica de tres niveles, una unidad y declaraciones de material sintético no oficial, source_note de ejemplo original y rights_confirmed=true. Las referencias curriculares y dificultad se identifican como teacher_estimate. No se observan datos personales identificables, enlaces externos, recursos multimedia ni atribuciones de material oficial en estos cuatro archivos. El ejemplo matemático es coherente: 240−180=60 y reducción del 25 %. Esta revisión de contenido no acredita autoría ni derechos por sí sola. Mantener confirmación de procedencia por el titular y revisión del resto del paquete e historial antes de publicación.

## Evidencia técnica complementaria

La revisión `1f0c85bbf63e7177cfed1615b9a07bb645dce6b3` ha superado CI [49158821755](https://github.com/jlopfri921/ppddand-simu/actions/runs/49158821755), recuperación [49158821752](https://github.com/jlopfri921/ppddand-simu/actions/runs/49158821752), recursos [49158821764](https://github.com/jlopfri921/ppddand-simu/actions/runs/49158821764) y secretos [49158821757](https://github.com/jlopfri921/ppddand-simu/actions/runs/49158821757). No son validaciones del commit documental actual ni de una futura versión estable. Métricas del ensayo: {"students": 300, "classrooms": 10, "workers": 60, "cycles": 20, "elapsed_seconds": 183.74, "saves": {"count": 6000, "median_ms": 503.8, "p95_ms": 594.3, "max_ms": 742.3}, "additional_heartbeats": {"count": 5700, "median_ms": 511.1, "p95_ms": 598.6, "max_ms": 798.0}, "additional_reads": {"count": 5700, "median_ms": 502.0, "p95_ms": 589.6, "max_ms": 709.9}, "errors": 0}. Ensayo acelerado, no certificación de producción. E1–E11 y autorización de publicación pendientes.
