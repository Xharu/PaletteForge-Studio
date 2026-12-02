# Auditoría de seguridad cloud · 10E.6

Validación local en Windows con referencias sintéticas. Se revisaron el transporte multipart, el catálogo y Swagger, la inferencia, la conexión entre Streamlit y FastAPI, el ciclo de vida de archivos y las dependencias. Se conservan las rutas, las respuestas exitosas y los formatos de exportación anteriores.

## Hallazgos y controles

| Hallazgo | Control verificado |
| --- | --- |
| Los siete POST de referencia aceptaban tráfico directo anónimo y tenían su propio cupo. | FastAPI comprueba el bearer de servicio en tiempo constante antes de leer el cuerpo. En Render o con `PALETTEFORGE_CLOUD_MODE=true`, la configuración requiere el secreto válido al iniciar. Sin activación cloud se puede usar loopback sin secreto. Si se configura un secreto en local, también se exige. |
| Los renders e inferencias históricos podían solaparse con un A4 de referencia. | Un cupo por worker, compartido entre renders, ZIP, inferencia histórica y cálculos de referencia. El rechazo es inmediato con 503 y `Retry-After: 3`. Las lecturas de catálogo y Swagger siguen públicas y fuera del cupo. |
| Una secuencia válida podía consumir trabajo continuo. | En cloud, el presupuesto compartido tiene 24 unidades iniciales y repone una unidad cada 2 s. Análisis cuesta 1, pantalla, asset e inferencia cuestan 2 y ZIP, póster y A4 cuestan 4. El exceso devuelve 429 con el tiempo de espera derivado. El presupuesto se cobra antes de leer el multipart. Los rechazos de autorización y de ocupación no consumen unidades. |
| La URL de la barra lateral permitía cambiar el destino de consultas de servidor. | En cloud, el cliente fija el destino al origen HTTPS del operador, desactiva redirecciones y no usa IP atribuida al visitante. La credencial se envía únicamente en POST privados hacia ese origen. |
| Las cachés de metadatos y renders del Studio podían crecer con las selecciones. | Cachés públicas de metadatos con TTL y límites de entradas. Renders de catálogo con hasta 12 entradas y 16 MiB por sesión. Se eliminó el borrado global disparado por usuarios. Los resultados privados permanecen solo en la sesión. |
| La inferencia pública aceptaba JSON sin límite de lectura explícito. | 4096 bytes y 5 s, tamaño anunciado más recuento durante lectura. La respuesta 413 se aplica antes de Pydantic. Se conserva el contrato del cuerpo válido. |
| La decodificación de miniaturas en Studio podía solaparse entre sesiones. | Una vista previa a la vez por proceso. El límite de carga se configura en 10 MB y el backend sigue validando bytes y dimensiones. En cloud, hasta seis acciones privadas de API por sesión y minuto. La desconexión tiene TTL configurado de 60 s. |

El trabajo costoso se ejecuta fuera del bucle de eventos de FastAPI. El cupo cubre lectura de referencias y procesamiento hasta finalizar la respuesta. Una excepción o carga incompleta libera el cupo. El bloque de lectura del multipart tiene 20 s. Las llamadas de referencias de Streamlit usan 5 s de conexión y 75 s de lectura en cloud, con reintento manual. Un timeout del cliente no cancela un render que ya está ejecutándose.

## Archivos y privacidad

FastAPI conserva 10 000 000 bytes por imagen, 10 016 384 por cuerpo, 8192 por opciones, 2048 por cabecera de parte, 8192 px por lado y 12 MP. Verifica tamaño anunciado y real, firma, integridad, animación y dimensiones antes de decodificar píxeles. Se probaron PNG, JPEG y WebP, material dañado, tipos ajenos, longitud declarada, transferencia fragmentada, partes duplicadas y rechazo de cargas incompletas. Las salidas PNG y ZIP usan un nombre fijo y los manifiestos mantienen la política de trazabilidad y consentimiento. Véanse las pruebas nuevas y previas del mismo conjunto.

El parser trabaja en memoria y los servicios no guardan el original en disco de forma intencional. La referencia, sus previsualizaciones y los resultados quedan en la sesión y se invalidan al reemplazar o eliminar la imagen. El dataset, el entrenamiento y Art Gallery conservan su origen de catálogo. El ZIP excluye el original y el póster exige opt-in y el SHA-256 de la selección. El modo cloud conserva el sobre de errores y `Cache-Control: no-store` en las rutas privadas. El arranque recomendado desactiva access logs y cabeceras de proxy de Uvicorn. Confirmar por separado registros y retención de borde, cachés, ciclo de desconexión y borrado efectivo del proveedor.

## Dependencias y alcance

`npm audit` consultó el lockfile completo con la base oficial de npm e informó cero avisos. En el entorno Python instalado, `pip check` pasó y `pip-audit` estaba ausente. Se consultaron 46 pares únicos de paquete y versión de las dependencias activas de FastAPI y Streamlit mediante OSV, con cero identificadores devueltos. El inventario corresponde a los marcadores activos de Windows y debe repetirse con las dependencias que se instalen en Linux. La advertencia heredada de Starlette sobre el transporte de pruebas no es un hallazgo de seguridad. [npm](../outputs/reference_studio/10E.6/npm-audit.json) · [Inventario Python](../outputs/reference_studio/10E.6/python-dependency-audit.json) · [API OSV](https://google.github.io/osv.dev/post-v1-querybatch/)

El presupuesto y el cupo reinician con el proceso. El límite de sesión reinicia con otra sesión. Estas barreras no proporcionan una identidad de usuario ni una cuota distribuida. Una persona con acceso a la interfaz puede abrir sesiones nuevas. El presupuesto común limita el trabajo, pero tráfico legítimo del catálogo puede competir con referencias. El proxy puede recibir o almacenar parte de la carga antes del rechazo de FastAPI. La comprobación de límites y disponibilidad en el borde es un requisito de publicación. [Decisión](RELEASE_READINESS.md)
