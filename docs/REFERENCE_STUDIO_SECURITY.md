# Seguridad del análisis de referencias

## Controles de 10E.1

- **Entrada en memoria.** La biblioteca recibe bytes. Los nombres, rutas, MIME declarados y URLs quedan fuera de la interfaz. El motor carece de accesos de red, archivos temporales, caché privada compartida y logging de referencias. Cada llamada construye un resultado independiente.
- **Tamaño.** Se limita la entrada a 10 000 000 bytes, 8192 px por lado y 12 000 000 píxeles. PNG y WebP se examinan antes de abrir el decodificador. En JPEG se inspecciona el tamaño que identifica Pillow antes de cargar píxeles. La cabecera WebP se comprueba antes de la asignación de su lienzo nativo.
- **Decodificación.** Solo se habilita el complemento Pillow que corresponde a la firma permitida. Se verifican la estructura y la carga completa. Se excluyen archivos animados y se convierten errores de decodificación y bombas de descompresión en errores controlados. Se limita el perfil ICC usado y se descartan metadatos del archivo de trabajo.
- **Trabajo acotado.** K-means y los descriptores procesan como máximo 25 600 píxeles por muestra. La decodificación del ráster completo sigue siendo la operación con mayor consumo de memoria. El resultado incluye un hash de trazabilidad, que conviene tratar como dato de referencia en las integraciones.

| Error de biblioteca | Uso propuesto en 10E.4 |
| --- | --- |
| `REFERENCE_TOO_LARGE` | HTTP 413 para exceso de bytes o de dimensiones. |
| `UNSUPPORTED_REFERENCE_FORMAT` | HTTP 415 para formato ajeno o animación. |
| `INVALID_REFERENCE_IMAGE` | HTTP 422 para entrada vacía, corrupta o incompleta. |
| `INSUFFICIENT_VISIBLE_COLORS` | HTTP 422 con explicación del mínimo de cinco colores. |

## Riesgos a validar al integrar

El tipo `bytes` llega ya materializado al motor. El límite de cuerpo y del multipart debe comprobarse durante la lectura HTTP, antes de acumular o procesar la carga, y requiere validar las dependencias de producción. El límite de concurrencia, los tiempos de espera y el tratamiento de cargas simultáneas deben medirse con el presupuesto efectivo del servicio en Linux. Streamlit tendrá que aislar la referencia por sesión y explicar la retención real. Esta fase aplica controles internos de análisis y deja la política de transporte y sesión para 10E.4.

## Controles de generación de 10E.3

La entrada local de referencia recibe el resultado confiable de `analyze_reference`. El contexto conserva un hash y un resumen inmutable, sin bytes de imagen, rutas ni nombres de archivo. Los textos se normalizan y validan como etiquetas editoriales con límites de longitud. Las entradas del ZIP están fijadas en código y los PNG carecen de copias del EXIF original.

La inclusión de imagen en un póster exige consentimiento explícito y bytes con el hash exacto del contexto. La generación verifica el tamaño antes del hash y reutiliza el decodificador acotado. El montaje descarta los metadatos, limita el área y cuantiza la imagen a cinco colores. El transporte futuro debe regenerar o autenticar el análisis por solicitud, mantener la autorización en el lado del servicio y evitar conservar archivos o manifiestos privados en cachés compartidas. Los manifiestos contienen el hash y los textos que el usuario eligió, por lo que se deben tratar como datos de sesión.
