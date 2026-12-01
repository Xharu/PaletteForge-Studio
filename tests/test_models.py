"""Unit and artifact invariant tests for ML training, loading, and inference."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
import sklearn

from app.config import DEPT_META_PATH, DEPT_MODEL_PATH, YEAR_META_PATH, YEAR_MODEL_PATH
from app.palette import FEATURE_NAMES
from scripts import train


def test_selection_rules_prefer_simple_within_tolerance() -> None:
    """Verify pre-frozen selection rules prefer simpler models within tolerance."""
    reg_cv_close = {
        "LinearRegression": {"mae_mean": 100.0},
        "RandomForestRegressor": {"mae_mean": 96.0},  # 4.17% diff <= 5%
    }
    reg_name, _ = train.select_regression_model(reg_cv_close)
    assert reg_name == "LinearRegression"

    reg_cv_far = {
        "LinearRegression": {"mae_mean": 120.0},
        "RandomForestRegressor": {"mae_mean": 100.0},  # 20% diff > 5%
    }
    reg_name_far, _ = train.select_regression_model(reg_cv_far)
    assert reg_name_far == "RandomForestRegressor"

    clf_cv_close = {
        "LogisticRegression": {"macro_f1_mean": 0.40},
        "RandomForestClassifier": {"macro_f1_mean": 0.415},  # 0.015 <= 0.02
    }
    clf_name, _ = train.select_classification_model(clf_cv_close)
    assert clf_name == "LogisticRegression"

    clf_cv_far = {
        "LogisticRegression": {"macro_f1_mean": 0.35},
        "RandomForestClassifier": {"macro_f1_mean": 0.42},  # 0.07 > 0.02
    }
    clf_name_far, _ = train.select_classification_model(clf_cv_far)
    assert clf_name_far == "RandomForestClassifier"


def test_no_leakage_and_join_validation(tmp_path: Path) -> None:
    """Verify 1:1 join validation and rejection of identifier/target columns as features."""
    art_csv = tmp_path / "artworks.csv"
    feat_csv = tmp_path / "features.csv"

    pd.DataFrame(
        [
            {"id": 1, "creation_date_earliest": 1800, "department": "A"},
            {"id": 2, "creation_date_earliest": 1850, "department": "B"},
        ]
    ).to_csv(art_csv, index=False)

    bad_feats = pd.DataFrame(
        [
            {"id": 1, **{name: 0.1 for name in FEATURE_NAMES}},
            {"id": 3, **{name: 0.2 for name in FEATURE_NAMES}},
        ]
    )
    bad_feats.to_csv(feat_csv, index=False)

    with pytest.raises(ValueError, match="1:1"):
        train.load_and_validate_dataset(art_csv, feat_csv)

    for forbidden in ("id", "title", "creation_date_earliest", "department", "culture"):
        assert forbidden not in FEATURE_NAMES


def test_exported_artifacts_load_and_predict() -> None:
    """Verify trained joblib artifacts and metadata JSONs load and produce valid predictions."""
    if not (YEAR_MODEL_PATH.exists() and DEPT_MODEL_PATH.exists()):
        pytest.skip("Trained model artifacts not yet generated.")

    year_meta = json.loads(YEAR_META_PATH.read_text(encoding="utf-8"))
    dept_meta = json.loads(DEPT_META_PATH.read_text(encoding="utf-8"))

    assert year_meta["sklearn_version"] == sklearn.__version__
    assert dept_meta["sklearn_version"] == sklearn.__version__
    assert year_meta["feature_names"] == list(FEATURE_NAMES)
    assert dept_meta["feature_names"] == list(FEATURE_NAMES)
    assert len(FEATURE_NAMES) == 38

    reg_model = joblib.load(YEAR_MODEL_PATH)
    clf_model = joblib.load(DEPT_MODEL_PATH)

    sample = pd.DataFrame([{name: 0.2 for name in FEATURE_NAMES}])[list(FEATURE_NAMES)]
    pred_year = float(reg_model.predict(sample)[0])
    assert np.isfinite(pred_year)

    probs = clf_model.predict_proba(sample)[0]
    assert len(probs) == len(dept_meta["class_labels"])
    assert list(clf_model.classes_) == dept_meta["class_labels"]
    assert np.all((probs >= 0.0) & (probs <= 1.0))
    assert np.sum(probs) == pytest.approx(1.0, abs=1e-6)
