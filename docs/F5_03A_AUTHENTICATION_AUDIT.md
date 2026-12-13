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
