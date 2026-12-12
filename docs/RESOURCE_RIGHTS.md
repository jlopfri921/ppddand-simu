# Derechos de recursos educativos

Revisión: 2026-12-12. Política preventiva de distribución; no concede permisos ni certifica derechos de recursos individuales.

## Fuentes oficiales

- https://www.juntadeandalucia.es/educacion/portales/web/evaluacion-educativa/evaluacion-alumnado/evaluacion-de-diagnostico/recursos-liberados : finalidad de preparación y familiarización con las pruebas.
- https://www.juntadeandalucia.es/informacion/legal.html : CC BY 3.0 para textos del portal sobre los que la Junta ostenta derechos; exige atribución, preservar sentido y no sugerir respaldo institucional. Prohíbe reproducir identificadores institucionales sin autorización expresa.
- https://www.juntadeandalucia.es/educacion/portales/web/educacion/aviso-legal : los contenidos protegidos pertenecen a sus titulares respectivos.

No extrapolar la licencia de textos del portal a todos los ZIP, cuadernillos, audios, fotografías, traducciones o ilustraciones. No se verificaron las condiciones individuales de todos los archivos.

## Política de la versión 1.0.0

- Distribuir código y ejemplos originales separados de los recursos oficiales. No incluir archivos oficiales o derivados en paquetes públicos sin autorización suficiente documentada.
- Facilitar enlaces a las descargas oficiales y aprovisionamiento local autorizado por el centro. Conservar atribuciones, curso, competencia, convocatoria, enlace, fecha de consulta, huella y evidencia de condiciones aplicables.
- Si se aplica CC BY 3.0 del portal general, reconocer visiblemente la procedencia mediante la fórmula «Información obtenida del Portal de la Junta de Andalucía», conservar el reconocimiento en términos de derivados e identificar cambios cuando proceda.
- Distinguir recursos propios, de terceros, digitalizados y generados mediante IA. La licencia del código no se extiende automáticamente a ellos.
- No usar identificadores institucionales sin permiso; mostrar nombre del centro autorizado y carácter de simulador no oficial, en ambas plantillas. Mantener pautas de corrección fuera de la vista del alumnado.

## Controles existentes comprobados en backend/released.py

- Estado inicial unverified; revisión con estados unverified, permitted y restricted y registro de revisiones.
- Previsualización desde almacén local privado, comprobación de propietario, integridad SHA-256 y manifiesto con publication_allowed=false.
- Transferencia de preguntas al banco exige revisión completed (valor efectivo reviewed), derechos permitted y variante conocida; conserva referencias y procedencia released_resource_digitized.
- Transferencia de medios incorpora confirmación explícita de derechos.

La marca permitted es una decisión del usuario autorizado, no una licencia concedida por el sistema. El manifiesto privado no acredita por sí solo todos los permisos.

## Aceptación pendiente

Verificar por recurso las condiciones originales, conservar evidencia de permiso cuando sea exigible, comprobar exclusión efectiva de archivos privados de Git, imágenes y artefactos públicos y probar que no se filtran pautas de corrección. La política no sustituye revisión jurídica. Véanse THIRD_PARTY_NOTICES.md y SOURCE_COMPLIANCE.md.

## Evidencias de protección técnica — F3.01e.05g

- Git: exclusiones preventivas en commit 3e7e590; revisión automatizada de rutas actuales e históricas en e210f9d. [Resource distribution review #1](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024437629): 216 rutas actuales y 216 históricas, cero coincidencias prohibidas. [Review #3](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537151): éxito.
- Docker: contexto backend restringido en 363d956; auditoría de rutas de aplicación en 356483b. [Container inventory #35](https://github.com/jlopfri921/ppddand-simu/actions/runs/49024537244): construcción de las cuatro imágenes y etapa Check runtime application paths for private resource files superadas. Auditoría integral aún en ejecución en el momento del registro.
- Recursos oficiales: montaje opcional de solo lectura mediante compose.released.yml; no incorporarlos a los artefactos públicos. La revisión de derechos individuales permanece a cargo del responsable autorizado.

La aceptación de los controles de detección por rutas es técnica y limitada: no analiza contenido semántico, archivos renombrados, todas las capas históricas de las imágenes ni referencias Git no accesibles al runner. No acredita permisos de uso de cada material, ni sustituye una revisión de los artefactos finales o de la exposición de pautas de corrección. La CI general #1287 todavía no tiene resultado confirmado. No autoriza publicación.
