# Índice de prompts independientes
Copiar solo el archivo de la fase actual, no este índice completo. Leer PROGRESS.md al reanudar. Los archivos de instrucciones del agente permanecen breves; no incrustar en cada prompt todos los documentos.

| Archivo | Propósito |
|---|---|
| prompts/00_bootstrap.md | preparar entorno |
| prompts/01_collect.md | dataset y caché |
| prompts/02_palettes.md | K-means y features |
| prompts/03_train.md | modelos y evaluación |
| prompts/04_render.md | motor gráfico obligatorio |
| prompts/05_api.md | FastAPI y tests |
| prompts/06_asset_kit.md | kit de videojuegos |
| prompts/07_studio.md | interfaz |
| prompts/08_print.md | impresión |
| prompts/09_delivery.md | entrega |
| prompts/90_recover.md | recuperar contexto o resolver bloqueo |

Cada fase termina con pruebas verificables y actualización de PROGRESS.md. Cambia de modelo sin volver a planificar todo. Consulta la documentación oficial si una API de biblioteca no coincide con la versión fijada. No crear subagentes.
