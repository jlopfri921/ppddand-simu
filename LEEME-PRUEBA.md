# PPDDAND-SIMU · Prueba local para Windows

Versión interna 1.0.0 · esquema 0064 · Solo para datos ficticios. El simulador es independiente de la Junta de Andalucía.

## Primer inicio

1. Abre Docker Desktop con contenedores Linux. Necesitas Docker Compose 2.24.4 o posterior y conexión a Internet para construir las imágenes. Deja libres los puertos 8443 y 8444.
2. Extrae el ZIP completo en una carpeta nueva, por ejemplo C:\SimuladorPrueba. Abre la carpeta ppddand-simu. Ejecuta Probar.bat desde allí. El lanzador usa CMD y Docker Desktop. No ejecuta archivos de PowerShell ni requiere Python instalado en Windows.
3. Espera a que se construyan los contenedores. Elige una contraseña exclusiva de 12 a 256 caracteres para el usuario docente y repítela. Mientras la escribes no se muestran caracteres.
4. El lanzador extrae las dos autoridades públicas locales de Caddy y muestra sus huellas SHA-256. Comprueba su procedencia y contrasta las huellas con certutil -hashfile prueba-gateway.crt SHA256 y certutil -hashfile prueba-student_gateway.crt SHA256 antes de confiar en ellas. En un perfil de pruebas autorizado, usa el almacén de certificados del usuario de pruebas. Los archivos son prueba-gateway.crt y prueba-student_gateway.crt. No ignores advertencias HTTPS. Al terminar el ensayo retira la confianza en ambas autoridades del perfil de pruebas.
5. Entra en https://localhost:8443 y pulsa Acceso docente. El usuario es docente. Usa la clave del paso 3. Selecciona Gestor.

## Programar el primer ensayo

En **Gestor → Aplicación → Programar simulacro** elige la tarea que necesitas.

- **Planificar jornadas** permite entre una y tres jornadas con dos partes por alumno y día. Para Lengua y Matemáticas basta con dos jornadas. Para combinar Inglés y Francés el mismo día, selecciona **Idiomas simultáneos** y comprueba el total de cada grupo. Si todos realizan ambos idiomas, usa dos jornadas distintas.
- **Convocar un modelo** permite programar una parte para varios grupos. Elige la finalidad y la materia. Para practicar con los ejemplos de 2.º ESO, selecciona **Ensayo técnico** y, si falta el modelo, **Preparar ejemplo**. Elige la parte, los grupos y el horario. Con versiones publicadas y horario común puedes asignar responsables en el mismo paso.
- **Series creadas** muestra el censo, la planificación y el seguimiento por jornada.
- **Convocatorias por modelo** permite comprobar las convocatorias de las campañas por grupo. En **Aplicación → Convocatorias** encontrarás también las pruebas independientes y las acciones para preparar tarjetas y abrir la sesión.

El ensayo técnico utiliza exclusivamente datos ficticios. Preparar ejemplos no los publica para uso educativo. Antes de abrir cualquier parte revisa la plantilla, los responsables y los tiempos individuales.

## Escritorio del profesorado

En **Mis perfiles**, elige una tarea o abre el perfil completo. Los botones dependen de los permisos de la cuenta. Las cifras se consultan al entrar o volver al escritorio. El guion indica que el recuento aún no está disponible.

- **Simulacro completo** abre la preparación de las seis partes de 2.º ESO.
- **Por preparar** abre los borradores de convocatorias que has creado. **En curso** muestra las abiertas. Busca por materia, grupo, título, parte o identificador. Usa **Quitar filtros** para recuperar la lista completa.
- **Aplicar o supervisar** muestra las convocatorias pendientes o abiertas que tienes asignadas.
- **Por corregir** cuenta convocatorias con entregas sin iniciar o con correcciones pendientes. Abre esa selección para revisar las respuestas. Para consultar las finalizadas, selecciona **Evaluación completa**.
- **Análisis** e **Informes** se abren desde sus respectivos perfiles.

Los accesos de convocatorias y aplicación de **Mis tareas** abarcan todos los cursos y niveles y restablecen esos dos filtros. Para conservar tu selección, entra con **Abrir Gestor** o **Abrir Aplicador**. Los recuentos del inicio del gestor sí respetan el curso y nivel seleccionados.

## Actualizar la prueba anterior sin cambiar de usuario

1. Cierra las ventanas de la prueba y ejecuta Detener-Prueba.bat en la carpeta anterior.
2. Extrae el nuevo ZIP por separado. En la instalación anterior renombra frontend y backend con un sufijo de respaldo que no esté en uso. Copia las dos carpetas completas frontend y backend del nuevo paquete en su lugar. Esta actualización necesita ambas.
3. Ejecuta Probar.bat desde la carpeta anterior. Deja intacto su archivo .env.preview y conserva los volúmenes de Docker. En el navegador pulsa Ctrl + F5. Si el esquema es el mismo, para volver al diseño anterior detén la prueba, intercambia las carpetas y vuelve a arrancar.
4. Si prefieres una muestra independiente, sigue los pasos de primer inicio en una carpeta nueva con la otra instalación detenida.

## Simulacro completo de 2.º ESO

1. En Acceso docente → Gestor → Exámenes → Simulacro completo elige una materia o las tres. También puedes abrirlo desde Creación guiada → Preparar desde los modelos.
2. Elige Inglés o Francés, la plantilla y los modelos. Se usan los cinco originales de 20 preguntas de tus borradores. Si falta uno, revisa Modelos de ejemplo. Un modelo instalado por otro gestor no se copia automáticamente a tu cuenta.
3. Pulsa Revisar para ver el reparto. Cada parte tiene 10 preguntas y 30 minutos. En Matemáticas se comparte el estímulo de la unidad central, con preguntas distintas. La primera parte de Lengua y la del idioma incluyen escucha colectiva. Usa el constructor para comprobar que se oyen los audios en el dispositivo del aula.
4. Abre Referencias curriculares y comprueba la adecuación de cada actividad. Tener códigos vinculados no acredita la validación docente. Los tiempos requieren un ensayo con tu grupo.
5. Pulsa Crear borradores pendientes. La misma revisión y plantilla recupera las partes que conservan sus códigos, sin descartar los cambios. Cambiar la plantilla o la revisión de origen crea otro conjunto. Revisa las versiones antes de publicar y organizar las jornadas en Programar simulacro → Planificar jornadas. Por sí sola esta acción no crea tarjetas ni abre la prueba.

## Recorrido recomendado

- En Inicio pulsa el título de un borrador para editarlo o Ver todos para consultar la lista completa. Hay cinco exámenes de 20 preguntas para 2.º de ESO. En el constructor abre La Campiña en cifras. Revisa las unidades y la vista previa.
- En Creación guiada puedes abrir un ejemplo por materia, preparar 2 × 30 minutos de una sola materia o 6 × 30 de Lengua, Matemáticas e Inglés o Francés. Las partes tienen ejemplos breves editables o pueden empezar en blanco. La selección curricular es orientativa. Revisa los criterios y añade actividades y audios según la prueba.
- Abre las partes para editar sus datos. Desde Crear actividades pasa a Revisar examen, confirma los derechos de uso y guarda el conjunto. Se crean borradores independientes. Revisa y publica cada uno antes de programar las tres jornadas en Programar simulacro → Planificar jornadas.
- En la preparación de cada convocatoria, selecciona las plazas antes del reparto, asigna la duración autorizada y confirma. Para una ampliación durante una parte activa, usa Supervisión → Ampliar tiempo individual. La duración total no puede superar 240 minutos. El ajuste no se copia automáticamente a otras partes. El alumnado puede cambiar el tamaño de letra, el contraste y la disposición de lectura.
- Desde Bibliotecas abre el banco de preguntas, las rúbricas, los estímulos, los recursos multimedia, los recursos liberados o el inventario. En Generar desde el banco desmarca Solo validadas para ver el material de prueba. La colección de muestra se deja como borrador para revisión docente.
- Vuelve al escritorio y explora los perfiles. Aplicación y corrección no tendrán encargos hasta preparar una convocatoria. Los grupos 2 ESO A y B están disponibles en 2026-2027.
- https://localhost:8444 es el ingreso independiente del alumnado. Necesita una convocatoria abierta y tarjetas generadas para esa sesión. La clave docente no es una tarjeta de alumno. No hay convocatorias abiertas al instalar la muestra.

## Si algo se interrumpe

- Si se corta la primera carga de los cinco exámenes, vuelve a ejecutar Probar.bat. La creación del docente, los dos grupos y las actividades se confirma en conjunto. Si el corte fue anterior a la confirmación, el programa volverá a solicitar una contraseña.
- Si Docker aún está arrancando, espera a que el motor esté disponible. Si los puertos están ocupados, detén la otra instalación con su propio lanzador antes de repetir.
- Si la muestra ya funciona, continúa usando la misma carpeta. Una extracción nueva, sin el archivo .env.preview anterior, inicia una muestra distinta. No borres la carpeta anterior ni los volúmenes para resolver un error de acceso.
- Si necesitas ayuda, comparte el mensaje de error sin incluir tu clave, datos de aula, certificados ni archivos .env.

## Detener y volver a entrar

Ejecuta Detener-Prueba.bat. Vuelve a abrir Probar.bat en la misma carpeta para conservar los cambios. La prueba mantiene un proyecto Compose propio, identificado a partir de .env.preview. Conserva el archivo en privado y no lo modifiques ni lo compartas. No se crean cuentas de administrador ni se activa Ollama. Evita usar a la vez otra instalación de localhost en los mismos puertos.

Para el procedimiento completo de centro, incluido el alta del administrador y la recuperación, consulta docs/INSTALLATION.md. El lanzador Iniciar-Simulador.bat pertenece a esa instalación separada. No uses la muestra para datos reales.

## Inglés y Francés en una misma clase

1. En **Simulacro completo**, selecciona **Inglés y Francés a la vez**. Marca las clases, escribe el total real y reparte las plazas. Por ejemplo, en 2 ESO A puedes indicar 28 en total, 20 de Inglés y 8 de Francés. Las plazas 1 a 20 harán Inglés y las 21 a 28, Francés. Mantén ese orden también en las materias comunes. Usa solo datos ficticios.
2. Pulsa **Guardar reparto**. Se conserva la última distribución de tu cuenta para recuperarla al programar. La preparación de modelos es independiente del censo. Revisa los ocho borradores y genera las versiones. Cada alumno hará seis partes de 30 minutos.
3. En **Aplicación → Programar simulacro → Planificar jornadas**, marca **Repartir la clase por idiomas** y pulsa **Recuperar reparto guardado**. También puedes introducir allí el reparto directamente. Elige dos modelos por materia y los horarios. El ensayo técnico acepta versiones sin publicar. El simulacro educativo requiere publicación.
4. Revisa antes de crear la serie. La creación fija las plazas de cada clase. Un idioma a cero no genera convocatoria para esa clase. En **Convocatorias**, prepara las tarjetas de cada parte y los tiempos individuales. El número de tarjetas corresponde a las plazas asignadas.
5. Si los audios son colectivos, organiza espacios de escucha separados para los idiomas simultáneos. La aplicación no asigna aulas automáticamente.

Para actualizar desde 0063, guarda antes una copia de la base de datos. El inicio con Compose aplica el esquema 0064. Si necesitas volver a la versión anterior tras crear repartos, restaura también la copia de la base de datos.

## Ollama · Beta en pruebas

La muestra funciona sin Ollama. La integración está incluida y desactivada por defecto. En el despliegue completo puedes configurarla siguiendo [AI_SETUP.md](docs/AI_SETUP.md) y activar los modelos en Administración → Sistema → Ollama · Beta. La generación de preguntas y las propuestas de corrección requieren revisión docente. El funcionamiento con un modelo real queda pendiente de prueba.
