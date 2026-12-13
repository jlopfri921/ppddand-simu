# F5.03a — Auditoría estática de autenticación y sesiones

Base 9e83eb5e0bd629a52989271b78d29598bea06ecd. Inspección de security.py, teachers.py, student.py, bootstrap.py y recovery.py. No constituye prueba dinámica.

## Controles localizados
- Admin y docentes: Argon2 mediante PasswordHasher, tokens aleatorios de 32 bytes, digest SHA-256 persistido, sesiones de dos horas, cookies Secure/HttpOnly/SameSite Strict con rutas diferenciadas, logout con eliminación de sesión.
- Docentes: activación aleatoria de 32 bytes, caducidad 24 h, consumo bajo bloqueo de fila; regeneración invalida el código anterior; deshabilitación elimina activación pendiente y sesiones; cambio de permisos revoca sesiones.
- Alumno: comprobación de convocatoria y participante, comparación constante del digest de contraseña, nueva sesión invalida anterior, expiración asociada al plazo efectivo; bloqueo de convocatoria y participante para operaciones.
- Bootstrap exclusivo de consola, cambio de contraseña inicial y bloqueo de acceso web hasta recuperación configurada.
- Recuperación: respuesta protegida con Argon2, 25 códigos aleatorios de 128 bits con digest persistido, consumo de un solo uso, PDF creado exclusivamente con modo 0600, revocación de sesiones y auditoría.

## Hallazgos y acciones
| ID | Hallazgo estático | Acción |
|---|---|---|
| AUTH01 | Login administrativo lee credenciales sin FOR UPDATE y recovery usa un bloqueo distinto; posible carrera entre login y revocación por recuperación | Unificar serialización de operaciones admin, revisar orden de bloqueos y probar concurrencia |
| AUTH02 | Guardas de intentos admin y docentes globales; cinco y diez fallos respectivamente, cinco minutos de bloqueo | Evaluar indisponibilidad provocada y límites de admisión por origen/cuenta sin confiar en cabeceras arbitrarias |
| AUTH03 | Login estudiantil no muestra limitación de intentos en la función inspeccionada y bloquea convocatoria durante validación | Revisar límites de ingreso y carga sin perjudicar un aula compartiendo IP |
| AUTH04 | Activación docente sin limitador explícito en función; código de alta entropía | Revisar límites y caducidad, simultaneidad y regeneración |
| AUTH05 | Autorización docente consulta sesión en conexión distinta de transacción de escritura | Precisar semántica de revocación para solicitudes ya iniciadas; revisar operaciones críticas |
| AUTH06 | Cookies host-only por defecto, pero localhost con puertos diferentes no separa hosts | Mantener requisito DNS diferenciado y pruebas F5.02 |
| AUTH07 | Se usan hashes rápidos para códigos/tokens y contraseña estudiantil; falta contrastar generación de contraseña en convocations.py | Confirmar entropía efectiva y ausencia de registros/filtración |

AUTH01 requiere corrección o demostración de exclusión antes de aceptación; los demás requieren contraste y pruebas, no se afirman explotaciones observadas. No modificar umbrales de bloqueo sin evaluar disponibilidad y compatibilidad.

## Pruebas requeridas
A1: bootstrap repetido y acceso previo a recuperación rechazados.
A2: atributos de cookies reales, caducidad servidor y replay tras logout.
A3: activación caducada, revocada, regenerada y consumo concurrente único.
A4: revocación docente tras cambio de permisos y deshabilitación.
A5: alumno reautenticado invalida sesión previa, respeta plazo y bloqueo.
A6: recuperación consume código, revoca todas las sesiones y rechaza código usado.
A7: concurrencia login admin/recuperación y orden de bloqueos, con datos sintéticos.
A8: guardas de intentos, recuperación del servicio y carga compartida.
Registrar SHA y resultados reales. No usar credenciales reales ni publicar secretos. F5.02 y S03 siguen abiertos hasta evidencia suficiente.

## F5.03c — Revisión de revocación y disponibilidad

La corrección AUTH01 está registrada en 7616ffd, 38cafa7 y 18fba9c: login, bootstrap y recuperación usan lock_admin_auth. La inspección confirma que el bloqueo se adquiere antes de leer credenciales o guardas; recuperación elimina sesiones en la misma transacción de cambio de contraseña. El cierre de sesión elimina el hash persistido y require_admin consulta caducidad en cada petición. Esto no cancela operaciones autorizadas que ya estén en curso. La prueba concurrente específica no está incorporada: la operación de escritura fue bloqueada por la herramienta. No declarar A7 superada.

### Disponibilidad de autenticación

Las guardas actuales son globales por perfil, no por identidad. Un bloqueo de docentes afecta a todos los docentes, incluidos aplicadores. El bloqueo administrativo afecta a la única cuenta técnica. No reducir umbrales ni extender este mecanismo global al alumnado. Propuesta de revisión: límites temporales acotados por cuenta y origen fiable, presupuesto global de recursos independiente y tratamiento uniforme de identidades desconocidas, con almacenamiento limitado y limpieza de registros. No confiar en X-Forwarded-For suministrado por clientes. Validar primero la topología de proxies y el comportamiento de aulas que comparten IP. Mantener acceso a consola para recuperación autorizada. No registrar contraseñas, tokens ni códigos en evidencias.

Criterios: preservar acceso de cuentas no afectadas; no invalidar sesiones válidas por fallos de terceros; permitir recuperación tras vencimiento; mantener capacidad de ingreso simultáneo de aulas; verificar respuestas uniformes y límites de almacenamiento. Requiere diseño y pruebas antes de cambiar política. AUTH02–04 siguen abiertos.

CI de 18fba9c [49114566554](https://github.com/jlopfri921/ppddand-simu/actions/runs/49114566554) en ejecución al consultar; candidata limpia 49114566526 en cola. Revisión de secretos positiva. No implica aceptación de concurrencia ni de disponibilidad. No modificar main ni publicar.

## F5.03f — Balance de evidencias

CI 49114187796 (0953ead) y sus revisiones de secretos y recursos concluidas con success. CI 49114566554 y candidata limpia 49114566526 (18fba9c), más revisiones de secretos y recursos, concluidas con success. Esto acredita regresión general del bloqueo administrativo, no la prueba específica de concurrencia A7. En a165c27 las revisiones de secretos y recursos son positivas; CI 49115020381 y candidata limpia 49115020354 siguen en ejecución al consultar.

F5.03e incorpora no-store a activación docente y logout de los tres perfiles (6e5cdd0, f670362, a165c27). La inspección de convocations.py confirma contraseñas estudiantiles generadas mediante secrets.token_urlsafe(16), 128 bits de aleatoriedad, con digest persistido; queda pendiente la revisión de exposición de credenciales. AUTH02–04 pendientes de diseño/implementación de límites; el contador individual docente requiere identificar la cabeza Alembic antes de migrar. AUTH05 pendiente de revisión de autorización transaccional. AUTH06 exige verificación institucional de red y DNS. Mantener S03 y F5.03 abiertos, avanzar con F5.04 de forma independiente. No promover main ni publicar.
