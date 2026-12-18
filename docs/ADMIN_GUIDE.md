# Manual de administración institucional

Candidata interna del simulador educativo no oficial. Utilizar exclusivamente cuentas y grupos ficticios hasta autorización institucional. La administración técnica es una cuenta independiente del profesorado, incluido el equipo directivo.

## Primer acceso

Seguir INSTALLATION.md para iniciar Docker con HTTPS, ejecutar bootstrap.py en consola y configurar recovery.py enroll. El usuario inicial admin/admin solo funciona en el asistente de consola, nunca en la web. El administrador no puede reinicializarse mediante bootstrap una vez creado. Entrar desde Abrir administración con usuario admin y la contraseña nueva. No compartir esta cuenta. Cerrar sesión al terminar.

## Identidad del centro

En Centro educativo, introducir nombre, código, localidad, provincia y correo de contacto. Guardar centro y verificar la identidad pública al volver al inicio y recargar. Mantener el aviso SIMULADOR EDUCATIVO · NO OFICIAL. No introducir datos de alumnado.

## Cursos, materias y grupos

1. En Cursos académicos, añadir el año inicial (por ejemplo 2026 para 2026/2027) y activar el curso correspondiente.
2. En Materias e idiomas, revisar el catálogo inicial LEN, MAT, ENG, FRA. Añadir materias mediante código único, nombre e idioma opcional.
3. En Política de capacidad, revisar los umbrales de simulación: ordinario 30 y administrativo 33 por defecto. Son configuraciones técnicas, no autorizaciones oficiales de escolarización.
4. En Grupos ficticios, elegir curso, nombre y capacidad. Si supera el umbral administrativo, seleccionar el motivo excepcional (fuerza mayor o singularidad). No inventar una autorización real.
5. Para cambios de capacidad utilizar Editar capacidad y Autorizar capacidad. El servidor aplica sus restricciones; no alterar directamente la base de datos. Los grupos no constituyen listados nominales de alumnado.

## Alta del profesorado

En Gestión del profesorado, introducir un identificador ficticio compatible con el formato IdEA y correo de prueba, seleccionar permisos y pulsar Crear cuenta y código. En un futuro despliegue autorizado, IdEA se utilizaría solo como identificador, no como autenticación externa. No solicitar contraseña de Séneca.

El código de activación es privado, de un solo uso, con caducidad indicada en pantalla (24 horas). Entregarlo exclusivamente al destinatario por canal privado. Copiar código permite copiarlo al portapapeles; Ocultar código retira su visualización. No incluirlo en capturas, correos colectivos ni registros de soporte. No se vuelve a mostrar el original. Si la cuenta sigue habilitada y pendiente de activar, Regenerar código permite emitir otro, invalidando el anterior.

El docente debe entrar por Acceso docente, Activar cuenta y establecer una contraseña propia de al menos 12 caracteres. Después inicia sesión con su identificador y contraseña del simulador.

## Perfiles y permisos

| Permiso | Función |
|---|---|
| Gestor (manager) | Gestión de contenidos, modelos, campañas y preparación de convocatorias según titularidad y permisos |
| Aplicador (applicator) | Supervisión y aplicación de convocatorias asignadas |
| Corrector (corrector) | Corrección de convocatorias asignadas |
| Analista (analysis) | Resultados agregados y análisis competencial |
| Informes (results) | Elaboración y exportación de borradores propios |
| Dirección (leadership) | Análisis, informes propios y registro de referencias estadísticas |

Los perfiles se pueden combinar. La configuración predefinida Gestión de pruebas selecciona manager; Equipo directivo selecciona manager y leadership; Profesorado aplicador selecciona applicator; Aplicador y corrector selecciona ambos. Elegir un preset sustituye la selección de casillas, pero no guarda automáticamente. Revisar antes de confirmar. Dirección no equivale a administrador técnico ni concede por sí sola acceso a correcciones individuales o borradores de otros docentes.

Otorgar el mínimo necesario. La asignación de un permiso no sustituye la asignación del docente a cada convocatoria cuando sea exigida. No conceder acceso adicional por comodidad.

## Cambios y retirada de acceso

En Docentes registrados, revisar estado de activación y habilitación. Modificar casillas de permisos y guardar; desmarcar Cuenta habilitada para retirar acceso, manteniendo una selección válida de roles. Guardar permisos revoca las sesiones existentes: el docente deberá identificarse nuevamente y solo accederá a los espacios autorizados. No confundir deshabilitar con eliminar registros históricos. No se promete recuperación de contraseña docente ya activada desde este panel.

## Comprobación tras configurar

Con cuentas sintéticas independientes, comprobar identidad pública, curso activo, grupo, permisos visibles de gestor, aplicador, corrector, análisis e informes según cada cuenta. Confirmar que no acceden a Administración y que los cambios de permisos invalidan sesiones. El acceso a un informe privado no se concede seleccionando un destinatario.

## Recuperación administrativa

Desde consola autorizada: docker compose exec backend python recovery.py recover. Requiere respuesta secreta y código no utilizado de la matriz privada; establece nueva contraseña, consume el código y revoca sesiones anteriores. No existe recuperación administrativa pública por web. Regenerar matriz mediante enroll exige contraseña actual e invalida códigos anteriores. Custodiar copia privada fuera del servidor según INSTALLATION.md. La candidata #36 verificó las funciones reales de recuperación con códigos sintéticos y entrada interactiva simulada, incluyendo rechazo de códigos usados, cambio de contraseña, revocación de sesiones y registro de auditoría. La lectura manual de la matriz PDF no formó parte de esa prueba.

## Mantenimiento administrativo

Consultar el diagnóstico de mantenimiento como información de apoyo. No permite certificar copias externas ni restaurarlas; estas tareas corresponden exclusivamente al responsable técnico desde consola autorizada. Ante una alerta, registrar la incidencia sin secretos, comprobar si existen convocatorias activas y coordinar la intervención. Consultar [Mantenimiento, copia y restauración](BACKUP_RESTORE.md) para el procedimiento y la lista de comprobación. No interpretar ausencia de alertas como garantía de recuperación.

## Límites

No exponer el servicio a Internet ni incorporar datos reales sin autorización institucional, revisión de privacidad y despliegue aprobado. No declarar cumplimiento normativo por configurar permisos. Consultar F3_02_CANDIDATE_ACCEPTANCE.md para evidencias y pendientes, y DISTRIBUTION_CHECKLIST.md para condiciones de publicación.
