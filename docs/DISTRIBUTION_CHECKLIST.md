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
