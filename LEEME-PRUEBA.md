# PPDDAND-SIMU · Prueba local para Windows

Versión interna 1.0.0-rc.1 · esquema 0063 · Solo para datos ficticios. El simulador es independiente de la Junta de Andalucía.

## Primer inicio

1. Abre Docker Desktop con contenedores Linux. Necesitas Docker Compose 2.24.4 o posterior y conexión a Internet para construir las imágenes. Deja libres los puertos 8443 y 8444.
2. Extrae el ZIP completo en una carpeta nueva, por ejemplo C:\SimuladorPrueba. Abre la carpeta ppddand-simu. Ejecuta Probar.bat desde allí. El lanzador usa CMD y Docker Desktop. No ejecuta archivos de PowerShell ni requiere Python instalado en Windows.
3. Espera a que se construyan los contenedores. Elige una contraseña exclusiva de 12 a 256 caracteres para el usuario docente y repítela. Mientras la escribes no se muestran caracteres.
4. El lanzador extrae las dos autoridades públicas locales de Caddy y muestra sus huellas SHA-256. Comprueba su procedencia y contrasta las huellas con certutil -hashfile prueba-gateway.crt SHA256 y certutil -hashfile prueba-student_gateway.crt SHA256 antes de confiar en ellas. En un perfil de pruebas autorizado, usa el almacén de certificados del usuario de pruebas. Los archivos son prueba-gateway.crt y prueba-student_gateway.crt. No ignores advertencias HTTPS. Al terminar el ensayo retira la confianza en ambas autoridades del perfil de pruebas.
5. Entra en https://localhost:8443 y pulsa Acceso docente. El usuario es docente. Usa la clave del paso 3. Selecciona Gestor.

## Actualizar la prueba d6362f36f914 sin cambiar de usuario

1. Cierra las ventanas de la prueba y ejecuta Detener-Prueba.bat en la carpeta anterior.
2. Extrae el nuevo ZIP por separado. En la instalación anterior cambia el nombre de la carpeta frontend a frontend-anterior. Copia la carpeta frontend completa del paquete nuevo en su lugar.
3. Ejecuta Probar.bat desde la carpeta anterior. Deja intacto su archivo .env.preview y conserva los volúmenes de Docker. En el navegador pulsa Ctrl + F5. Para volver al diseño anterior, detén la prueba, intercambia las carpetas y vuelve a arrancar.
4. Si prefieres una muestra independiente, sigue los pasos de primer inicio en una carpeta nueva con la otra instalación detenida.

## Recorrido recomendado

- En Inicio pulsa el título de un borrador para editarlo o Ver todos para consultar la lista completa. Hay cinco exámenes de 20 preguntas para 2.º de ESO. En el constructor abre La Campiña en cifras. Revisa las unidades y la vista previa.
- En Creación guiada prueba el ejemplo del museo. Incluye una pregunta automática y una abierta con rúbrica. Cambia el diseño entre Clásico y Moderno en los datos generales.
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
