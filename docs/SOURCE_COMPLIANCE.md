# Cumplimiento de código fuente de terceros

Estado: procedimiento propuesto, pendiente de aceptación. No constituye una oferta de código fuente ni autorización de distribución.

## Modalidades

- Código del simulador y recetas de construcción: revisar licencia propia, archivos incorporados y dependencias incluidas; no confundir descarga directa de terceros por el usuario con redistribución por el proyecto.
- Imágenes precompiladas: bloquear publicación hasta completar los requisitos de cada componente realmente distribuido.
- Recursos educativos y modelos externos: evaluación separada.

## Registro obligatorio por componente

Registrar nombre, versión exacta, arquitectura, licencia efectiva, digest de imagen, procedencia del binario, revisión de receta de compilación, fuente correspondiente, parches, scripts de construcción e instalación exigibles, avisos originales, modalidad de entrega y responsable de verificación. No sustituir el código correspondiente por un enlace genérico a la última versión upstream.

| Componente | Evidencia actual | Pendiente |
|---|---|---|
| FFmpeg | Versión 9.1 observada; configuración recogida en auditoría #34 | Revisar flags, licencia efectiva, fuentes y parches APK |
| Poppler | pdftoppm invocado como proceso externo | Versión exacta, licencia, fuentes y parches |
| Psycopg 3.2.9 y psycopg-binary | LGPL-3.0-only declarada; implementación recogida en #34 | Revisar bibliotecas incorporadas, fuentes, avisos y mecanismo de sustitución/recombinación |
| Otros componentes GPL/LGPL | Inventario APK de cuatro imágenes | Clasificación completa y requisitos según versión de licencia |

## Criterios de aceptación

1. Vincular las fuentes exactas y materiales exigibles a cada binario distribuido; conservarlos durante los plazos aplicables a la modalidad elegida.
2. Verificar las condiciones de entrega de fuente de cada licencia (incluidas GPLv2/GPLv3 cuando correspondan). Para LGPL comprobar las opciones aplicables de modificación, sustitución o reenlace, y que los términos propios no restrinjan los derechos exigidos.
3. Probar acceso a fuentes y avisos desde una instalación limpia, comprobar hashes y registrar resultado por componente.
4. No asumir que una llamada a un proceso externo determina por sí sola el alcance jurídico de una combinación; revisar el acoplamiento real.
5. No publicar imágenes si falta evidencia exigible. La aprobación técnica y la decisión del titular no sustituyen la revisión jurídica cuando sea necesaria.

## Referencias

- https://www.ffmpeg.org/legal.html
- https://www.gnu.org/licenses/gpl-2.0.html
- https://www.gnu.org/licenses/gpl-3.0.html
- https://www.gnu.org/licenses/lgpl-3.0.html
- https://www.gnu.org/licenses/gpl-faq.html
- [Avisos de terceros](../THIRD_PARTY_NOTICES.md)
- [Auditoría de contenedores #34](https://github.com/jlopfri921/ppddand-simu/actions/runs/49023507870)

La auditoría recopila evidencias, no demuestra por sí misma cumplimiento. No se asigna licencia al código propio.
