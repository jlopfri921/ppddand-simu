# IA local opcional — Ollama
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

En el banco de preguntas, abrir Conexión con inteligencia artificial local y comprobar modelos. No se descargan modelos automáticamente. Desactivar mediante SIMU_AI_ENABLED=false y recrear backend con los mismos archivos Compose. El catálogo y las pruebas funcionan sin IA. Pendiente generación efectiva de preguntas y prueba real de conexión.
