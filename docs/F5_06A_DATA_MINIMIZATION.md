# F5.06a — Minimización y seudonimización

Inspección estática de campaigns.py, convocations.py y student.py. No constituye certificación jurídica ni prueba dinámica.

El censo de serie almacena posición y seudónimo aleatorio de 128 bits por serie y grupo. La matriz de asistencia devuelve posiciones y estados, no el seudónimo interno. La preparación exige gestor propietario y pertenencia del grupo a la serie. Las credenciales estudiantiles son aleatorias y se conserva su digest. La correspondencia nominal, si el centro la necesita, debe mantenerse separada bajo su control. La seudonimización no equivale a anonimización.

## Inventario operativo
- Alumnado: posición, credencial derivada, respuestas, resultados, tiempos, asistencia, incidencias, sesiones y vínculos entre partes de una serie.
- Profesorado: identificador, correo, roles, estado y trazabilidad de actuaciones.
- Centro: datos institucionales, cursos, materias y grupos.
- Informes: agregados, metadatos de destinatario y texto libre.

## Controles pendientes
PRIV01: evitar nombres, diagnósticos y otros datos innecesarios en justificaciones de incorporación tardía, interrupciones, respuestas e informes. Añadir avisos contextuales sin eliminar la justificación operativa requerida.
PRIV02: verificar que exportaciones y registros no exponen credenciales, seudónimos internos ni respuestas fuera de su ámbito.
PRIV03: definir conservación por finalidad y procedimiento de eliminación, copias de seguridad y restauración en F5.06f; no fijar plazo jurídico sin validación institucional.
PRIV04: revisar permisos de acceso a correspondencia nominal externa, distribución de tarjetas y destrucción segura.
PRIV05: comprobar que la IA no recibe identificadores ni información de contexto innecesaria; evaluar tratamiento de texto libre.
PRIV06: validar documentación de tratamiento, responsabilidades y medidas con el centro antes de uso real.

Aceptación pendiente: escenarios sintéticos, revisión de esquema, API, logs y exportaciones; comprobar ausencia de identificación nominal obligatoria y de seudónimos internos en matriz de asistencia. Mantener S08 abierto. No modificar main ni publicar.
