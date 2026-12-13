# F5.02a — Auditoría estática del aislamiento del alumnado

Base: 8c536fa2f62786b8be06e03ac479f33dc623c0f1. Revisión de configuración y puntos de entrada, no prueba de ejecución.

## Controles localizados

- compose.student.yml define student_frontend y student_gateway independientes; puerto local 8444 por defecto frente a 8443 de gestión.
- deploy/Caddyfile.student dirige tráfico exclusivamente a student_frontend:80 y establece TLS interno y cabeceras defensivas.
- frontend/Dockerfile.student construye con vite.student.config.mjs, copia dist-student y elimina el contenido HTML predeterminado de Nginx.
- frontend/student.html y src/student-entry.tsx constituyen una entrada dedicada. La entrada de gestión src/main.tsx no muestra el espacio student.
- nginx.student.conf solo sirve /, /assets/, /api/public/identity, /api/health y /api/student/; las otras rutas devuelven 404. No existe fallback a la portada de gestión.
- backend/student.py define rutas bajo /api/student; su cookie es Secure, HttpOnly, SameSite Strict y path /api/student. La cookie administrativa usa path /api/admin. La autorización individual de cada operación se verificará en F5.03/04.

## Brechas y límites

1. El overlay estudiantil es opcional: las instrucciones principales de instalación consultadas arrancan únicamente compose.yml y compose.https.yml. Documentar explícitamente el arranque completo y la URL estudiantil, sin cambiar el perfil histórico de CI sin revisar sus dependencias.
2. Puertos distintos no separan cookies por hostname: los valores localhost de ambos gateways sirven para ensayo local, no para aislamiento de credenciales en despliegue. Exigir nombres DNS distintos y certificados válidos; verificar cookies host-only y no compartir Domain. 
3. La separación de interfaces no impide que un equipo estudiantil alcance otro puerto o hostname accesible. Restringir el acceso de red a gestión mediante política institucional; probar desde segmento estudiantil. No afirmar aislamiento físico ni de red a partir de Compose.
4. El Nginx de gestión conserva proxy general /api/; revisar exposición de /api/student allí antes de restringir, considerando pruebas y compatibilidad. El portal de alumnado publica health con metadatos de base y versión necesarios para el preflight actual; minimizar contrato posteriormente sin romperlo.
5. No se ha inspeccionado el artefacto compilado ni ejecutado solicitudes HTTPS. La separación del grafo de imports y la normalización de rutas requieren pruebas. No se declara vulnerabilidad explotada ni acceso no autorizado a datos.

## Matriz de regresión F5.02b

| Caso | Esperado |
|---|---|
| A01 GET / en origen estudiantil | Portal exclusivo de prueba y aviso no oficial |
| A02 GET /prueba, /admin, /teacher, /index.html | 404 sin portada de gestión |
| A03 GET /api/spaces, /api/admin/... y /api/teacher/... | 404 en ingreso estudiantil, incluso con cookie docente sintética |
| A04 Rutas con barras, puntos, codificación y métodos alternativos | No alcanzan rutas de gestión ni respuestas privadas |
| A05 Recursos JS/CSS de gestión solicitados al origen estudiantil | No disponibles; comprobar manifiesto y grafo compilado |
| A06 Identidad, preflight y ciclo de sesión estudiantil | Funcionan por HTTPS sin acceso a rutas de gestión |
| A07 Cookies y orígenes | Hostnames distintos, cookies sin Domain y atributos esperados |
| A08 Red desde segmento del alumnado | Gestión no alcanzable según política aprobada |
| A09 Reinicio y despliegue con overlay | Ambos portales disponibles únicamente en destinos autorizados |

A01–A09 pendientes de ejecución en candidata. A08 requiere infraestructura autorizada y no puede acreditarse únicamente con CI local. Registrar SHA, configuración efectiva, resultado y evidencia saneada. No publicar ni modificar main.
