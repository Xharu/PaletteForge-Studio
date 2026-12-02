# API de Reference Studio · 10E.4

Abre Swagger local en `http://127.0.0.1:8000/docs` con FastAPI activo. Todas las operaciones de la tabla son `POST` con `multipart/form-data`.

| Ruta | Resultado |
| --- | --- |
| `/v1/reference/analyze` | JSON con SHA-256, formato, dimensiones original/orientada/procesadas, paleta, roles, 38 características, contraste, descriptores, cinco afinidades ordenadas, advertencias, versiones y tiempo en el servidor. |
| `/v1/reference/theme.png?screen=title` | Title Screen 1920 × 1080. `screen=hud` genera Game HUD. |
| `/v1/reference/assets/{kind}.png` | `card` de 512 × 768 RGBA, `loading` de 1920 × 1080 o `components` de 1024 × 1024 RGBA. |
| `/v1/reference/assets.zip` | Carta, carga, atlas, `manifest.json` y `credits.json`, con nombres internos fijos. |
| `/v1/reference/poster.png` | Póster estándar de 1240 × 1754. |
| `/v1/reference/print.png` | Póster editorial A4 de 2480 × 3508 a 300 DPI. |
| `/v1/reference/predictions` | JSON de año, departamento, probabilidades del modelo, versión, `reference_hash`, `experimental: true` y aviso de dominio externo. |

## Solicitud y opciones

En 10E.4.2 el análisis publica `visual.structure` como campo aditivo. Los binarios incluyen `X-Composition-Strategy`, `X-Composition-Reason`, `X-Composition-Mirrored`, `X-Motif-Scale` y `X-Ornament-Density`. Los manifiestos de referencia incluyen las regiones seguras de Title/HUD cuando se activa una estrategia. [Reglas y límites](ADAPTIVE_COMPOSITION_ENGINE.md).

Envía un campo `image` binario de hasta 10 000 000 bytes, 8192 px por lado y 12 millones de píxeles. Admite PNG, JPEG y WebP estático por firma y contenido. Agrega `options` como texto JSON cuando necesites opciones. `analyze` y `predictions` solo admiten `expected_sha256` dentro de `options`.

| Campo | Valores y default |
| --- | --- |
| `theme` | `AUTO` (default), `NOCTURNE`, `ATLAS`, `ORBIT`, `SYNAPSE`, `ELYSIUM`. |
| `mode` | `strict` (default) o `flexible`. |
| `level` | `palette` (default), `style` o `composition`. |
| `influence` | Número de 0 a 100. Default `0`. `palette` opera con influencia efectiva cero. |
| `seed`, `variation` | Entero de 0 a 4 294 967 295 y booleano. Defaults `42` y `false`. Activa `variation` para variar el resultado con la semilla. |
| `content` | Objeto opcional con `game_name`, `subtitle`, `universe_name`, `item_name`, `description`, `poster_title`, `project_name`. Swagger publica los límites de longitud. |
| `expected_sha256` | Hash hexadecimal en minúsculas de 64 caracteres. Obligatorio cuando `include_original` es `true`. |
| `include_original` | Booleano, default `false`. Solo los pósteres admiten `true` y cuantizan el original a la paleta después de comprobar el hash. |

El servidor analiza los bytes en cada solicitud y verifica el hash esperado cuando se suministra. Las rutas rechazan características, roles y descriptores suministrados por el cliente. Los resultados devuelven `Cache-Control: no-store`. Las descargas añaden `Content-Disposition` con nombre fijo, `X-Reference-SHA256`, `X-Art-Direction`, modo, nivel, influencia, semilla, contraste, colores auxiliares y avisos en encabezados `X-*`. El manifiesto del ZIP contiene créditos y auditoría. Las afinidades de `AUTO` son heurísticas y las predicciones sobre referencias externas son experimentales.

## Ejemplo PowerShell

```powershell
$sample = 'outputs/reference_studio/10E.3/references/grid.png'
$api = 'http://127.0.0.1:8000/v1/reference'
$analysis = curl.exe --fail-with-body -sS -F "image=@$sample" "$api/analyze" | ConvertFrom-Json
$options = @{ expected_sha256 = $analysis.sha256; theme = 'SYNAPSE'; level = 'composition'; influence = 70 } | ConvertTo-Json -Compress
Invoke-WebRequest -Uri "$api/theme.png?screen=title" -Method Post -Form @{ image = Get-Item $sample; options = $options } -OutFile title.png
```

El ejemplo multipart con `Invoke-WebRequest -Form` requiere PowerShell 7. En Windows PowerShell 5.1 puedes exportar `options` a un archivo UTF-8 y usar `curl.exe -F "image=@$sample" -F 'options=<options.json' -o title.png "$api/theme.png?screen=title"`. El operador `<` lee el contenido del campo de texto.

## Errores y catálogo

| Estado | Caso |
| --- | --- |
| 413 | El cuerpo, un campo o las dimensiones exceden el límite. |
| 415 | Multipart ausente, compresión de transporte, firma no admitida o imagen animada. |
| 422 | Formulario, imagen, hash, consentimiento u opciones inválidas. `PALETTE_CONTRAST_UNAVAILABLE` identifica una paleta incompatible con Strict. |
| 503 | Cupo ocupado (`REFERENCE_BUSY`, `Retry-After: 3`) o tiempo de recepción agotado. |
| 500 | Fallo de procesamiento controlado. |

Los errores usan `error.code`, `error.message` y `error.details`. Los `GET` de catálogo `theme.png`, `assets/{kind}.png`, `assets.zip` y `print.png` admiten cinco valores de `variant`, con `NOCTURNE` como default. [Transporte, retención y límites](REFERENCE_STUDIO_SECURITY.md).

### Admisión cloud de la candidata 10E.6

- En cloud, los siete `POST /v1/reference/*` requieren `Authorization: Bearer` con la credencial de servicio del entorno. Se devuelve 401 `REFERENCE_AUTH_REQUIRED` con `WWW-Authenticate: Bearer` si falta o resulta inválida. El requisito precede a la lectura multipart. Las rutas históricas y Swagger siguen públicas.
- Toda operación costosa del catálogo o de referencia comparte el cupo de un worker. 503 `REFERENCE_BUSY` o `API_BUSY` indica que hay una operación activa, con `Retry-After: 3`. El presupuesto cloud devuelve 429 `WORK_BUDGET_EXHAUSTED` con espera en segundos. Ambas respuestas usan el sobre establecido.
- `POST /v1/predictions` conserva sus cinco colores y shares. Ahora limita el JSON a 4096 bytes y su lectura a 5 s. El ejemplo loopback no requiere token si el operador deja desactivado el modo cloud y no configura un secreto. En cloud, la credencial pertenece al proceso de Streamlit y Swagger documenta el esquema. [Configuración del servidor](RELEASE_READINESS.md)
