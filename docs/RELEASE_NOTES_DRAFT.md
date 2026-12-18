# PPDDAND-SIMU 1.0.0 · esquema 0064

Paquete fuente para aceptación interna. Simulador educativo independiente de la Junta de Andalucía. Utiliza datos ficticios.

## Qué incluye

- Perfiles de gestión, aplicación, corrección, análisis e informes. La administración técnica dispone de un acceso independiente.
- Modelos de ejemplo, banco de actividades, rúbricas, recursos y dos diseños para el alumnado.
- Simulacro completo de 2.º ESO con Lengua, Matemáticas e Inglés o Francés. Las clases mixtas comparten las materias comunes. Cada alumno realiza seis partes de 30 minutos con posibilidad de adaptación individual.
- Corrección automática y docente, seguimiento e informes. [Ollama](AI_SETUP.md) está en beta, apagado de forma predeterminada. Se conservan las preferencias del centro. La prueba con un modelo real queda pendiente.

## Revisión RC5

El escritorio presenta tareas según los permisos y señala la próxima prueba. El modo sencillo guía la planificación en cinco pasos. El avanzado mantiene la vista completa. La ayuda explica la tarea actual. Las adaptaciones se confirman por puesto antes de repartir las tarjetas. No cambia el esquema de datos.

## Revisión RC4

El asistente de [red y acceso](../dominio/RED.md) prepara perfiles para las instalaciones de Windows y Linux. Conserva los portales locales y separa el cambio de red de los datos educativos. Los servicios externos y los permisos de red requieren validación en destino.

## Revisión RC3

La actividad «Recogida de residuos» identifica expresamente las zonas A, B y C. La corrección se aplica a nuevas cargas del ejemplo. Las instalaciones existentes conservan sus borradores y versiones. Si ya existe el estímulo, crea una revisión con A = 12 kg, B = 18 kg y C = 30 kg y revisa las preguntas asociadas antes de publicar un nuevo modelo. Consulta el [ensayo de aula](ENSAYO_AULA.md).

## Instalación y actualización

Para una muestra aislada en Windows consulta [LEEME-PRUEBA.md](../LEEME-PRUEBA.md). Usa Docker Desktop, abre Probar.bat e inicia sesión como docente con tu clave. Para el entorno completo sigue la [guía de instalación](INSTALLATION.md).

Conserva una copia verificada de la base de datos y la configuración antes de actualizar. La última candidata con esquema 0064 y esta revisión comparten esquema. Si partes de una anterior, restaura la copia al volver atrás.

## Alcance de distribución

El paquete incluye código y recetas de construcción. Los recursos oficiales y las imágenes de contenedores precompiladas quedan excluidos. Consulta [distribución](DISTRIBUTION_CHECKLIST.md) y [aceptación](LOCAL_ACCEPTANCE.md). La validación en el centro, la revisión de accesibilidad y la autorización de publicación deben registrarse por separado.
