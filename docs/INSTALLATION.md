# Instalación y primer arranque

Guía de la candidata interna, identificada como 1.0.0-rc.1, pendiente de aceptación. No es autorización de publicación ni de tratamiento de datos reales. Utilizar únicamente datos ficticios en un equipo autorizado.

## 1. Requisitos

Docker Engine o Docker Desktop operativo con Docker Compose v2 compatible con la etiqueta YAML `!reset` (Compose 2.24.4 o posterior como referencia). Git si se obtiene el código por clonación. Espacio suficiente para construir imágenes, almacenar PostgreSQL y realizar copias independientes. Conectividad a los registros de imágenes y dependencias durante la construcción. No se ha certificado un mínimo de CPU, RAM o disco para producción.

Comprobar:

```sh
docker version
docker compose version
```

En Windows se puede usar Docker Desktop con contenedores Linux. Ejecutar los comandos desde la raíz de la copia autorizada del repositorio. Registrar el SHA exacto con `git rev-parse HEAD`. La rama de pruebas es feature/initial-architecture; no confundirla con una versión publicada.

## 2. Configuración inicial

Solo en una instalación nueva, si .env no existe, copiar .env.example a .env (PowerShell: `if (-not (Test-Path .env)) { Copy-Item .env.example .env }`; Linux/macOS: `test -e .env || cp -n .env.example .env`). No sobrescribir una configuración existente. Editar el archivo local y reemplazar POSTGRES_PASSWORD por un secreto aleatorio largo y exclusivo. Nunca versionar .env. Mantener BIND_HOST=127.0.0.1, HTTP_PORT=8080, HTTPS_PORT=8443, PPDD_SITE=localhost, STUDENT_BIND_HOST=127.0.0.1, STUDENT_HTTPS_PORT=8444 y PPDD_STUDENT_SITE=localhost para la prueba local. No usar credenciales reales de Séneca ni IdEA.

## 3. Arranque HTTPS local

En Windows, los lanzadores `Iniciar-Simulador.bat`, `Detener-Simulador.bat` y `Estado-Simulador.bat` de la raíz permiten ejecutar las mismas acciones mediante doble clic. Usan el intérprete de comandos de Windows y Docker Desktop. No ejecutan archivos .ps1 ni cambian la política de ejecución. La primera vez Docker descarga la imagen de Python identificada por la misma huella que en backend/Dockerfile. Detener no elimina volúmenes; iniciar puede reconstruir servicios y aplicar migraciones, por lo que una instalación existente requiere respaldo previo.


En Linux/macOS o WSL con Docker integrado, Python 3 y OpenSSL disponibles, puede ejecutar `sh scripts/start-local.sh`. El asistente crea `.env` con un secreto aleatorio solo si no existe, verifica los puertos y nombres locales y arranca los servicios. No modifica una configuración existente, no instala certificados ni configura el administrador automáticamente. En Windows con Docker Desktop y PowerShell puede usar `.\scripts\Start-Local.ps1`, `.\scripts\Start-Local.ps1 -Action Stop` para detener sin borrar datos y `.\scripts\Start-Local.ps1 -Action Status` para consultar el estado. Si su política de ejecución bloquea scripts, use los comandos manuales; no desactive políticas corporativas. Para configuraciones distintas, utilice los comandos manuales siguientes.


```sh
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml up --build -d
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml ps
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml logs --tail=100 backend
```

El backend aplica las migraciones Alembic antes de arrancar. PostgreSQL y el backend no publican puertos propios; el perfil HTTPS elimina la exposición HTTP directa del frontend. La CA interna de Caddy necesita confianza explícita en los clientes de prueba.

Extraer únicamente el certificado raíz público de esta instalación:

```sh
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml cp gateway:/data/caddy/pki/authorities/local/root.crt ./ppdd-local-root.crt
```

Verificar su procedencia y huella antes de confiar en él. Importarlo solo en un cliente de pruebas autorizado según su sistema operativo. No copiar la clave privada ni desactivar la validación TLS. Acceder a https://localhost:8443. En PowerShell usar curl.exe si se quiere invocar curl:

```sh
curl --cacert ppdd-local-root.crt https://localhost:8443/api/health
```

Esperar database=postgresql. La interfaz debe mostrar SIMULADOR EDUCATIVO · NO OFICIAL.

### Portal independiente del alumnado

El arranque anterior incluye compose.student.yml. Con los valores locales de .env.example, gestión usa https://localhost:8443 y alumnado https://localhost:8444. Distribuir únicamente la URL raíz del portal estudiantil. No añadir /prueba. Ambos enlaces son locales y solo accesibles desde el servidor con los valores por defecto.

Extraer la segunda CA pública, una vez iniciado el gateway:

```sh
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml cp student_gateway:/data/caddy/pki/authorities/local/root.crt ./ppdd-student-root.crt
curl --cacert ppdd-student-root.crt https://localhost:8444/api/health
curl --cacert ppdd-student-root.crt https://localhost:8444/
curl --cacert ppdd-student-root.crt -o /dev/null -w '%{http_code}\n' https://localhost:8444/api/admin/status
```

La última solicitud debe devolver 404. Verificar cada CA por separado; nunca desactivar TLS. El modo localhost con puertos diferentes es solo una prueba funcional: las cookies no se aíslan por puerto.

### Requisitos para una futura red institucional autorizada

Asignar dos nombres DNS distintos, por ejemplo gestion.simulador.example y prueba.simulador.example (nombres ilustrativos, no operativos). Configurar PPDD_SITE y PPDD_STUDENT_SITE respectivamente, con resolución DNS y certificados válidos para cada nombre. No compartir el atributo Domain de cookies. Configurar BIND_HOST y STUDENT_BIND_HOST únicamente sobre interfaces autorizadas, conforme al plan de red aprobado. No publicar directamente en Internet.

Aplicar reglas de firewall/ACL con denegación por defecto: segmento de alumnado únicamente al ingreso estudiantil; segmento docente autorizado al ingreso de gestión; acceso técnico a consola solo desde red administrativa. No permitir acceso directo a PostgreSQL, backend, Docker o frontend interno. Comprobar desde un equipo estudiantil que el destino de gestión no es alcanzable, incluso conociendo su nombre, IP y puerto. Comprobar también IPv6 y rutas alternativas si existen. Conservar evidencia sin credenciales. Si no puede garantizarse el aislamiento exigido, no abrir el servicio a equipos del alumnado.

Los dos gateways comparten backend y base de datos; la separación de red no sustituye autorización por objeto. La prueba local no acredita las reglas del centro. Mantener el mismo conjunto de archivos Compose, incluidos los opcionales, para todas las operaciones de ciclo de vida.

## 4. Inicialización administrativa

Desde consola privada del servidor:

```sh
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml exec backend python bootstrap.py
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml exec backend python recovery.py enroll --pdf /tmp/ppdd-recovery.pdf
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml cp backend:/tmp/ppdd-recovery.pdf ./ppdd-recovery.pdf
```

Seguir los mensajes interactivos. El acceso web administrativo permanece bloqueado hasta configurar la recuperación. Elegir contraseña exclusiva y custodiar la respuesta secreta y los códigos fuera del servidor, con acceso limitado. Tras verificar la copia privada del PDF, eliminar el original temporal:

```sh
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml exec backend rm /tmp/ppdd-recovery.pdf
```

No publicar ni adjuntar la matriz a tickets o repositorios. No usar admin/admin como credencial web. Entrar en Administración, configurar centro ficticio, curso activo, grupos, materias y cuentas de profesorado. Entregar códigos de activación por canal privado. Separar perfiles según necesidad; comprobar que un docente no accede al panel admin.

## 5. Recursos e IA opcionales

La instalación básica no incluye materiales oficiales y no activa IA. Consultar RESOURCE_RIGHTS.md y AI_SETUP.md. El montaje privado de recursos requiere una ruta absoluta existente y autorización de derechos; añadir compose.released.yml al conjunto de archivos Compose de forma consistente. El montaje es de solo lectura y no forma parte del volumen PostgreSQL. No colocar materiales en el repositorio. La IA requiere compose.ai.yml y configuración explícita de proveedor y modelos; la corrección IA tiene un segundo indicador de activación, deshabilitado por defecto. No enviar datos personales ni activar corrección real hasta completar la validación y autorización.

## 6. Verificación y operación

- Confirmar nombre de centro y carácter no oficial, acceso por perfiles, selección de plantilla antes de abrir convocatoria y sesión ficticia.
- Comprobar esquema actual: `docker compose -f compose.yml -f compose.https.yml -f compose.student.yml exec -T db psql -U ppdd -d ppdd -Atc "SELECT version_num FROM alembic_version"` debe coincidir con la revisión de esquema prevista para el SHA instalado; 0061 es el esquema previsto para la revisión actual; 0054 es una referencia histórica.
- Detener conservando datos: `docker compose -f compose.yml -f compose.https.yml -f compose.student.yml stop`.
- Reanudar con los mismos archivos y entorno: `docker compose -f compose.yml -f compose.https.yml -f compose.student.yml up -d`.
- No utilizar `down -v` en una instalación que deba conservarse: elimina volúmenes, incluidos datos y CA interna.
- Antes de actualizar, respaldar PostgreSQL, configuración y recursos externos autorizados, comprobar restauración y conservar la referencia de código anterior. No ejecutar migraciones sobre la única copia de datos.

En Administración → Sistema → Mantenimiento puede consultar el diagnóstico y el inventario agregado de conservación. No permite eliminar datos ni acredita que existan copias recuperables.

## 7. Alcance y límites

Validación automatizada: 12/12 workflows sobre 12eb4759eb00915464946f6dc10eb1561834cc44. E12: 42/42 declaradas correctas, entorno no verificado independientemente; E1–E11 pendientes. Véase CANDIDATE_ACCEPTANCE_RECORD.md y LOCAL_ACCEPTANCE.md. Las pruebas históricas de carga no equivalen a capacidad certificada. No garantizan rendimiento en otro hardware ni conformidad normativa. La instalación en red de un centro requiere aprobación institucional, DNS y TLS adecuados, segmentación, control de acceso, procedimiento de copias y privacidad. No cambiar BIND_HOST ni abrir puertos a Internet siguiendo esta guía local. Apache-2.0 y modalidad fuente/Docker autorizadas; cumplimiento de terceros y publicación pendientes. Consultar DISTRIBUTION_CHECKLIST.md. No se ha publicado 1.0.0.

## Actualización 0062 · preferencias de IA local

Aplique la migración Alembic 0062 con el procedimiento habitual tras la copia de seguridad. Las validaciones históricas de 0061 no cubren esta revisión. La migración crea una tabla de preferencias del centro. Sin preferencias guardadas se mantiene la configuración del despliegue.

Para disponer de Ollama se requiere el complemento compose.ai.yml, SIMU_AI_ENABLED=true, SIMU_OLLAMA_URL con la dirección del servicio local accesible desde el backend y SIMU_AI_MODELS con los nombres exactos autorizados separados por comas. SIMU_AI_CORRECTION_ENABLED=true permite autorizar además la asistencia de corrección. La dirección se administra en el servidor.

En Administración → Sistema → IA local · Ollama, compruebe la conexión, seleccione los modelos permitidos, ajuste los permisos y guarde. La comprobación consulta el catálogo del servicio. Para comprobar inferencia utilice una respuesta ficticia y una rúbrica, revise la sugerencia y compruebe que puede rechazarla. Sin servicio, corrija manualmente. No envíe datos identificativos.

## Actualización 0063 · espacio docente

Haga una copia de la base de datos antes de aplicar la migración. Actualice el servidor y la interfaz juntos. Desde el directorio de despliegue ejecute `docker compose run --rm backend alembic upgrade head` con la imagen actualizada y compruebe que `alembic current` indica 0063. La reversión a 0062 elimina los autoguardados, favoritos y borradores de la papelera.

La actualización conserva las pruebas existentes. No crea cuentas, convoca sesiones ni activa Ollama. Los cinco paquetes iniciales se incorporan desde el inicio del Gestor, una vez por instalación. Revise las actividades antes de publicarlas.

En Administración → Profesorado, use el apartado de cambios colectivos para validar y después aplicar hasta 100 altas. El formato admite tres columnas simples sin encabezado ni comillas, separadas por tabuladores, comas o punto y coma. Puede pegar desde una hoja de cálculo. Ejemplo de fila ficticia

```text
docente01;docente01@example.invalid;Aplicador|Corrector
```

El alta no entrega credenciales. Genere y facilite el código individual por el canal del centro. Cambiar permisos en lote cierra las sesiones de las cuentas afectadas.

Para preparar el siguiente curso, créelo en Cursos académicos y abra Grupos → Copiar grupos de otro curso o importar CSV. Elija primero el destino y luego el origen. Pulse Previsualizar copia. Revise las capacidades y retire las filas que ya existan en destino. Si edita las filas, vuelva a previsualizarlas antes de confirmar. La operación conserva el curso activo y excluye las cuentas, convocatorias, tarjetas y resultados.

## Actualización 0064 · idiomas simultáneos

Antes de actualizar, realiza y comprueba una copia de la base de datos. Actualiza juntos el servidor y la interfaz. El arranque de Compose aplica la migración. Las series anteriores conservan sus seis partes y su censo. La versión 0064 añade la asignación de idioma por plaza anónima y permite varios modelos en un mismo horario. Una vez creados repartos hay que restaurar la copia previa para volver a 0063.

Para añadir otro idioma, registra la materia activa con su código de idioma en Administración y prepara dos versiones de examen compatibles. La planificación utiliza el catálogo del centro. Los modelos de ejemplo automáticos de idiomas son Inglés y Francés.
