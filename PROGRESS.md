# Estado de desarrollo
- Estado: Fase 02 (Paletas y features — B) completada.
- Fase activa: 02_palettes (cerrada) -> siguiente: 03_train.
- Último resultado verificado: 400 paletas válidas en `data/palettes.json` y `data/features.csv` (38 features + `id`, 0 fallos), 240/400 con contraste >=4.5:1 (160 incompatibles registradas en `data/contrast_report.json`), 12/12 tests aprobados y `notebooks/02_palettes.ipynb` ejecutado.
- Próximo prompt: prompts/03_train.md.
- Modelos disponibles/cuota: no aplica en fase 02.
- Decisiones iniciales: arquitectura modular local; opcionales 6, 8 y 10; 300–600 obras como objetivo flexible, mínimo 150; dirección artística sobria, assets PNG por Pillow.
- Bloqueos: ninguno.

## Registro de fases
- Fase y fecha: `00_bootstrap` — 2026-11-30
  - Archivos: `app/__init__.py`, `scripts/__init__.py`, `app/config.py`, `tests/test_bootstrap.py`, `README.md`
  - Resultado: smoke test OK; `pytest tests/test_bootstrap.py -v` -> `3 passed in 0.11s`.
- Fase y fecha: `01_collect` — 2026-11-30
  - Archivos: `scripts/collect.py`, `scripts/hydrate_cache.py`, `tests/test_collect.py`, `notebooks/01_recoleccion.ipynb`, `data/artworks.csv`, `data/creditos_obras.csv`, `data/collection_failures.json`
  - Resultado: 400 pinturas CC0 válidas (`0` fallos), `7 passed in 4.29s`, notebook 01 ejecutado.
- Fase y fecha: `02_palettes` — 2026-11-30
  - Archivos modificados: `app/contrast.py`, `app/palette.py`, `scripts/extract.py`, `tests/test_palette_contrast.py`, `notebooks/02_palettes.ipynb`, `data/features.csv`, `data/palettes.json`, `data/contrast_report.json`, `data/extraction_failures.json`, `data/extract_manifest.json`, `data/pilot/*`, `TASKS.md`, `PROGRESS.md`
  - Comandos y resultados reales:
    - `.\.venv\Scripts\python.exe -m pytest tests/test_bootstrap.py tests/test_collect.py tests/test_palette_contrast.py --basetemp=.pytest_tmp -v` -> `12 passed in 5.13s`
    - Piloto (10): `.\.venv\Scripts\python.exe -m scripts.extract --artworks-csv data/pilot/artworks.csv --cache-dir cache --output-dir data/pilot` -> 10/10 válidas, 9 accesibles, 1 incompatible
    - Completa (400): `.\.venv\Scripts\python.exe -m scripts.extract --artworks-csv data/artworks.csv --cache-dir cache --output-dir data` -> 400/400 válidas, 0 fallos, 38 features finitas, shares=1, 240 accesibles (>=4.5:1) y 160 incompatibles registradas
    - Notebook: `.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_palettes.ipynb` -> exit 0 (`36276 bytes`)
  - Criterios verificados: B1–B4 completados.
  - Bloqueos pendientes: ninguno.
  - Siguiente prompt: `prompts/03_train.md`.
