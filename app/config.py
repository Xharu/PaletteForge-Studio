"""Central configuration for Palette Forge Studio."""

from __future__ import annotations

from pathlib import Path

# Project root resolved relative to this file (app/config.py -> repo root)
ROOT_DIR: Path = Path(__file__).resolve().parent.parent

# Core directories
APP_DIR: Path = ROOT_DIR / "app"
DATA_DIR: Path = ROOT_DIR / "data"
CACHE_DIR: Path = ROOT_DIR / "cache"
MODELS_DIR: Path = ROOT_DIR / "models"
OUTPUTS_DIR: Path = ROOT_DIR / "outputs"
METRICS_DIR: Path = OUTPUTS_DIR / "metrics"
POSTERS_DIR: Path = OUTPUTS_DIR / "posters"
THEMES_DIR: Path = OUTPUTS_DIR / "themes"

# Data & model artifact paths
ARTWORKS_CSV: Path = DATA_DIR / "artworks.csv"
CREDITS_CSV: Path = DATA_DIR / "creditos_obras.csv"
FEATURES_CSV: Path = DATA_DIR / "features.csv"
PALETTES_JSON: Path = DATA_DIR / "palettes.json"

YEAR_MODEL_PATH: Path = MODELS_DIR / "year_regressor.joblib"
YEAR_META_PATH: Path = MODELS_DIR / "year_regressor_meta.json"
DEPT_MODEL_PATH: Path = MODELS_DIR / "department_classifier.joblib"
DEPT_META_PATH: Path = MODELS_DIR / "department_classifier_meta.json"

# Reproducibility & pipeline constants
RANDOM_SEED: int = 42
PALETTE_WIDTH: int = 80
K_CLUSTERS: int = 5
MAX_WORKERS: int = 6

# Local API base URL
API_HOST: str = "127.0.0.1"
API_PORT: int = 8000
API_BASE_URL: str = f"http://{API_HOST}:{API_PORT}"
