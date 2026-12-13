# Notas de publicación — borrador interno

No publicar. Versión estable 1.0.0 aún no autorizada; código candidato 1.0.0-rc.1, esquema 0061, SHA evaluado 12eb4759eb00915464946f6dc10eb1561834cc44.

## Para centros educativos

Simulador educativo independiente y no oficial para preparar, aplicar, corregir y analizar pruebas de diagnóstico. Identidad configurable del centro, portal independiente del alumnado, dos plantillas, permisos docentes, banco de contenidos, modelos, campañas, supervisión, corrección e informes PDF/Word. IA local opcional con revisión humana.

## Instalación de ensayo

Docker con Compose compatible; consultar [instalación](INSTALLATION.md), [administración](ADMIN_GUIDE.md) y [protocolo local](LOCAL_ACCEPTANCE.md). Windows dispone de lanzadores BAT en la raíz. Usar una copia nueva, puertos locales 8443 (gestión) y 8444 (alumnado), verificar las dos CA y configurar recuperación administrativa. No introducir datos reales ni exponer a Internet. Para uso institucional se requieren DNS diferenciados y ACL; los puertos locales no aíslan cookies por sí solos.

## Evidencias y límites

Doce workflows superados en el SHA evaluado; E12 42/42 declaradas correctas, entorno no verificado independientemente. E1–E11 pendientes, incluidos arranque Windows y Ollama real. No se garantiza capacidad de producción ni equivalencia oficial. Consultar [acta](CANDIDATE_ACCEPTANCE_RECORD.md).

## Distribución prevista

Código y recetas de construcción local: modalidad autorizada. No incluir recursos oficiales, datos personales, secretos, modelos ni imágenes precompiladas. Licencia Apache-2.0 autorizada para código propio; avisos de terceros y derechos sujetos a revisión. No existe ZIP definitivo aprobado ni huella publicada. Consultar [lista de distribución](DISTRIBUTION_CHECKLIST.md).

## Puerta de publicación

Cerrar pruebas pendientes y defectos bloqueantes, revisar licencia y derechos, comprobar paquete exacto y obtener autorización expresa. No crear tag, release, fusión o cambio de visibilidad por este borrador.
