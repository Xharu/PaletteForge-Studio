# Arquitectura de Reference Studio

## Implementado en 10E.1

```text
bytes PNG / JPEG / WebP
  -> app/reference_analysis.py    validación, normalización y muestras
     -> app/palette.py           ajuste K-means, roles y 38 características
     -> app/contrast.py          luminancia y razón de contraste
     -> app/reference_descriptors.py  diagnósticos globales y espaciales
  -> resultado en memoria
```

La entrada pública de la biblioteca es `analyze_reference(data: bytes)`. Devuelve un `ReferenceAnalysis` serializable con SHA-256 de los bytes de entrada, el identificador `sha256:<hash>`, versión, formato, dimensiones originales, orientadas y de las muestras, paleta, roles, features, contraste, descriptores y advertencias. Una referencia personalizada carece de ID CMA y de atribución automática CC0. El hash identifica los bytes, de modo que dos codificaciones distintas pueden producir la misma paleta con identificadores diferentes.

La biblioteca comparte el ajuste de clústeres con la extracción del catálogo. El catálogo conserva sus shares serializados con ocho decimales, su preprocesamiento y su contrato. Las referencias conservan la precisión interna de los shares. FastAPI, Streamlit y Next.js siguen utilizando sus flujos actuales.

## Registro de arte en 10E.2

`app/art_directions.py` contiene un registro inmutable con identidad, composición, motivo, tipografía y parámetros de margen y retícula por dirección. `ArtDirectionKey` admite cinco variantes en los renderizadores. `StyleVariant` conserva los tres valores que ya usa OpenAPI. Las llamadas históricas conservan su rama de dibujo y el ZIP usa el mismo esquema y nombres.

Las escenas y los assets de SYNAPSE y ELYSIUM reciben la clave y los roles funcionales. El marco de dibujo verifica la caja real del glifo contra su respaldo, comprueba su preservación al terminar y reusa texto binario. El póster estándar y el A4 comparten primitivas de ajuste de la obra y conservan diseños editoriales propios. El catálogo se resuelve en el generador de evidencia, fuera de las composiciones. Esta separación deja un punto de entrada a los parámetros de dirección que podrán derivarse de los descriptores en 10E.3.

## Contexto y generación en 10E.3

`app/generation_context.py` transforma una obra conocida o el análisis de 10E.1 en una entrada inmutable y separa los puntajes AUTO de las características de ML. `app/guidance.py` valida personalización y deriva parámetros de estilo y composición. `app/reference_generation.py` genera PNG y ZIP en memoria, reusa los renderizadores y añade procedencia y contraste a los manifiestos. `app/guided_print.py` compone la edición guiada y acota el original autorizado a una placa de cinco colores.

Los renderizadores históricos reciben `guide` como parámetro opcional. Las rutas existentes llaman con sus argumentos habituales. El contexto no retiene el archivo de origen y exige más que el hash para reproducirlo en un póster. [Generación guiada y fórmulas](REFERENCE_GUIDED_GENERATION.md).

## Integración FastAPI y Streamlit · 10E.4

`studio/app.py` monta Reference Studio después de Art Gallery. `studio/reference.py` conserva en `st.session_state` la selección, su análisis, la fuente y la configuración. El selector produce una vista previa reducida al cambiar de archivo. Analizar, predecir y generar son acciones explícitas. La fuente personalizada cambia Palette Inspector, Game Themes, Game Asset Kit, Prediction Lab y Print Studio. Art Gallery permite volver a CMA. El modo cromático es común y las dos fuentes recuerdan su propia dirección artística.

`studio/client.py` reenvía el original al origen definido en `PALETTEFORGE_API_URL` sobre HTTPS o HTTP loopback. `app/reference_upload.py` cuenta bytes durante la recepción y `app/reference_api.py` reconstruye el contexto en cada POST. El SHA-256 vincula el resultado y el consentimiento con la imagen reenviada. El servidor verifica por sí mismo las características y el contraste. El coste es repetir un análisis y transferir el archivo en cada operación, a cambio de solicitudes independientes y sin necesidad de claves de autenticación de contextos, afinidad de sesión en Render ni almacenamiento compartido.

El estado persistente de widgets es distinto de su clave temporal de presentación. El cambio de fuente, archivo o backend invalida resultados privados anteriores. Un cambio de configuración invalida el render y la predicción se vincula a la imagen y al origen. La sesión conserva como máximo un resultado de generación y una predicción. Las previsualizaciones y exportaciones privadas se envían inline al navegador de la sesión. [Contrato HTTP](REFERENCE_API.md) · [Guía de uso](REFERENCE_STUDIO_USER_GUIDE.md).

En 10E.4.2, el análisis ejecuta el perfil estructural acotado y `app/composition.py` selecciona y valida regiones. `app/adaptive_screens.py` reutiliza la auditoría tipográfica y los motivos de las direcciones. FastAPI calcula perfil y estrategia desde la imagen reenviada. Streamlit lee las cabeceras de estrategia de la respuesta. [Motor adaptativo](ADAPTIVE_COMPOSITION_ENGINE.md).
