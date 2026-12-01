# Estado de desarrollo
- Estado: Fase 03 (Machine Learning — C) completada.
- Fase activa: 03_train (cerrada) -> siguiente: 04_render.
- Último resultado verificado: 6 modelos evaluados (CV 5 folds solo train + holdout test), seleccionados `RandomForestRegressor` (CV MAE 123.08, Test MAE 129.85, Test R² 0.1337) y `LogisticRegression` (CV macro-F1 0.3394, Test macro-F1 0.2687, Test Acc 0.3750); artefactos `models/*.joblib`, `*_meta.json`, `outputs/metrics/*`, `notebooks/03_modelos.ipynb` y `15 passed in 5.01s`.
- Próximo prompt: prompts/04_render.md.
- Modelos disponibles/cuota: no aplica en fase 03.
- Decisiones iniciales: arquitectura modular local; opcionales 6, 8 y 10; 300–600 obras como objetivo flexible, mínimo 150; dirección artística sobria, assets PNG por Pillow.
- Bloqueos: ninguno (nota: `C5` queda pendiente de capturas reales S10/S11).

## Registro de fases
- Fase y fecha: `00_bootstrap` — 2026-11-30
  - Archivos: `app/__init__.py`, `scripts/__init__.py`, `app/config.py`, `tests/test_bootstrap.py`, `README.md`
  - Resultado: smoke test OK; `pytest` -> `3 passed in 0.11s`.
- Fase y fecha: `01_collect` — 2026-11-30
  - Archivos: `scripts/collect.py`, `scripts/hydrate_cache.py`, `tests/test_collect.py`, `notebooks/01_recoleccion.ipynb`, `data/artworks.csv`, `data/creditos_obras.csv`
  - Resultado: 400 pinturas CC0 válidas (`0` fallos), `7 passed in 4.29s`, notebook 01 ejecutado.
- Fase y fecha: `02_palettes` — 2026-11-30
  - Archivos: `app/contrast.py`, `app/palette.py`, `scripts/extract.py`, `tests/test_palette_contrast.py`, `notebooks/02_palettes.ipynb`, `data/features.csv`, `data/palettes.json`, `data/contrast_report.json`
  - Resultado: 400/400 paletas válidas, 38 features finitas, 240 accesibles (>=4.5:1) y 160 incompatibles; `12 passed in 5.13s`, notebook 02 ejecutado.
- Fase y fecha: `03_train` — 2026-11-30
  - Archivos modificados: `scripts/train.py`, `tests/test_models.py`, `notebooks/03_modelos.ipynb`, `models/year_regressor.joblib`, `models/year_regressor_meta.json`, `models/department_classifier.joblib`, `models/department_classifier_meta.json`, `outputs/metrics/*`, `TASKS.md`, `PROGRESS.md`
  - Comandos y resultados reales:
    - `.\.venv\Scripts\python.exe -m scripts.train` -> exit 0; join 1:1 (400); regresión `[1300..1950]` (296 train / 74 test, 30 excluidas <1300); clasificación 7 clases (320 train / 80 test)
    - `.\.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace notebooks/03_modelos.ipynb` -> exit 0 (`209272 bytes`)
    - `.\.venv\Scripts\python.exe -m pytest tests/ --basetemp=.pytest_tmp2 -v` -> `15 passed in 5.01s`
  - Criterios verificados: `C1`, `C2`, `C3`, `C4`, `C6` marcados (`C5` pendiente solo por capturas S10/S11).
  - Bloqueos pendientes: ninguno.
  - Siguiente prompt: `prompts/04_render.md`.
