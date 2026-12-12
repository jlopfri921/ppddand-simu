# Acta de aceptación técnica — candidata interna 01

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
