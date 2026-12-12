# Ciclo de vida y minimización de los informes

## Alcance
El simulador genera borradores privados de informes educativos agregados, no informes oficiales. El destinatario indicado no recibe acceso ni comunicaciones automáticas.

## Datos y conservación
- La tabla report_drafts conserva el contenido de la revisión actual, titular, identificador y fechas de creación y actualización.
- La revisión sustituye el contenido activo; no constituye un archivo histórico de versiones.
- Los campos libres deben limitarse a necesidades y medidas educativas, sin nombres, identificadores ni datos de salud del alumnado. Las advertencias no equivalen a detección automática de datos personales.
- Los resultados sujetos a supresión no deben recuperarse mediante comparaciones, revisiones ni exportaciones.
- El titular puede eliminar su borrador activo. La eliminación no afecta a archivos previamente descargados, copias de seguridad ni eventos de auditoría.
- La retirada de permisos impide nuevas solicitudes autorizadas, pero no elimina automáticamente los borradores existentes.
- La auditoría conserva metadatos de operaciones, no el contenido del informe. No acredita la recepción ni la conservación efectiva de un archivo por el destinatario.

## Decisiones institucionales pendientes antes del uso real
El responsable del tratamiento debe establecer y documentar los plazos de conservación, revisión periódica de borradores, tratamiento de cuentas desactivadas, caducidad de copias de seguridad, acceso a auditorías y procedimiento de eliminación o recuperación autorizada. No se fija un plazo universal ni se habilita un borrado automático sin dicha decisión.

## Riesgos residuales
Las medias agregadas y la supresión de celdas pequeñas no garantizan anonimización; las comparaciones longitudinales y el conocimiento externo pueden permitir inferencias. Los archivos exportados quedan fuera de los controles de sesión del simulador. La evaluación técnica no acredita por sí sola el cumplimiento normativo. El uso con datos reales requiere aceptación institucional documentada.

## Verificación
Comprobar titularidad, revocación, eliminación del registro activo y persistencia de metadatos de auditoría sin contenido educativo. Verificar los procedimientos de copias de seguridad en el despliegue concreto.
