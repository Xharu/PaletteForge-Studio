# Estado de desarrollo
- Estado: Fase 01 (Recolección de datos — A) completada.
- Fase activa: 01_collect (cerrada) -> siguiente: 02_palettes.
- Último resultado verificado: 400 pinturas CC0 válidas en `data/artworks.csv` y `data/creditos_obras.csv` (0 fallos, 400 imágenes JPEG válidas en `cache/`), 7/7 tests aprobados y `notebooks/01_recoleccion.ipynb` ejecutado con salidas reales.
- Próximo prompt: prompts/02_palettes.md.
- Modelos disponibles/cuota: no aplica en fase 01.
- Decisiones iniciales: arquitectura modular local; opcionales 6, 8 y 10; 300–600 obras como objetivo flexible, mínimo 150; dirección artística sobria, assets PNG por Pillow.
- Bloqueos: ninguno.

## Registro de fases
- Fase y fecha: `00_bootstrap` — 2026-11-30
  - Archivos: `app/__init__.py`, `scripts/__init__.py`, `app/config.py`, `tests/test_bootstrap.py`, `README.md`
  - Resultado: smoke test OK; `pytest tests/test_bootstrap.py -v` -> `3 passed in 0.11s`.
- Fase y fecha: `01_collect` — 2026-11-30
  - Archivos modificados: `scripts/collect.py`, `scripts/hydrate_cache.py`, `tests/test_collect.py`, `notebooks/01_recoleccion.ipynb`, `data/pilot/*`, `data/artworks.csv`, `data/creditos_obras.csv`, `data/collection_failures.json`, `TASKS.md`, `PROGRESS.md`
  - Comandos y resultados reales:
    - `.\.venv\Scripts\python.exe -m pytest tests/test_bootstrap.py tests/test_collect.py -v` -> `7 passed in 4.29s`
    - Piloto: `.\.venv\Scripts\python.exe -m scripts.collect --target 10 --output-dir data/pilot --cache-dir cache` -> 10 válidas, 0 fallos; `hydrate_cache` sobre piloto -> `already_cached: 10, downloaded: 0`
    - Completa: `.\.venv\Scripts\python.exe -m scripts.collect --target 400 --output-dir data --cache-dir cache` -> 400 válidas, 400 créditos, 0 fallos (`cached: 10, downloaded: 390, pages_fetched: 4`), años `-300..1929` (400 no nulos)
    - Notebook: `.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_recoleccion.ipynb` -> exit 0 (`14329 bytes`)
  - Criterios verificados: A1–A4 completados. Departamentos >=20 obras: 6 clases (`European Painting and Sculpture` 114, `Modern European Painting and Sculpture` 90, `American Painting and Sculpture` 66, `Medieval Art` 46, `Chinese Art` 32, `Japanese Art` 27) + 4 minoritarios (25 agrupables en `Other`).
  - Bloqueos pendientes: ninguno.
  - Siguiente prompt: `prompts/02_palettes.md`.
