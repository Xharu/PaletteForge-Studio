"""Initial bootstrap tests for package imports and central configuration."""

from __future__ import annotations

from pathlib import Path

import app
import scripts
from app import config


def test_packages_importable() -> None:
    """Verify core packages can be imported."""
    assert app is not None
    assert scripts is not None


def test_config_constants() -> None:
    """Verify reproducibility and pipeline constants."""
    assert config.RANDOM_SEED == 42
    assert config.PALETTE_WIDTH == 80
    assert config.K_CLUSTERS == 5
    assert config.MAX_WORKERS == 6
    assert config.API_BASE_URL == "http://127.0.0.1:8000"


def test_config_paths_relative_to_root() -> None:
    """Verify configured paths are anchored to the repository root."""
    assert isinstance(config.ROOT_DIR, Path)
    assert config.ROOT_DIR.exists()
    assert config.APP_DIR == config.ROOT_DIR / "app"
    assert config.DATA_DIR == config.ROOT_DIR / "data"
    assert config.MODELS_DIR == config.ROOT_DIR / "models"
    assert config.OUTPUTS_DIR == config.ROOT_DIR / "outputs"
    assert config.CACHE_DIR == config.ROOT_DIR / "cache"
