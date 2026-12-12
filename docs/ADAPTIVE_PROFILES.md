# Perfiles adaptables de evaluación
## Requisito de aceptación 1.0
Reproducir la experiencia visual, funcional, metodológica y procedimental de la evaluación de diagnóstico digital, con identificación inequívoca de simulador independiente. La referencia inicial será 2025/26, contrastada mediante documentación y tutoriales oficiales; ninguna apariencia o regla sin evidencia se presentará como oficial.
## Separación de responsabilidades
- Motor común: seguridad, sesiones, respuestas, puntuaciones, auditoría y persistencia.
- Perfil de presentación: tokens de color, tipografía disponible, tamaños, iconos, distribución y componentes permitidos por una lista segura; variantes de pantalla mediante componentes propios.
- Perfil estructural: materias, unidades, estímulos, tipos de preguntas, navegación, orden, duración, avisos, reglas de escucha y entrega.
- Perfil metodológico: competencias, criterios, niveles de dificultad, distribución de tareas, rúbricas, códigos de corrección y escalas con procedencia y límites de comparabilidad.
- Perfil procedimental: preparación, credenciales ficticias, apertura, supervisión, incidencias, corrección, informes y guías por rol.
## Gestión y evolución
Cada perfil tiene identificador, curso, revisión, versión de esquema, referencias, fecha de contraste, estado borrador/revisión/aprobado/archivado y capacidades soportadas. Edición visual por gestores autorizados, aprobación independiente, vista previa, comparación y comprobaciones de compatibilidad. Importación/exportación declarativa validada sin HTML/JS/CSS ejecutable ni URL arbitraria. Nuevas interacciones no soportadas requieren un componente probado; no prometer adaptación universal sin programación.
Las convocatorias fijan un snapshot inmutable de perfil y examen; los cambios no alteran pruebas anteriores. Las nuevas convocatorias pueden seleccionar un perfil aprobado. Migraciones explícitas y reversibles cuando sea posible; recuperación de perfiles anteriores. Separar modalidad fiel de entrenamiento libre.
## Matriz de correspondencia
Registrar requisito, evidencia oficial, fecha, versión de referencia, pantalla o procedimiento, estado verificado/aproximado/no verificado/no aplicable y prueba de aceptación. No utilizar credenciales reales, datos personales de alumnado ni identidad gráfica que induzca a confusión. Revisar cambios al publicarse documentación nueva; no actualizar automáticamente perfiles aprobados.
## Hoja de ruta
- D18.12: auditoría visual e inventario de evidencias.
- D18.13: motor de presentación y perfiles configurables.
- D18.14: estructura y metodología versionadas.
- D18.15: procedimientos de aplicación y supervisión.
- D18.16: procedimientos de corrección y códigos.
- D18.17: manuales y formación integrados por perfil.
- D18.18: gestor de perfiles, diferencias, importación/exportación, matriz de correspondencia.
- D18.19: pruebas de fidelidad, aislamiento histórico, compatibilidad, accesibilidad y familiarización.
## Aceptación
Demostrar dos perfiles diferentes con el mismo motor, cambiar configuración sin recompilar en capacidades soportadas, preservar una convocatoria previa al activar un perfil nuevo, rechazar configuraciones incompatibles, probar las interfaces de los tres roles principales y documentar las diferencias con la referencia oficial. Pendiente implementación y contraste documental.

## F2.12.6 — Contrato temporal y matriz de aceptación

Estado registrado el 12 de diciembre de 2026. Perfil de referencia and-eso-2025-2026; simulador independiente, no certificación oficial.

- La política fiel admite 30 minutos por parte independiente y 60 por modelo completo; el valor predeterminado histórico sigue siendo 60.
- El catálogo conserva duration_minutes y añade allowed_duration_minutes, part_duration_minutes y complete_duration_minutes.
- Una serie nueva puede contener seis modelos de 30 minutos, dos por jornada, para LEN, MAT y ENG o FRA. No se reescriben versiones ni convocatorias anteriores. La compatibilidad con series históricas de 60 minutos por parte no constituye una recomendación pedagógica para nuevas series.
- El descanso es orientativo, no impone un bloqueo temporal de acceso; sí se impide comenzar la segunda parte con una primera activa del mismo participante.
- El servidor determina vencimientos; el navegador presenta la cuenta atrás a partir del plazo y tiempo del servidor. La pérdida de comunicación no pausa automáticamente el intento. La pausa y reanudación requieren autorización del aplicador.

| ID | Criterio | Evidencia automatizada | Estado al registrar |
|---|---|---|---|
| T01 | Duraciones fieles 30/60, límites y avisos | tests/security_flow.py; 4ca3bec | CI 636/637 superada |
| T02 | Selector temporal del constructor | frontend/src/CompositeBuilder.tsx; tests/browser_grouped.mjs; dbaacb5 | CI 646/647 superada; API simulada |
| T03 | Catálogo compatible | tests/security_flow.py; be4a449 | CI 634/635 superada |
| T04 | Seis partes nuevas y seis históricas | tests/security_flow.py; 4ca3bec | CI 636/637 superada |
| T05 | 1800 s ordinarios, 2700 s adaptados, vencimiento e independencia | tests/security_flow.py; 18e1fce | CI 638/639 superada |
| T06 | Recarga Chromium con plazo fijo | tests/browser_grouped.mjs; 6bf152b | CI 640/641 superada; API simulada |
| T07 | Inactividad, pausa, reanudación y respuestas persistentes | tests/security_flow.py; c328bad | CI 642/643 superada; inactividad sintética |

Condiciones de cierre: CI verde en la revisión consolidada, revisión de fallos y prueba de aceptación del centro con datos ficticios. El corte físico de red, la ejecución completa de las seis sesiones de 30 minutos sin acelerar el reloj, y el contraste de la duración con documentación oficial no quedan acreditados por estas pruebas. La prueba de 45 minutos es una adaptación sintética, no una prescripción oficial. No se modifica la política de publicación ni se habilita material original por esta fase.

### Cierre técnico automatizado F2.12.6.6
La revisión dbaacb558807da40d4669141856c8e4b4cbb49e2 supera CI 646 y 647 (https://github.com/jlopfri921/ppddand-simu/actions/runs/48985688985). T01–T07 cuentan con evidencia automatizada positiva. Se cierra la validación automatizada del contrato temporal, no la aceptación del centro ni la certificación de fidelidad oficial. La CI documental 645 seguía en ejecución al consultar; la revisión posterior 647 ya estaba superada.

Bloqueos de aceptación 1.0 que deben revisarse separadamente: contraste visual y procedimental oficial; perfiles declarativos versionados y aislamiento histórico; revisión individual de materiales liberados y autorización de reutilización; validación pedagógica de reglas de corrección y publicación; ensayo de despliegue, copia/restauración y aceptación con datos ficticios. El estado de implementación de cada bloqueo debe contrastarse con el código actual antes de declararlo pendiente o completado. No se autoriza publicación ni promoción a main mediante este registro.
