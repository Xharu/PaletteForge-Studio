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

## Integración posterior

En 10E.3 se diseñará el contexto común para que los renderizadores acepten CMA y referencias sin reutilizar una identidad CMA ficticia. Antes de introducir endpoints o sesión en 10E.4 se definirá el transporte acotado y cómo reconstruir el contexto de forma independiente por solicitud. Cualquier caché de resultados de sesión tendrá que aislarse por usuario. Las fases 10E.2–10E.7 se describen en [el plan](REFERENCE_STUDIO_PLAN.md).
