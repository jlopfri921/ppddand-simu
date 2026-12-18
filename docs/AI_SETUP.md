# Ollama · Beta en pruebas

La versión 1.0.0 incluye esta función opcional sin validación con un modelo real. Usa solo ejemplos ficticios. El sistema funciona sin ella.
La aplicación no necesita IA para aplicar o corregir pruebas. La configuración se controla en el servidor, no en el navegador. No enviar datos de alumnado, credenciales ni documentos personales al modelo.

## Configuración
Instalar Ollama en el equipo autorizado y comprobar que el modelo elegido aparece en `ollama list`. Añadir al archivo .env local (no publicar):
```dotenv
SIMU_AI_ENABLED=true
SIMU_OLLAMA_URL=http://host.docker.internal:11434
SIMU_AI_MODELS=qwen2.5-coder:32b
```
El modelo es un ejemplo: debe estar instalado y su nombre debe coincidir exactamente con el catálogo de Ollama.

Arrancar desde la carpeta del proyecto:
```sh
docker compose -f compose.yml -f compose.ai.yml up -d --build
```
Si se utiliza HTTPS, incluir también compose.https.yml conforme a la guía de despliegue existente. En Windows con Docker Desktop, host.docker.internal identifica el anfitrión; en Linux el overlay añade host-gateway. Ollama debe escuchar en una interfaz accesible desde el contenedor. No exponer el puerto 11434 a Internet; limitar el acceso con firewall a la red autorizada de contenedores. No abrir el puerto indiscriminadamente. La accesibilidad depende del sistema operativo y su configuración.

En Administración → Sistema → Ollama · Beta, comprueba la conexión, activa la IA local, marca los modelos permitidos y guarda las preferencias. Configurar el servidor por sí solo no activa la generación. Si la instalación ya disponía de permisos guardados, revísalos al actualizar.

En el banco de preguntas abre Revisiones, IA en beta e intercambio de preguntas → Generar preguntas con Ollama. Revisa el borrador antes de publicarlo. Para detener la generación desmarca Activar IA local y guarda las preferencias. No se descargan modelos automáticamente.


## Corrección asistida de respuestas individuales con rúbrica (opcional)

La asistencia de corrección requiere además `SIMU_AI_CORRECTION_ENABLED=true` en el .env local y recrear el backend con compose.ai.yml. Ambas opciones de IA están desactivadas por defecto. No activar en un centro con respuestas reales hasta revisar la protección de datos, el entorno de inferencia, los registros del proveedor y las condiciones de uso institucional.

El corrector asignado abre una convocatoria cerrada y una pregunta individual con rúbrica. Introduce manualmente una copia revisada y desidentificada de la respuesta, comprueba también el enunciado y la rúbrica, confirma la revisión de privacidad y selecciona un modelo autorizado. No se envían automáticamente las respuestas originales. La revisión manual no garantiza anonimización: si hay dudas, utilizar exclusivamente la corrección convencional.

La propuesta contiene niveles y justificación; el servidor calcula la puntuación y conserva un historial separado. Solo una decisión expresa de aceptación o modificación actualiza la puntuación. El rechazo no la altera. Si otro docente cambia la revisión, no puede aplicarse una propuesta obsoleta. La IA no está disponible para rúbricas agrupadas en esta integración inicial. Desactivar la generación no elimina el historial previo.

### Comprobación local con datos sintéticos

1. Crear una convocatoria ficticia con respuesta abierta y rúbrica de dos criterios.
2. Asignar un corrector independiente y completar la prueba sin datos personales.
3. Activar ambos indicadores y comprobar el modelo instalado.
4. Generar una propuesta con texto sintético revisado; comprobar niveles y justificación y que la nota no cambia.
5. Rechazar, generar otra y aceptar o modificar expresamente; verificar historial y nota.
6. Desactivar IA y comprobar que la corrección convencional sigue disponible.

Evidencia automatizada: CI #1343 valida contratos; Database upgrade #5 valida migración 0053; Candidate clean installation #18 valida permisos HTTPS y transacciones reales con inferencia determinista. La prueba Chromium de la nueva interfaz y una inferencia real local siguen pendientes de confirmación. No constituye certificación de privacidad ni validación pedagógica del modelo.
