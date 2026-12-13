# Simulador Pruebas de Diagnóstico Andalucía

**PPDDAND-SIMU · Simulador educativo independiente y no oficial**

Aplicación para preparar, realizar y analizar simulacros digitales de evaluación de diagnóstico en centros educativos. Identifica el centro configurado y permite seleccionar una plantilla clásica o moderna antes de abrir cada convocatoria.

> Estado actual: 1.0.0-rc.1, candidata interna pendiente de aceptación. No se ha publicado ni etiquetado la candidata. No existe todavía una release 1.0.0. Uso exclusivo con datos ficticios en un entorno autorizado y aislado.

## Funcionalidades

| Espacio | Funciones |
|---|---|
| Administración | Identidad institucional, cursos, materias, grupos, capacidad, permisos docentes, mantenimiento e inventario de conservación de solo lectura |
| Gestión docente | Banco de preguntas, estímulos, rúbricas, multimedia, perfiles, constructor de exámenes, campañas y convocatorias |
| Aplicación | Credenciales privadas, supervisión, temporización, escucha e incidencias |
| Alumnado | Realización con dos plantillas, navegación, guardado y entrega |
| Corrección | Automática, manual, agrupada y asistencia IA opcional supervisada |
| Análisis | Resultados agregados, indicadores curriculares y comparaciones contextualizadas |
| Informes | Borradores, planes de mejora, PDF y Word editable |

La administración técnica es independiente de las cuentas docentes. Los permisos de gestión, aplicación, corrección, análisis, informes y dirección se combinan según responsabilidad y asignación.

## Arquitectura

React + TypeScript + Vite, FastAPI + Python, PostgreSQL + Alembic, Nginx y Docker Compose. HTTPS local mediante Caddy. Ollama opcional, desactivado por defecto. Los recursos privados autorizados pueden montarse en solo lectura.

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
| [Configuración IA](docs/AI_SETUP.md) | Responsable técnico y docentes autorizados |
| [Copias y restauración](docs/BACKUP_RESTORE.md) | Responsable técnico |
| [Resolución de incidencias](docs/TROUBLESHOOTING.md) | Personal autorizado |

[Índice documental completo](docs/README.md) · [Historial de cambios](CHANGELOG.md)

## Validación y límites

La revisión de validación 92c89d0 ha superado la instalación limpia con esquema 0061, actualización de base de datos, inventarios de dependencias y contenedores, auditoría de dependencias, política de redes, secretos y distribución de recursos. Revisiones anteriores acreditan restauración de PostgreSQL y simulación de 60 alumnos en dos grupos (hasta 30 trabajadores concurrentes de realización). CI integral y recuperación para el SHA definitivo permanecen pendientes. Estas evidencias corresponden a revisiones concretas; no garantizan capacidad de producción ni equivalencia oficial. Consultar [registro de aceptación](docs/F3_02_CANDIDATE_ACCEPTANCE.md). La recuperación administrativa mediante código de un solo uso se verificó en la candidata #36. Pendientes: Ollama real, comprobaciones manuales de accesibilidad y documentos, aceptación de un SHA definitivo. No se acredita conformidad normativa ni autorización para datos reales.

## Licencias y distribución

El código propio está pendiente de una decisión explícita de licencia por sus titulares. La disponibilidad del repositorio no implica una concesión general de derechos de redistribución.

- [Avisos de terceros](THIRD_PARTY_NOTICES.md) e [inventario de dependencias](docs/THIRD_PARTY_INVENTORY.md).
- [Cumplimiento de código fuente de terceros](docs/SOURCE_COMPLIANCE.md).
- [Derechos de los recursos educativos](docs/RESOURCE_RIGHTS.md).
- [Revisión de distribución](docs/F3_01E_DISTRIBUTION_REVIEW.md) y [lista de comprobación](docs/DISTRIBUTION_CHECKLIST.md).

Los materiales oficiales no forman parte del paquete público previsto. Su aprovisionamiento local requiere comprobar los derechos aplicables y utilizar el montaje privado opcional descrito en la documentación. No publicar imágenes precompiladas ni paquetes de recursos hasta completar las correspondientes comprobaciones de distribución. Los modelos de IA externos conservan sus propias licencias.
