# Seguridad del análisis de referencias

## Controles de 10E.1

- **Entrada en memoria.** La biblioteca recibe bytes. Los nombres, rutas, MIME declarados y URLs quedan fuera de la interfaz. El motor carece de accesos de red, archivos temporales, caché privada compartida y logging de referencias. Cada llamada construye un resultado independiente.
- **Tamaño.** Se limita la entrada a 10 000 000 bytes, 8192 px por lado y 12 000 000 píxeles. PNG y WebP se examinan antes de abrir el decodificador. En JPEG se inspecciona el tamaño que identifica Pillow antes de cargar píxeles. La cabecera WebP se comprueba antes de la asignación de su lienzo nativo.
- **Decodificación.** Solo se habilita el complemento Pillow que corresponde a la firma permitida. Se verifican la estructura y la carga completa. Se excluyen archivos animados y se convierten errores de decodificación y bombas de descompresión en errores controlados. Se limita el perfil ICC usado y se descartan metadatos del archivo de trabajo.
- **Trabajo acotado.** K-means y los descriptores procesan como máximo 25 600 píxeles por muestra. La decodificación del ráster completo sigue siendo la operación con mayor consumo de memoria. El resultado incluye un hash de trazabilidad, que conviene tratar como dato de referencia en las integraciones.

| Error de biblioteca | Estado HTTP en 10E.4 |
| --- | --- |
| `REFERENCE_TOO_LARGE` | HTTP 413 para exceso de bytes o de dimensiones. |
| `UNSUPPORTED_REFERENCE_FORMAT` | HTTP 415 para formato ajeno o animación. |
| `INVALID_REFERENCE_IMAGE` | HTTP 422 para entrada vacía, corrupta o incompleta. |
| `INSUFFICIENT_VISIBLE_COLORS` | HTTP 422 con explicación del mínimo de cinco colores. |

## Controles de generación de 10E.3

La entrada local de referencia recibe el resultado confiable de `analyze_reference`. El contexto conserva un hash y un resumen inmutable, sin bytes de imagen, rutas ni nombres de archivo. Los textos se normalizan y validan como etiquetas editoriales con límites de longitud. Las entradas del ZIP están fijadas en código y los PNG carecen de copias del EXIF original.

La inclusión de imagen en un póster exige consentimiento explícito y bytes con el hash exacto del contexto. La generación verifica el tamaño antes del hash y reutiliza el decodificador acotado. El montaje descarta los metadatos, limita el área y cuantiza la imagen a cinco colores. Los manifiestos contienen el hash y los textos que el usuario eligió, por lo que se deben tratar como datos de sesión.

## Controles de transporte y sesión · 10E.4

- El parser multipart de FastAPI limita el cuerpo a 10 016 384 bytes, el campo `image` a 10 000 000, `options` a 8192, los valores y nombres de encabezado por parte a 2048 y la recepción a 20 s. Comprueba `Content-Length` cuando se suministra y vuelve a contar durante la lectura. El parser usa buffers de memoria y evita el spooling de archivos. Acepta un `image` y, como máximo, un `options`. Rechaza partes inesperadas, URLs, compresión HTTP y opciones fuera de esquema.
- El cupo toma una solicitud privada por proceso, desde la recepción hasta que finaliza el trabajo. Devuelve 503 con `Retry-After` si el cupo está ocupado. El límite es local al proceso. Python ejecuta análisis, inferencia y render fuera del bucle asíncrono. El cliente privado usa 5 s para conectar y 55 s para leer. Si el cliente deja de esperar tras enviar el cuerpo, el backend conserva su cupo hasta completar el trabajo.
- El cliente permite el destino configurado por el operador, exige HTTPS salvo en loopback y evita redirecciones. Reenvía un nombre fijo. El analizador descarta metadatos y el servicio carece de logging del multipart o de sus contenidos. La API entrega los resultados con `Cache-Control: no-store`. Los nombres de descarga y del ZIP están fijados en código.
- Streamlit mantiene la selección y los resultados asociados en memoria de sesión. Entrega imágenes y enlaces privados inline, fuera del gestor global de medios de Streamlit. Eliminar la referencia retira los datos del estado de aplicación y desactiva la selección. El navegador puede conservar lo que el usuario haya descargado. Las capas administradas, la memoria del proceso y las políticas de desconexión del proveedor tienen ciclos de vida propios. La aplicación evita persistencia intencional y no garantiza borrado físico inmediato en esas capas.

## Validación pendiente antes de publicar

El repositorio identifica Render como alojamiento y fija las dependencias de la API, incluido el parser multipart. La clase de instancia, el presupuesto de CPU/RAM, el comando efectivo, la cantidad de workers y la retención de logs y proxies requieren comprobación en la consola del propietario. Cada worker mantiene su propia copia de los modelos y su propio cupo. Medir primero con un worker Linux, incluidos arranque en frío, imágenes máximas, las dos variantes de póster y sesiones simultáneas. La admisión local limita presión dentro de un proceso, pero una persona podría monopolizar el cupo con cargas repetidas. Antes de exponer rutas públicas, verificar límites de cuerpo y tiempo en el borde y acordar control de abuso por cliente o una cuota en infraestructura existente. [Resultados locales](REFERENCE_STUDIO_VALIDATION.md#10e4--fastapi-y-streamlit).

La auditoría 10E.4.1 revalidó el aislamiento y el cupo con la suite local y registró la paridad entre Streamlit y FastAPI con hash y opciones creativas en solicitudes loopback. Usó referencias sintéticas para todas las evidencias. [Validación de extremo a extremo](REFERENCE_ADAPTATION_AUDIT.md#flujo-completo-y-cierre-de-10e4).

## Candidata 10E.6

El cupo ahora comparte renders, inferencia y exportaciones de catálogo y referencias. En cloud, el bearer de servicio se verifica antes de recibir multipart y el presupuesto temporal aplica 429. Streamlit fija el origen HTTPS, limita las acciones por sesión y acota las cachés públicas. El contrato de archivos y consentimiento sigue vigente. Los perfiles Windows prueban rechazo y recuperación. La validación Linux, los límites del borde y la retención del proveedor permanecen pendientes. [Auditoría y controles](CLOUD_SECURITY_AUDIT.md) · [Decisión de publicación](RELEASE_READINESS.md)
