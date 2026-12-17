# Simulador Pruebas de Diagnóstico Andalucía

**PPDDAND-SIMU · Simulador educativo independiente y no oficial**

Aplicación para preparar, realizar y analizar simulacros digitales de evaluación de diagnóstico en centros educativos. Identifica el centro configurado y permite seleccionar una plantilla clásica o moderna antes de abrir cada convocatoria.

> **1.0.0 RC3 · esquema 0064**. Paquete para aceptación interna con datos ficticios. La distribución pública y el uso institucional requieren decisiones independientes. Ollama está en **beta**, desactivado por defecto.


**Autor de la aplicación y del manual docente** · Jorge López Frías

## Primer simulacro

1. **Windows**. Con Docker Desktop en modo Linux abre [Probar.bat](Probar.bat). Sigue la [guía de prueba](LEEME-PRUEBA.md) para comprobar las dos autoridades públicas locales. En **Linux** sigue la [guía del instalador](packaging/linux/LEEME-Linux.txt) y ejecuta `ppddand probar`.
2. En el servidor local entra en [Gestión](https://localhost:8443) con **Acceso docente**, usuario `docente` y la clave que has elegido para la muestra. Abre **Gestor → Aplicación → Programar simulacro**.
3. Elige **Planificar jornadas** para combinar materias o **Convocar un modelo** para una prueba suelta. Prepara una jornada técnica y abre **Convocatorias**. Asigna aplicadores y prepara las tarjetas del grupo por materia e idioma.
4. Genera el PDF de las dos partes, comprueba los tiempos individuales y abre la primera. En otra ventana del mismo equipo comprueba el [puesto](https://localhost:8444/?comprobar=1) y entra en el [portal del alumnado](https://localhost:8444) con los tres datos de una misma tarjeta.
5. Tras entregar, utiliza la tarjeta de la segunda parte con la misma plaza. Para practicar una sola parte de un borrador técnico, crea un ensayo independiente y utiliza el código de la copia.

Consulta el [protocolo de aula](docs/ENSAYO_AULA.md) antes de utilizar varios equipos. La instalación completa tiene su propio [procedimiento de alta](docs/INSTALLATION.md).

## Instalación con dos subdominios

La instalación completa puede servir gestión y alumnado en dos nombres HTTPS del mismo dominio sin cambiar los accesos locales. Sigue la [guía del complemento](dominio/LEEME.txt). En Windows ejecuta [Dominio-Windows.bat](dominio/Dominio-Windows.bat). En Linux abre la carpeta dominio y ejecuta `python3 dominio.py configurar` y `python3 dominio.py iniciar`. Utiliza redes autorizadas distintas y comprueba la separación antes de repartir tarjetas. La muestra docente queda excluida.

## Funcionalidades

| Espacio | Funciones |
|---|---|
| Administración | Identidad institucional, cursos, materias, grupos, capacidad, permisos docentes, mantenimiento e inventario de conservación de solo lectura |
| Gestión docente | Banco de preguntas, estímulos, rúbricas, multimedia, perfiles, constructor de exámenes, campañas y convocatorias |
| Aplicación | Credenciales privadas, supervisión, temporización, escucha e incidencias |
| Alumnado | Realización con dos plantillas, navegación, guardado y entrega |
| Corrección | Automática, manual y agrupada con rúbricas |
| Análisis | Resultados agregados, indicadores curriculares y comparaciones contextualizadas |
| Informes | Borradores, planes de mejora, PDF y Word editable |

La administración técnica es independiente de las cuentas docentes. Los permisos de gestión, aplicación, corrección, análisis, informes y dirección se combinan según responsabilidad y asignación.

## Arquitectura

React + TypeScript + Vite, FastAPI + Python, PostgreSQL + Alembic, Nginx y Docker Compose. HTTPS local mediante Caddy. La [integración con Ollama](docs/AI_SETUP.md) es opcional y está en pruebas. Los recursos privados autorizados pueden montarse en solo lectura.

## Probar en Windows con datos ficticios

Con Docker Desktop en modo Linux, extrae el ZIP completo en una carpeta nueva y abre `Probar.bat`. Elige una clave privada para **docente** y sigue la [guía de prueba](LEEME-PRUEBA.md) antes de acceder. Encontrarás dos grupos y cinco borradores con 100 actividades en total. El lanzador utiliza un proyecto Docker separado. Para detenerlo conservando los cambios, usa `Detener-Prueba.bat`.

## Inicio local

Seguir íntegramente la [guía de instalación](docs/INSTALLATION.md). Requiere Docker y Compose v2 compatible, configuración de .env con secreto propio y confianza explícita en la CA local. Desde la raíz:

```sh
docker compose -f compose.yml -f compose.https.yml -f compose.student.yml up --build -d
```

Acceso local de gestión en https://localhost:8443 y portal exclusivo del alumnado en https://localhost:8444 (cada gateway requiere confiar en su propia CA). El acceso del alumnado se realiza desde la raíz de su URL, no desde /prueba. Para una red institucional se requieren nombres DNS diferenciados y restricciones de red; véase la guía de instalación. Acceso administrativo tras verificar el certificado y completar la inicialización administrativa por consola. No exponer a Internet, no utilizar credenciales reales de Séneca ni introducir datos personales. No ejecutar down -v sobre una instalación que deba conservarse.

## Documentación

| Guía | Destinatario |
|---|---|
| [Instalación](docs/INSTALLATION.md) | Responsable técnico |
| [Administración](docs/ADMIN_GUIDE.md) | Administrador |
| [Gestión docente](docs/TEACHER_GUIDE.md) | Dirección y gestores autorizados |
| [Aplicación](docs/APPLICATOR_GUIDE.md) | Aplicadores |
| [Corrección](docs/CORRECTION_GUIDE.md) | Correctores |
| [Análisis e informes](docs/REPORTS_GUIDE.md) | Analistas, responsables de informes y dirección |
| [Prueba en Windows](LEEME-PRUEBA.md) | Profesorado y responsables de la prueba |
| [Copias y restauración](docs/BACKUP_RESTORE.md) | Responsable técnico |
| [Resolución de incidencias](docs/TROUBLESHOOTING.md) | Personal autorizado |

[Índice documental completo](docs/README.md) · [Historial de cambios](CHANGELOG.md)

## Validación y límites

La [guía de aceptación](docs/LOCAL_ACCEPTANCE.md) separa las comprobaciones automáticas del ensayo en el centro. Comprueba los resultados de GitHub Actions sobre el commit indicado en el paquete. Las actas de versiones anteriores se conservan como histórico.

## Licencias y distribución

El código propio cuyos derechos permitan concederla se licencia bajo [Apache License 2.0](LICENSE). Los componentes y recursos de terceros conservan sus condiciones originales. La modalidad inicial autorizada es código fuente y recetas Docker, sin recursos oficiales ni imágenes precompiladas. La publicación estable sigue sin autorización.

- [Avisos de terceros](THIRD_PARTY_NOTICES.md) e [inventario de dependencias](docs/THIRD_PARTY_INVENTORY.md).
- [Cumplimiento de código fuente de terceros](docs/SOURCE_COMPLIANCE.md).
- [Derechos de los recursos educativos](docs/RESOURCE_RIGHTS.md).
- [Revisión de distribución](docs/F3_01E_DISTRIBUTION_REVIEW.md) y [lista de comprobación](docs/DISTRIBUTION_CHECKLIST.md).

Los materiales oficiales no forman parte del paquete público previsto. Su aprovisionamiento local requiere comprobar los derechos aplicables y utilizar el montaje privado opcional descrito en la documentación. No publicar imágenes precompiladas ni paquetes de recursos hasta completar las correspondientes comprobaciones de distribución. Los modelos de IA externos conservan sus propias licencias.

## Instaladores Linux

La guía [LEEME-Linux.txt](packaging/linux/LEEME-Linux.txt) describe el paquete Debian y el instalador personal. Para construir ambos desde una copia Git en Linux con Python 3, Bash, GNU tar, unzip y dpkg-deb, ejecuta `bash packaging/linux/build.sh` desde la raíz. Usa una carpeta de salida nueva con `bash packaging/linux/build.sh otra-carpeta` si ya existe out-linux. La construcción empaqueta el commit actual sin incorporar archivos locales privados. El flujo Linux installers verifica la instalación con Docker en Ubuntu.

### Piloto de aula en Linux

Los instaladores arrancan en modo local. Para abrir solo el portal del alumnado, inicia primero la muestra y consulta la interfaz autorizada con `ip -br -4 addr`. Ejecuta `ppddand aula IP/PREFIJO` con la dirección privada del servidor. Distribuye únicamente la autoridad pública del portal estudiantil tras verificar su huella. Vuelve al modo local con `ppddand local`. En la instalación completa añade `--completa` a los dos comandos. Consulta el apartado del piloto en la guía Linux antes de cambiar de modo.

Antes de repartir las tarjetas, abre en cada puesto la URL estudiantil con `/?comprobar=1`. Permite comprobar conexión, teclado, legibilidad y sonido. El indicador de ayuda es local. No consulta sesiones, respuestas ni audios del examen.
