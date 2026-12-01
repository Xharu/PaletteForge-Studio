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

## Integración posterior

En 10E.3 se diseñará el contexto común para que los renderizadores acepten CMA y referencias sin reutilizar una identidad CMA ficticia. Antes de introducir endpoints o sesión en 10E.4 se definirá el transporte acotado y cómo reconstruir el contexto de forma independiente por solicitud. Cualquier caché de resultados de sesión tendrá que aislarse por usuario. Las fases 10E.2–10E.7 se describen en [el plan](REFERENCE_STUDIO_PLAN.md).
