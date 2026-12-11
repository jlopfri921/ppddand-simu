# Registro de evidencias PED Andalucía 2025/2026
Consulta de fuentes públicas: 12 diciembre 2026. Perfil and-eso-2025-2026. Simulador independiente, sin integración en Séneca.

| ID | Fuente oficial | Evidencia contrastada en índice o página pública | Pendiente |
|---|---|---|---|
| PED-01 | [Información detallada](https://www.juntadeandalucia.es/educacion/portales/es/web/evaluacion-educativa/informacion-detallada-ped-2025-2026) | Existencia de instrucciones, manuales e informe global | Documentos completos |
| PED-02 | [Portal 2025/26](https://www.juntadeandalucia.es/educacion/portales/es/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico/evaluacion-de-diagnostico-2025-2026) | Videotutoriales de aplicación digital para 2 ESO | Fotogramas y controles concretos |
| PED-03 | [Manuales](https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/w/evaluacion-de-diagnostico-2025-2026-manuales-de-aplicacion-y-correccion) | Publicación de manuales de aplicación y corrección | Obtener ejemplares autorizados y revisar páginas |
| PED-04 | [Recursos liberados](https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico/recursos-liberados) | Fuente identificada; contenido no reexaminado en esta revisión | Inventario y derechos |
| PED-05 | [Instrucciones de 26 enero 2026](https://www.juntadeandalucia.es/educacion/portales/web/educacion/w/instrucciones-de-26-de-enero-de-2026-por-las-que-se-concretan-determinados-aspectos-relacionados-con-la-realizacion-de-la-evaluacion-de-diagnostico-para-el-curso-academico-2025-2026) | Identificación del documento oficial | Lectura por apartado y anexos |
| PED-06 | Informe global enlazado desde PED-01 | Disponibilidad anunciada en portal oficial | Indicadores, escalas y metodología |
| PED-07 | [Aviso de acceso](https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/w/evaluacion-de-diagnostico-2025-2026-url-de-acceso-a-las-pruebas) | Acceso oficial digital por Séneca | Pantalla exacta no verificada; no usar credenciales reales |

## Criterios de evidencia
Verificado: afirmación concreta respaldada por fuente inspeccionada, con página o minuto cuando proceda.
Aproximado: reconstrucción parcial, explícitamente no certificada.
Ampliación: funcionalidad propia del simulador.
No verificado: evidencia insuficiente.

No copiar marcas oficiales ni presentar el simulador como servicio de la Junta. No inferir diseño, campos de acceso, temporizador, códigos de corrección ni equivalencia de escalas a partir de títulos de documentos. Los perfiles futuros conservarán las referencias y la revisión de evidencias. No almacenar credenciales, datos reales ni capturas identificables. El informe global solo se empleará como referencia agregada documentada; las puntuaciones simuladas no son equivalentes sin validación psicométrica.

## D18.12.2 — Acceso del alumnado
Comparación funcional de la referencia PED-07 con frontend/src/Student.tsx (revisión 68663ec). El simulador dispone de convocatoria, usuario ficticio y contraseña individual, recuperación de sesión y pantalla de instrucciones. La correspondencia con los tres campos oficiales es provisional hasta registrar una cita textual verificable de las instrucciones o el aviso de acceso.

| Característica | Simulador | Evidencia y clasificación |
|---|---|---|
| Código común de convocatoria | Campo convocatoria, mayúsculas | PED-07; pendiente contraste textual |
| Usuario y contraseña | Credenciales ficticias de tarjeta | Adaptación de seguridad; nunca solicitar IdEA real |
| Sesión recuperable | Consulta me/exam y heartbeat | Ampliación propia; comportamiento oficial no verificado |
| Pantalla de instrucciones | Confirmación Comenzar | Aproximación; texto y posición oficiales no verificados |
| Orden, tamaños, colores, tipografía | Formulario propio | No verificado |
| Mensajes de error y estados de acceso | Mensajes del backend | No verificado |

Requisitos del perfil configurable: etiquetas, orden de campos, instrucciones, estilo de controles, textos de estado y navegación por teclado. Separar configuración visual de autenticación; ningún perfil puede cambiar el origen local de credenciales, activar autenticación real IdEA ni eliminar el aviso de simulación. Contrastar fotogramas públicos o capturas anonimizadas autorizadas antes de declarar fidelidad visual. No se han inspeccionado fotogramas ni capturas oficiales en esta revisión.
