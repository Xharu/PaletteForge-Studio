"""Local ML model loading and inference service for Palette Forge API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import joblib
import numpy as np
import pandas as pd
import sklearn

from app.config import (
    DEPT_META_PATH,
    DEPT_MODEL_PATH,
    YEAR_META_PATH,
    YEAR_MODEL_PATH,
)
from app.palette import FEATURE_NAMES, features_from_hex_payload


class ModelsService:
    """Loads trusted local joblib models once and serves canonical 38-feature inference."""

    def __init__(
        self,
        regressor: Any,
        classifier: Any,
        year_meta: dict[str, Any],
        dept_meta: dict[str, Any],
    ) -> None:
        self.regressor = regressor
        self.classifier = classifier
        self.year_meta = year_meta
        self.dept_meta = dept_meta
        self.feature_names: list[str] = list(year_meta["feature_names"])
        self.model_version: str = (
            f"{year_meta['model_name']} + {dept_meta['model_name']}"
        )

    @classmethod
    def from_files(
        cls,
        year_model_path: Path = YEAR_MODEL_PATH,
        year_meta_path: Path = YEAR_META_PATH,
        dept_model_path: Path = DEPT_MODEL_PATH,
        dept_meta_path: Path = DEPT_META_PATH,
    ) -> ModelsService:
        """Load and validate trusted local joblib artifacts and metadata JSONs."""
        for path in (year_model_path, year_meta_path, dept_model_path, dept_meta_path):
            if not Path(path).exists():
                raise FileNotFoundError(f"Missing required model artifact: {path}")

        year_meta = json.loads(Path(year_meta_path).read_text(encoding="utf-8"))
        dept_meta = json.loads(Path(dept_meta_path).read_text(encoding="utf-8"))

        runtime_sklearn = sklearn.__version__
        for label, meta in (("year_regressor", year_meta), ("department_classifier", dept_meta)):
            expected_sklearn = meta.get("sklearn_version")
            if expected_sklearn != runtime_sklearn:
                raise RuntimeError(
                    f"scikit-learn version mismatch for {label}: "
                    f"expected {expected_sklearn}, got {runtime_sklearn}"
                )
            if list(meta.get("feature_names") or []) != list(FEATURE_NAMES):
                raise RuntimeError(
                    f"Feature contract mismatch in {label} metadata."
                )

        regressor = joblib.load(year_model_path)
        classifier = joblib.load(dept_model_path)
        return cls(
            regressor=regressor,
            classifier=classifier,
            year_meta=year_meta,
            dept_meta=dept_meta,
        )

    def predict(
        self,
        colors: Sequence[str],
        shares: Sequence[float],
    ) -> dict[str, Any]:
        """Canonicalize payload, compute 38 features, and return year & department predictions."""
        return self.predict_features(features_from_hex_payload(colors, shares))

    def predict_features(self, features: Mapping[str, float]) -> dict[str, Any]:
        """Run the same models on a feature vector already derived on the server."""
        row = [[features[name] for name in self.feature_names]]
        x_df = pd.DataFrame(row, columns=self.feature_names)

        predicted_year = round(float(self.regressor.predict(x_df)[0]), 2)
        probs = self.classifier.predict_proba(x_df)[0]
        classes = [str(c) for c in self.classifier.classes_]
        probabilities = {
            cls_name: round(float(prob), 4)
            for cls_name, prob in zip(classes, probs)
        }
        predicted_department = classes[int(np.argmax(probs))]

        return {
            "predicted_year": predicted_year,
            "predicted_department": predicted_department,
            "department_probabilities": probabilities,
            "model_version": self.model_version,
        }
