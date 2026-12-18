# Acta de aceptación técnica — candidata interna 01

**Histórico.** Las actas siguientes documentan revisiones anteriores. Para 1.0.0 con esquema 0064 consulta el [protocolo vigente](LOCAL_ACCEPTANCE.md).


Estado: abierta, no aprobada para publicación. SHA evaluado: cb4d05446f29d74d1403ebc5e144f92dc5467866. Versión 0.1.0-dev; esquema 0054. PR #1 permanece en borrador. Esta acta posterior no modifica el SHA evaluado.

| Control | Ejecución | Resultado observado |
|---|---|---|
| Dependencias | [#8](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909209) | Superada, 15 pasos |
| Contenedores | [#37](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909282) | Superada, 16 pasos |
| Actualización BD | [#10](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909199) | Superada, 10 pasos |
| Red | [#14](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909246) | Superada, 8 pasos |
| Secretos | [#146](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909214) | Superada, 7 pasos |
| Recursos | [#162](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909222) | Superada, 6 pasos |
| Instalación | [#38](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909185) | Superada, 11 pasos |
| Recuperación BD | [#14](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909186) | Superada, 12 pasos |
| CI | [#1446](https://github.com/jlopfri921/ppddand-simu/actions/runs/49032909229) | En ejecución al registrar |

## Observaciones

- Actualización 0050 a 0054: huellas de tablas históricas coincidentes; copia anterior restaurada con registros coincidentes.
- Dependencias: 50 entradas instaladas, 49 con avisos localizados; falta @esbuild/linux-x64 0.25.12, cero entradas npm de producción sin evidencia. No implica autorización de distribución.
- Contenedores: 288 entradas APK, 286 con metadatos de licencia, 35 archivos de avisos; dos entradas virtuales pendientes de revisión. Cero hallazgos de recursos en 88 rutas de aplicación inspeccionadas; no equivale a escaneo de todo el sistema de archivos.
- Secretos: 753 commits escaneados, dos hallazgos reportados, cero sin revisar. Recursos: cero hallazgos en archivos seguidos e historial.
- Instalación #38: recuperación administrativa con código de un uso, integridad SQL 0054, restauración HTTPS con informes y permisos, 60 alumnos en dos grupos, hasta 30 trabajadores concurrentes, cero errores. P95 ciclo automatizado 1243.4 ms, máximo 1287.1 ms.
- Recuperación #14: esquema y huellas de todas las tablas públicas coincidentes; aplicación restaurada servida por HTTPS con identidad institucional y control de acceso.

## Decisión pendiente

8/9 workflows superados, ninguno fallido observado. No cerrar aceptación automática hasta verificar CI #1446. Validaciones manuales de Ollama real, accesibilidad y visualización pendientes. La distribución y licencia propia requieren decisión explícita, y el uso de datos reales requiere autorización institucional independiente. No se publica ni etiqueta 1.0.0. No se garantiza capacidad de producción. No fusionar PR sin autorización.

## Acta de validación automatizada — 1.0.0-rc.1

SHA evaluado: `12eb4759eb00915464946f6dc10eb1561834cc44`; esquema 0061. Los doce workflows exigidos finalizaron correctamente. Esta acta documental no sustituye la revisión evaluada.

| Workflow | Evidencia | Resultado |
|---|---|---|
| CI | [49127726897](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726897) | Superado |
| Candidate clean installation | [49127726964](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726964) | Superado |
| Database upgrade | [49127726886](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726886) | Superado |
| Database recovery | [49127726961](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726961) | Superado |
| Container inventory | [49127726971](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726971) | Superado |
| Dependency inventory | [49127726889](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726889) | Superado |
| Container network policy | [49127726968](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726968) | Superado |
| Secret review | [49127726963](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726963) | Superado |
| Resource distribution review | [49127726967](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726967) | Superado |
| Dependency security audit | [49127726966](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726966) | Superado |
| Installer checks | [49127726969](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726969) | Superado |
| Frontend dependency lock | [49127726960](https://github.com/jlopfri921/ppddand-simu/actions/runs/49127726960) | Superado |

Pendientes: aceptación local, Ollama real, revisión visual y accesibilidad, autorización institucional, DNS/TLS/ACL, conservación y custodia, decisión de licencia propia y derechos de distribución. No hay autorización de publicación, etiqueta, fusión ni tratamiento de datos reales.

## E12 — Resultado comunicado por el usuario (2026-12-13)

42/42 comprobaciones comunicadas como correctas: diseño e interfaces 8/8; resoluciones y accesibilidad 10/10; seguridad 9/9; privacidad y auditoría 7/7; calidad general 8/8. Sin fallos comunicados. Referencia prevista del ensayo: 1.0.0-rc.1, SHA 12eb4759eb00915464946f6dc10eb1561834cc44. SHA efectivamente ejecutado y evidencias del entorno no verificados independientemente. Resultado declarado, no certificación formal de accesibilidad o seguridad. E1–E11 no se dan por aceptados por este registro. No autoriza publicación ni tratamiento de datos reales.

## Auditoría de integridad posterior a la candidata

Comparación de árboles Git completos (sin truncamiento), incluyendo SHA de objeto y modo de cada entrada no directorio: código validado `12eb4759eb00915464946f6dc10eb1561834cc44` (291 entradas) frente a rama `86926585389e5a91c89dfddc77a0b065c0c66496` (293 entradas). Nueve rutas distintas: README.md, CHANGELOG.md, docs/CANDIDATE_ACCEPTANCE_RECORD.md, docs/DISTRIBUTION_CHECKLIST.md, docs/INSTALLATION.md, docs/LOCAL_ACCEPTANCE.md, docs/README.md, docs/RELEASE_NOTES_DRAFT.md y docs/RELEASE_PROCEDURE.md. Dos altas y siete modificaciones documentales, cero diferencias no documentales. No implica nueva ejecución de CI ni aceptación del paquete final. Este registro posterior es también exclusivamente documental. Mantener congelación funcional y puertas de aceptación, licencia y publicación pendientes.

## Decisión de distribución — 2026-12-13

Decisión del titular comunicada el 2026-12-13: Apache-2.0 para el código propio sobre el que pueda conceder derechos; distribución inicial mediante código fuente y recetas Docker; recursos oficiales de la Junta excluidos del paquete; imágenes Docker precompiladas diferidas. No autoriza publicación estable, etiqueta, fusión ni cambio de visibilidad. Los derechos y avisos de terceros, el paquete exacto y la aceptación E1–E11 siguen pendientes.

## Validación posterior de distribución interna

SHA evaluado: `c81e88879e6e5af5532b2641abc27ef9d3dcf631`, versión 1.0.0-rc.1, esquema 0061. Tras la incorporación de Apache-2.0 para código propio y el empaquetador interno, las cuatro ejecuciones push observadas finalizaron correctamente:

| Workflow | Evidencia | Resultado |
|---|---|---|
| CI | [49142042593](https://github.com/jlopfri921/ppddand-simu/actions/runs/49142042593) | Superado, 43/43 pasos con conclusión success |
| Source package checks | [49142042662](https://github.com/jlopfri921/ppddand-simu/actions/runs/49142042662) | Superado |
| Resource distribution review | [49142042629](https://github.com/jlopfri921/ppddand-simu/actions/runs/49142042629) | Superado |
| Secret review | [49142042610](https://github.com/jlopfri921/ppddand-simu/actions/runs/49142042610) | Superado |

El empaquetador verificó rutas, repetición del ZIP, contenido frente a blobs Git y SHA256SUMS en un entorno temporal, sin publicación de artefactos. No se han repetido los doce workflows originales sobre este SHA: su evidencia permanece asociada a 12eb4759eb00915464946f6dc10eb1561834cc44. La aceptación E12 comunicada por el usuario (42/42) no acredita el entorno ni el SHA de ejecución; E1–E11 siguen pendientes. Pendientes igualmente cumplimiento de terceros y revisión del paquete final, autorización de publicación, y requisitos institucionales independientes. No se autoriza etiqueta, release ni fusión.

## F7.06.07a — Consolidación de evidencias e integridad (2026-12-13)

Comparación de árboles Git no truncados: 12eb4759eb00915464946f6dc10eb1561834cc44 (291 entradas) frente a 0fea60eb6bce03bfc108036c2c09af407786b6a5 (300 entradas). 21 rutas diferentes, 9 altas netas, ninguna modificación de backend, frontend, migraciones, Compose ni scripts de instalación. Cambios: 13 rutas documentales/licencia, cuatro de pruebas, tres workflows y un empaquetador. No equivale a repetir las pruebas sobre un SHA único.

| Evidencia | SHA evaluado | Resultado |
|---|---|---|
| CI ampliado y carga | 1f0c85bbf63e7177cfed1615b9a07bb645dce6b3 | [49158821755](https://github.com/jlopfri921/ppddand-simu/actions/runs/49158821755), 43/43; 300 alumnos, 20 ciclos, cero errores en ciclos |
| Recuperación BD | 1f0c85bbf63e7177cfed1615b9a07bb645dce6b3 | [49158821752](https://github.com/jlopfri921/ppddand-simu/actions/runs/49158821752), superada |
| Empaquetador | bb037410033de35a93bc2fdbcbed79075ca77e18 | [49167052480](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167052480), 7/7 |
| Inventario dependencias | 29912efe2d2ea8853cefeca582080f5ceb3b1426 | [49167498619](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167498619), superado, 52 registros y 59 avisos verificados |
| CI corregido por error externo APT 403 | 5bf1ed84b131b0fdab6e494318d58bd666632c85 | [49167644260](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167644260), pendiente de conclusión al registrar |

Alcance de fuente autorizado, no publicación. Licencia upstream de esbuild conservada; revisión de procedencia, avisos y paquete exacto abierta. Imágenes precompiladas diferidas. E12 42/42 declaradas por titular, E1–E11 sin confirmar. No autorizar tratamiento real, etiqueta, fusión, publicación o cambio de visibilidad. Repetir controles requeridos sobre revisión definitiva y conservar evidencia. No prolongar desarrollo con funcionalidades nuevas salvo defectos verificados; priorizar aceptación pendiente.

## F7.06.08 — Cierre de la campaña automatizada ampliada

Revisión de referencia: `64d733700e5d6e3429131873ad37175385b7f43b`, 1.0.0-rc.1, esquema 0061. CI [49167930112](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167930112) superado 43/43; secretos [49167930077](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167930077) y recursos [49167930098](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167930098) superados. También CI [49167644260](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167644260) de 5bf1ed8 y [49167815518](https://github.com/jlopfri921/ppddand-simu/actions/runs/49167815518) de 0fea60e superados 43/43 cada uno. Los registros de la revisión de referencia confirman ambos recorridos del alumnado, recuperación de escritura, entrega con pérdida de confirmación y protección de duplicados. Carga: 300 alumnos ficticios, 10 aulas, 60 trabajadores, 20 ciclos, 6000 guardados, 5700 sincronizaciones y lecturas adicionales a las 300 iniciales de cada tipo; 300 entregas verificadas por supervisión. Duración de los 19 ciclos adicionales: 278,63 s; cero errores durante ciclos. Mediana/P95/máximo en ms: guardado 829,5/980,9/1340,8; sincronización adicional 842,5/999,8/1310,4; lectura adicional 814,2/970,9/1210,7. No certifica rendimiento de producción.

**Decisión técnica:** campaña ampliada finalizada sobre la revisión de referencia, no aceptación global ni autorización de release. Este registro documental no cambia el código de ejecución ni sustituye los workflows exigidos sobre la revisión final. Mantener congelación funcional. No repetir campañas únicamente por cambios documentales salvo exigencia del procedimiento de publicación.

**Puntos de salida pendientes:** E1–E11 según LOCAL_ACCEPTANCE.md (E12 42/42 declaradas, SHA local no comprobado); confirmar procedencia y avisos del paquete fuente exacto, conservar evidencias de distribución, autorización de preparación estable, ejecutar controles requeridos sobre SHA final y autorización explícita de fusión/publicación. Imágenes precompiladas y recursos oficiales excluidos del alcance autorizado. Uso institucional sujeto a autorización y controles independientes. No hay necesidad de nuevas funcionalidades para cerrar esta candidata.
