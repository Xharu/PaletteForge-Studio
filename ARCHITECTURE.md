# Arquitectura / v0.1
## Objetivo y alcance
El núcleo es un monolito modular con un pipeline offline de datos y ML y un servicio FastAPI de lectura, predicción y renderizado. Creative Studio consume la API por HTTPS para explorar obras, generar kits de assets y preparar pósteres de impresión. El sitio oficial es un proyecto Next.js autónomo en `web/`, con una portada prerenderizada, datos curados y recursos locales. Los cinco endpoints obligatorios permanecen estables. El núcleo opera sin SQL, Docker, GPU ni IA generativa en runtime. No se persiste información de usuarios.

## Infraestructura publicada

| Componente | Función y destino |
| --- | --- |
| Next.js en Vercel | Portada y exhibición interactiva con recursos propios de `web/`. Enlaza a Creative Studio, Swagger y GitHub. [Frontend oficial](https://palette-forge-studio.vercel.app/) |
| Streamlit Cloud | Creative Studio consume FastAPI por HTTPS para las operaciones sobre el catálogo. [Creative Studio](https://paletteforge-studio.streamlit.app/) |
| FastAPI en Render | Carga datos y modelos al iniciar y ofrece JSON, PNG, ZIP y predicciones. [API REST](https://paletteforge-api.onrender.com) · [Swagger UI](https://paletteforge-api.onrender.com/docs) |
| GitHub | Código fuente y rama `main` de producción del proyecto Vercel. [Repositorio](https://github.com/Xharu/PaletteForge-Studio) |

Vercel compila desde `web/` con `npm ci` y `npm run build`. La exhibición curada se compila y funciona con sus recursos locales. La configuración y la validación pública están en [web/README.md](web/README.md).

## Integración local de Reference Studio · 10E.4

El navegador entrega una imagen a su sesión Streamlit. Cada acción explícita reenvía la imagen por multipart al FastAPI configurado por el operador. Un parser en memoria aplica los límites antes de la decodificación. FastAPI vuelve a construir la paleta, el contraste y el perfil visual, verifica el hash esperado cuando se indica y ejecuta el motor o los modelos ya cargados. Un cupo por proceso limita las solicitudes privadas y el trabajo intensivo corre en un hilo.

La sesión identifica la fuente activa y sincroniza el modo y la dirección entre paneles. Una vista previa reducida y las descargas privadas se entregan inline por la sesión. Las rutas de referencia se validan en loopback en la rama de desarrollo. El inventario publicado anterior describe la versión estable. [Arquitectura de Reference Studio](docs/REFERENCE_STUDIO_ARCHITECTURE.md) · [Controles de seguridad](docs/REFERENCE_STUDIO_SECURITY.md).

## Exhibición web de Reference Studio · 10E.5

Next.js prerenderiza la portada a partir del registro local de cinco obras y recursos curados. Chromatic Lab, Contrast Playground, Viewer y Print Collection usan ese registro. El componente interactivo de Grid y Curves selecciona un resultado precomputado y usa solo archivos locales. La compilación y la demostración funcionan independientemente de FastAPI. La carga y el procesamiento de referencias corresponden a Streamlit y FastAPI. `NEXT_PUBLIC_REFERENCE_STUDIO_ENABLED` habilita el enlace al origen público de Creative Studio al compilar, una vez publicados ambos servicios actualizados. [Configuración y verificación](web/README.md#fase-10e5--exhibición-de-reference-studio).

En la candidata 10E.6, un único worker carga una copia de datos y modelos. El cupo compartido protege rendereos, exportaciones e inferencia. Los POST privados pasan por autorización de servicio y admisión antes de recibir el cuerpo. Streamlit mantiene referencias en la sesión y fija el origen HTTPS en cloud. La política de proceso es deliberadamente local. [Seguridad](docs/CLOUD_SECURITY_AUDIT.md) · [Capacidad](docs/CLOUD_PERFORMANCE_REPORT.md)

## Mapa
```text
CMA API --> scripts/collect.py --> data/artworks.csv + creditos_obras.csv + cache/
          --> scripts/extract.py --> data/features.csv + data/palettes.json
          --> scripts/train.py --> models/ + outputs/metrics/
FastAPI lifespan --> datos y modelos locales --> JSON / PNG / predicciones
                    app/render.py + app/assets.py --> componentes Pillow
Streamlit -------- HTTP a FastAPI --> galería / análisis / Creative Studio / descargas
scripts/generate_gallery.py --> outputs/posters, themes, opcionales
web/ (Next.js / Vercel) --> portada y recursos curados
                       --> enlaces a Creative Studio, Swagger y GitHub
```
## Responsabilidades de archivos (destino)
| Archivo | Responsabilidad |
|---|---|
| app/config.py | raíz por pathlib, rutas, semilla, límites, URL base local |
| app/palette.py | extracción K-means, canonización, RGB/HSV, roles y features compartidas |
| app/reference_analysis.py, app/reference_images.py | admisión y análisis de referencias en memoria, perfil cromático y visual |
| app/reference_api.py, app/reference_upload.py | rutas privadas por multipart, verificación del contexto, respuestas y cupo de proceso |
| app/generation_context.py, app/guidance.py | procedencia inmutable, afinidades explicadas y parámetros de generación acotados |
| app/reference_generation.py, app/guided_print.py | generación guiada local de PNG y ZIP, consentimiento y trazabilidad |
| app/composition.py, app/adaptive_screens.py | selección por perfil visual, validación de regiones, Title y HUD adaptativos |
| app/contrast.py | luminancia, razón WCAG, elección de parejas, informe de pares |
| app/schemas.py | Pydantic v2; solicitudes, respuestas, errores |
| app/models_service.py | carga de artefactos confiables locales, orden de features, predicción y clases |
| app/repository.py | índices de obras y paletas en memoria, filtrado y paginación |
| app/render.py | poster, title y HUD; primitivas, fuentes, medición, ajuste, PNG |
| app/art_directions.py | registro de cinco direcciones y compatibilidad con la enumeración histórica |
| app/direction_render.py, app/direction_print.py | composiciones procedurales y editoriales de SYNAPSE y ELYSIUM |
| app/assets.py | cartas, loading, componentes transparentes, manifiesto, ZIP; impresión |
| app/main.py | lifespan, rutas, manejadores, docs; sin ML ni I/O remoto en request |
| scripts/collect.py | paginación, validación, descarga, créditos y caché |
| scripts/extract.py | procesamiento por lotes y reporte de fallos, persistencia de features |
| scripts/train.py | partición, CV, selección, gráficos y metadata |
| scripts/generate_gallery.py | generar outputs para tres obras válidas |
| scripts/generate_art_directions.py | exportar recursos de 10E.2 y láminas de paleta común en un directorio independiente |
| scripts/hydrate_cache.py | rehidratar solo imágenes faltantes desde metadatos verificados |
| notebooks/01_recoleccion.ipynb | ejecutar funciones A y mostrar resultados, muestras y créditos |
| notebooks/02_paletas.ipynb | B: visualización, shares, roles y limitación |
| notebooks/03_modelos.ipynb | C: tabla, CV, gráficos, casos de error |
| studio/app.py | explorador, inspector, vistas PNG, exportación por HTTP |
| studio/reference.py, studio/client.py | ciclo de vida de referencia en la sesión, paneles privados y transporte HTTP |
| web/ | sitio oficial Next.js, exhibición curada, descargas locales y metadatos |
| tests/ | pruebas unitarias y contractuales, fixtures pequeñas sintéticas etiquetadas |

## Ciclo de ejecución
1. Bootstrap y dependencias fijadas en requirements.txt; registrar Python y versiones.
2. Recolección piloto (10), luego objetivo 300–600 imágenes válidas o todas las disponibles hasta ese máximo, mínimo 150. No usar el piloto para métricas finales.
3. Extracción y entrenamiento offline. Guardar archivos solo al completar exitosamente (temporales y reemplazo atómico cuando aplique).
4. Iniciar API con `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`; `python -m streamlit run studio/app.py --server.address 127.0.0.1` para Studio.
5. Generar galería y evidencias. La caché se excluye del ZIP: README debe describir rehidratación de imágenes antes de posters; no reentrenar ni recolectar si CSV y modelos ya existen. No descargar desde el handler. Si falta caché, informar cómo rehidratar.

## Decisiones de calidad
- CPU: descargas max 6; K-means con hilos numéricos acotados, evitar paralelismo anidado; benchmark del piloto. Random forest 200–300 árboles, semilla 42, paralelismo controlado y CV sin nested oversubscription. No tuning exhaustivo; medir antes de optimizar.
- Seguridad: TLS verificado, dominios de imagen retornados por la fuente y HTTPS, no seguir a localhost/IP privadas; límites de tamaño razonables, timeout, validar con Pillow y escribir de forma atómica; rechazar formatos no imagen. No aceptar URLs ni rutas de usuario en endpoints. No cargar joblib de terceros. Escuchar localhost.
- Calidad: 8 pruebas de API mínimas y más pruebas para inferencia, orden, licencia, contraste y assets. Separar test de integración con dataset real de pruebas unitarias reproducibles sin internet.
- Caché de renders en memoria opcional y acotada; no necesaria para la primera versión. Las claves incluirían versión del render, obra y variante. No generar assets al iniciar aplicación.
- No hacer inferencia histórica como verdad: mostrar que predicción cromática es experimental, con métricas y advertencia de incertidumbre.

## Verificación de entrega
El ZIP final del alumno se llama apellido_nombre_PaletteForge.zip. Incluir notebooks con salidas reales, datos y modelos, outputs, evidencias y créditos; excluir cache, .venv, temporales, .git y archivos internos de desarrollo que no aporten a la entrega. Conservar las especificaciones en el workspace.
