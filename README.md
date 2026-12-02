# Palette Forge Studio

*From museum to game-ready color.* Palette Forge Studio convierte pinturas CC0 del *Cleveland Museum of Art* en paletas de 5 colores (K-means), posters cromáticos, pantallas temáticas de juego (`title` y `hud`) con contraste WCAG `>= 4.5:1` y predicciones experimentales de año y departamento mediante ML.

## Enlaces de producción

- [Frontend oficial en Vercel](https://palette-forge-studio.vercel.app/)
- [Creative Studio en Streamlit Cloud](https://paletteforge-studio.streamlit.app/)
- [API REST en Render](https://paletteforge-api.onrender.com)
- [Swagger UI](https://paletteforge-api.onrender.com/docs)
- [Repositorio en GitHub](https://github.com/Xharu/PaletteForge-Studio)

El frontend oficial presenta las colecciones curadas. Creative Studio usa la API REST para explorar el catálogo y generar recursos. La configuración de Vercel está en [web/README.md](web/README.md).

La rama `feature/reference-guided-studio` incorpora cinco colecciones y una demostración web de Reference Studio con Grid y Curves. Creative Studio permite analizar imágenes propias, elegir un tema y generar recursos cuando se ejecuta con la API actualizada. El acceso a Reference Studio desde la portada queda marcado como próximamente hasta su publicación. [Exhibición web 10E.5](web/README.md#fase-10e5--exhibición-de-reference-studio) · [Guía de Studio](docs/REFERENCE_STUDIO_USER_GUIDE.md).

La candidata 10E.6 protege los POST privados con una credencial entre servicios en cloud, limita el trabajo costoso y reduce el pico de memoria de la exportación A4. La decisión para publicación pública es NO-GO hasta verificar la instancia real y Linux. [Criterios y variables](docs/RELEASE_READINESS.md) · [Procedimiento de rollback](docs/RELEASE_ROLLBACK_PLAN.md)

## Requisitos del entorno

- **Python:** 3.12.10 (requiere `>= 3.10`)
- **Entorno virtual:** `.venv` local
- **Dependencias:** fijadas en `requirements.txt`

### Activación rápida (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
```

También puedes invocar directamente el intérprete del entorno: `.\.venv\Scripts\python.exe`.

## Orden de ejecución (pipeline offline + API)

> Si `data/artworks.csv`, `data/palettes.json`, `data/features.csv` y `models/*.joblib` ya existen en el repositorio, **no** es necesario volver a recolectar ni reentrenar; si falta `cache/`, rehidratar únicamente las imágenes faltantes antes de generar posters.

1. **Recolección CC0 (Fase 01):**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.collect
   ```
   *(Para restaurar caché faltante desde `data/artworks.csv` sin repetir consultas de API: `.\.venv\Scripts\python.exe -m scripts.hydrate_cache`)*
2. **Extracción de paletas y 38 features (Fase 02):**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.extract
   ```
3. **Entrenamiento y evaluación de 6 modelos (Fase 03):**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.train
   ```
4. **Galería visual: 9 PNG + montaje + reporte de contraste (Fase 04/04B):**
   ```powershell
   .\.venv\Scripts\python.exe -m scripts.generate_gallery
   ```

## Iniciar la API (FastAPI)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Documentación interactiva (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Endpoints obligatorios (`v1`):**
  - `GET /v1/artworks?page=1&limit=20&department=...` — lista paginada ordenada por `id` (filtro exacto sin distinguir mayúsculas).
  - `GET /v1/artworks/{artwork_id}/palette` — paleta de 5 colores, roles (`dark`, `light`, `accent`) y metadatos CC0.
  - `GET /v1/artworks/{artwork_id}/palette.png` — poster vertical `1240×1754` (`image/png`).
  - `GET /v1/artworks/{artwork_id}/theme.png?screen=title|hud&variant=NOCTURNE|ATLAS|ORBIT|SYNAPSE|ELYSIUM` — pantalla `1920×1080` (`image/png`). `NOCTURNE` y `strict` siguen siendo los valores predeterminados.
  - `POST /v1/predictions` — predicción experimental de año y departamento a partir de 5 colores HEX y 5 `shares`.

## Iniciar Creative Studio

Desde la raíz, en una segunda terminal con FastAPI activo.

```powershell
$env:PALETTEFORGE_API_URL = 'http://127.0.0.1:8000'
.\.venv\Scripts\python.exe -m streamlit run studio/app.py --server.address 127.0.0.1 --server.port 8501
```

Abre `http://127.0.0.1:8501` y selecciona Reference Studio. Puedes usar `outputs/reference_studio/10E.3/references/grid.png` para la prueba sintética. [Recorrido de validación](docs/REFERENCE_STUDIO_VALIDATION.md#10e4--fastapi-y-streamlit).

## Ejecutar pruebas automáticas

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```
