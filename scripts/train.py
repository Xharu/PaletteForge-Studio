"""Offline ML training, 5-fold CV evaluation, model selection, and artifact export."""

from __future__ import annotations

import os

# Avoid nested oversubscription in BLAS/OpenMP
for _env_var in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ.setdefault(_env_var, "1")

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import joblib
import matplotlib
import numpy as np
import pandas as pd
import sklearn
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    r2_score,
)
from sklearn.model_selection import KFold, StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from app.config import (
    ARTWORKS_CSV,
    DEPT_META_PATH,
    DEPT_MODEL_PATH,
    FEATURES_CSV,
    METRICS_DIR,
    MODELS_DIR,
    RANDOM_SEED,
)
from app.palette import FEATURE_NAMES

SCHEMA_VERSION = "1.0"
FEATURE_VERSION = "1.0"
REG_MIN_YEAR = 1300
REG_MAX_YEAR = 1950
MIN_CLASS_COUNT = 20
N_ESTIMATORS = 300
CV_FOLDS = 5
MAX_RF_THREADS = 8

REG_SELECTION_RULE = (
    "Select non-dummy model with lowest 5-fold CV MAE on train; "
    "prefer LinearRegression if relative MAE difference <= 5%."
)
CLF_SELECTION_RULE = (
    "Select non-dummy model with highest 5-fold CV macro-F1 on train; "
    "prefer LogisticRegression if absolute macro-F1 difference <= 0.02."
)


def _file_sha256(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


def _atomic_joblib_dump(obj: Any, path: Path) -> None:
    """Serialize artifact with joblib atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".joblib.tmp")
    joblib.dump(obj, tmp_path)
    os.replace(tmp_path, path)


def load_and_validate_dataset(
    artworks_csv: Path = ARTWORKS_CSV,
    features_csv: Path = FEATURES_CSV,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load artworks and features, validate 1:1 join and strict 38-feature schema."""
    if not artworks_csv.exists():
        raise FileNotFoundError(f"Missing artworks CSV: {artworks_csv}")
    if not features_csv.exists():
        raise FileNotFoundError(f"Missing features CSV: {features_csv}")

    artworks_df = pd.read_csv(artworks_csv, encoding="utf-8")
    features_df = pd.read_csv(features_csv, encoding="utf-8")

    expected_feature_cols = ["id", *FEATURE_NAMES]
    if list(features_df.columns) != expected_feature_cols:
        raise ValueError(
            f"features.csv columns mismatch: expected {len(expected_feature_cols)} "
            f"columns starting with id, got {list(features_df.columns)[:5]}"
        )

    art_ids = set(artworks_df["id"].astype(int))
    feat_ids = set(features_df["id"].astype(int))
    if len(artworks_df) != len(art_ids) or len(features_df) != len(feat_ids):
        raise ValueError("Duplicate artwork IDs detected in CSV inputs.")
    if art_ids != feat_ids:
        raise ValueError("artworks.csv and features.csv do not match 1:1 on id.")

    feature_matrix = features_df[list(FEATURE_NAMES)].to_numpy(dtype=float)
    if not np.isfinite(feature_matrix).all():
        raise ValueError("features.csv contains non-finite (NaN/Inf) values.")

    merged = artworks_df.merge(features_df, on="id", how="inner", validate="one_to_one")
    merged = merged.sort_values("id").reset_index(drop=True)

    dataset_hash = hashlib.sha256(
        (_file_sha256(artworks_csv) + ":" + _file_sha256(features_csv)).encode("utf-8")
    ).hexdigest()

    info = {
        "total_joined": len(merged),
        "dataset_hash": dataset_hash,
    }
    return merged, info


def prepare_regression_data(
    merged_df: pd.DataFrame,
    min_year: int = REG_MIN_YEAR,
    max_year: int = REG_MAX_YEAR,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Filter non-null years within [min_year, max_year] and record exclusions."""
    total = len(merged_df)
    non_null_df = merged_df[merged_df["creation_date_earliest"].notna()].copy()
    non_null_df["creation_date_earliest"] = non_null_df["creation_date_earliest"].astype(int)
    null_excluded = total - len(non_null_df)

    in_range_df = non_null_df[
        (non_null_df["creation_date_earliest"] >= min_year)
        & (non_null_df["creation_date_earliest"] <= max_year)
    ].copy()
    out_of_range_excluded = len(non_null_df) - len(in_range_df)

    stats = {
        "total_before_filter": total,
        "excluded_null_year": null_excluded,
        "excluded_out_of_range": out_of_range_excluded,
        "retained_count": len(in_range_df),
        "training_range": [min_year, max_year],
        "observed_min_year": int(non_null_df["creation_date_earliest"].min()),
        "observed_max_year": int(non_null_df["creation_date_earliest"].max()),
    }
    return in_range_df.reset_index(drop=True), stats


def prepare_classification_data(
    merged_df: pd.DataFrame,
    min_class_count: int = MIN_CLASS_COUNT,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Group rare departments (< min_class_count) into 'Other' and verify CV feasibility."""
    df = merged_df.copy()
    df["department"] = df["department"].fillna("Unknown").astype(str).str.strip()
    raw_counts = df["department"].value_counts()
    keep = raw_counts[raw_counts >= min_class_count].index
    df["department_grouped"] = df["department"].where(df["department"].isin(keep), "Other")

    grouped_counts = df["department_grouped"].value_counts().to_dict()
    if len(grouped_counts) < 2:
        raise ValueError("Classification requires at least 2 classes after grouping.")

    # Verify feasibility for 80/20 split and 5-fold StratifiedKFold on train (0.8 * count >= 5)
    min_group_size = min(grouped_counts.values())
    expected_train_min = int(min_group_size * 0.8)
    if expected_train_min < CV_FOLDS:
        raise ValueError(
            f"Smallest grouped class has {min_group_size} items (~{expected_train_min} in train), "
            f"insufficient for {CV_FOLDS}-fold StratifiedKFold. Collect more data first."
        )

    stats = {
        "raw_department_counts": {str(k): int(v) for k, v in raw_counts.items()},
        "grouped_class_counts": {str(k): int(v) for k, v in grouped_counts.items()},
        "min_class_count_threshold": min_class_count,
        "class_labels": sorted(str(k) for k in grouped_counts.keys()),
    }
    return df, stats


def select_regression_model(cv_results: dict[str, dict[str, float]]) -> tuple[str, str]:
    """Apply pre-frozen selection rule for regression using CV MAE on train only."""
    lin_mae = cv_results["LinearRegression"]["mae_mean"]
    rf_mae = cv_results["RandomForestRegressor"]["mae_mean"]
    best_mae = min(lin_mae, rf_mae)
    rel_diff = abs(rf_mae - lin_mae) / best_mae if best_mae > 0 else 0.0

    if lin_mae <= rf_mae or rel_diff <= 0.05:
        reason = (
            f"Selected LinearRegression (CV MAE={lin_mae:.2f} vs RandomForest={rf_mae:.2f}; "
            f"relative diff={rel_diff * 100:.2f}% <= 5% or simpler model better)."
        )
        return "LinearRegression", reason

    reason = (
        f"Selected RandomForestRegressor (CV MAE={rf_mae:.2f} vs LinearRegression={lin_mae:.2f}; "
        f"relative improvement={rel_diff * 100:.2f}% > 5%)."
    )
    return "RandomForestRegressor", reason


def select_classification_model(cv_results: dict[str, dict[str, float]]) -> tuple[str, str]:
    """Apply pre-frozen selection rule for classification using CV macro-F1 on train only."""
    log_f1 = cv_results["LogisticRegression"]["macro_f1_mean"]
    rf_f1 = cv_results["RandomForestClassifier"]["macro_f1_mean"]
    abs_diff = abs(rf_f1 - log_f1)

    if log_f1 >= rf_f1 or abs_diff <= 0.02:
        reason = (
            f"Selected LogisticRegression (CV macro-F1={log_f1:.4f} vs RandomForest={rf_f1:.4f}; "
            f"abs diff={abs_diff:.4f} <= 0.02 or simpler model better)."
        )
        return "LogisticRegression", reason

    reason = (
        f"Selected RandomForestClassifier (CV macro-F1={rf_f1:.4f} vs LogisticRegression={log_f1:.4f}; "
        f"abs improvement={abs_diff:.4f} > 0.02)."
    )
    return "RandomForestClassifier", reason


def _plot_real_vs_predicted(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    model_name: str,
    out_path: Path,
) -> None:
    """Save scatter plot of actual vs predicted creation years."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.scatter(y_true, y_pred, alpha=0.65, edgecolors="#1f2937", linewidths=0.4, color="#2563eb")
    min_val = min(float(y_true.min()), float(y_pred.min()))
    max_val = max(float(y_true.max()), float(y_pred.max()))
    ax.plot([min_val, max_val], [min_val, max_val], "--", color="#dc2626", linewidth=1.3, label="Ideal (y = x)")
    ax.set_xlabel("Actual Year")
    ax.set_ylabel("Predicted Year")
    ax.set_title(f"Real vs Predicted Year — {model_name} (Test Holdout)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def _plot_confusion_matrix(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: list[str],
    model_name: str,
    out_path: Path,
) -> None:
    """Save labeled confusion matrix plot for classification test holdout."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    short_labels = [lbl.replace(" Painting and Sculpture", " P&S") for lbl in labels]
    fig, ax = plt.subplots(figsize=(8, 6.5))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=short_labels)
    disp.plot(ax=ax, cmap="Blues", xticks_rotation=30, colorbar=False)
    ax.set_title(f"Confusion Matrix — {model_name} (Test Holdout)")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def train_pipeline(
    artworks_csv: Path = ARTWORKS_CSV,
    features_csv: Path = FEATURES_CSV,
    models_dir: Path = MODELS_DIR,
    metrics_dir: Path = METRICS_DIR,
) -> dict[str, Any]:
    """Run full 6-model training, 5-fold CV, selection, export, and diagnostics."""
    merged_df, dataset_info = load_and_validate_dataset(artworks_csv, features_csv)
    reg_df, reg_stats = prepare_regression_data(merged_df)
    clf_df, clf_stats = prepare_classification_data(merged_df)

    rf_threads = min(MAX_RF_THREADS, os.cpu_count() or 1)
    feature_cols = list(FEATURE_NAMES)

    # --- 1. Regression (Year) ---
    X_reg = reg_df[feature_cols]
    y_reg = reg_df["creation_date_earliest"].to_numpy(dtype=float)
    X_reg_train, X_reg_test, y_reg_train, y_reg_test, idx_reg_train, idx_reg_test = train_test_split(
        X_reg, y_reg, reg_df.index.to_numpy(), test_size=0.2, random_state=RANDOM_SEED
    )

    reg_models = {
        "DummyRegressor": DummyRegressor(strategy="mean"),
        "LinearRegression": make_pipeline(StandardScaler(), LinearRegression()),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=N_ESTIMATORS, random_state=RANDOM_SEED, n_jobs=rf_threads
        ),
    }

    reg_kf = KFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
    reg_cv: dict[str, dict[str, float]] = {}
    for name, est in reg_models.items():
        scores = cross_validate(
            est,
            X_reg_train,
            y_reg_train,
            cv=reg_kf,
            scoring={"r2": "r2", "mae": "neg_mean_absolute_error"},
            n_jobs=1,
        )
        r2_vals = scores["test_r2"]
        mae_vals = -scores["test_mae"]
        reg_cv[name] = {
            "r2_mean": float(np.mean(r2_vals)),
            "r2_std": float(np.std(r2_vals)),
            "mae_mean": float(np.mean(mae_vals)),
            "mae_std": float(np.std(mae_vals)),
        }

    # Select regression model BEFORE evaluating test set
    selected_reg_name, reg_selection_reason = select_regression_model(reg_cv)

    reg_test_metrics: dict[str, dict[str, float]] = {}
    reg_test_preds: dict[str, np.ndarray] = {}
    for name, est in reg_models.items():
        est.fit(X_reg_train, y_reg_train)
        preds = est.predict(X_reg_test)
        reg_test_preds[name] = preds
        reg_test_metrics[name] = {
            "r2": float(r2_score(y_reg_test, preds)),
            "mae": float(mean_absolute_error(y_reg_test, preds)),
        }

    selected_reg_estimator = reg_models[selected_reg_name]
    baseline_beats_reg = (
        reg_test_metrics["DummyRegressor"]["mae"] < reg_test_metrics[selected_reg_name]["mae"]
    )

    # --- 2. Classification (Department) ---
    X_clf = clf_df[feature_cols]
    y_clf = clf_df["department_grouped"].to_numpy(dtype=str)
    X_clf_train, X_clf_test, y_clf_train, y_clf_test, idx_clf_train, idx_clf_test = train_test_split(
        X_clf,
        y_clf,
        clf_df.index.to_numpy(),
        test_size=0.2,
        random_state=RANDOM_SEED,
        stratify=y_clf,
    )

    clf_models = {
        "DummyClassifier": DummyClassifier(strategy="most_frequent"),
        "LogisticRegression": make_pipeline(
            StandardScaler(),
            LogisticRegression(
                max_iter=2000, class_weight="balanced", random_state=RANDOM_SEED
            ),
        ),
        "RandomForestClassifier": RandomForestClassifier(
            n_estimators=N_ESTIMATORS,
            class_weight="balanced_subsample",
            random_state=RANDOM_SEED,
            n_jobs=rf_threads,
        ),
    }

    clf_skf = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_SEED)
    clf_cv: dict[str, dict[str, float]] = {}
    for name, est in clf_models.items():
        scores = cross_validate(
            est,
            X_clf_train,
            y_clf_train,
            cv=clf_skf,
            scoring={"accuracy": "accuracy", "macro_f1": "f1_macro"},
            n_jobs=1,
        )
        acc_vals = scores["test_accuracy"]
        f1_vals = scores["test_macro_f1"]
        clf_cv[name] = {
            "accuracy_mean": float(np.mean(acc_vals)),
            "accuracy_std": float(np.std(acc_vals)),
            "macro_f1_mean": float(np.mean(f1_vals)),
            "macro_f1_std": float(np.std(f1_vals)),
        }

    # Select classification model BEFORE evaluating test set
    selected_clf_name, clf_selection_reason = select_classification_model(clf_cv)

    clf_test_metrics: dict[str, dict[str, float]] = {}
    clf_test_preds: dict[str, np.ndarray] = {}
    for name, est in clf_models.items():
        est.fit(X_clf_train, y_clf_train)
        preds = est.predict(X_clf_test)
        clf_test_preds[name] = preds
        clf_test_metrics[name] = {
            "accuracy": float(accuracy_score(y_clf_test, preds)),
            "macro_f1": float(f1_score(y_clf_test, preds, average="macro", zero_division=0)),
        }

    selected_clf_estimator = clf_models[selected_clf_name]
    baseline_beats_clf = (
        clf_test_metrics["DummyClassifier"]["macro_f1"]
        > clf_test_metrics[selected_clf_name]["macro_f1"]
    )

    # --- 3. Comparison table & error cases ---
    comparison_rows: list[dict[str, Any]] = []
    for name in ("DummyRegressor", "LinearRegression", "RandomForestRegressor"):
        comparison_rows.append(
            {
                "problem": "regression",
                "model": name,
                "selected": name == selected_reg_name,
                "primary_metric_name": "MAE",
                "cv_primary_mean": round(reg_cv[name]["mae_mean"], 4),
                "cv_primary_std": round(reg_cv[name]["mae_std"], 4),
                "test_primary": round(reg_test_metrics[name]["mae"], 4),
                "secondary_metric_name": "R2",
                "cv_secondary_mean": round(reg_cv[name]["r2_mean"], 4),
                "cv_secondary_std": round(reg_cv[name]["r2_std"], 4),
                "test_secondary": round(reg_test_metrics[name]["r2"], 4),
            }
        )
    for name in ("DummyClassifier", "LogisticRegression", "RandomForestClassifier"):
        comparison_rows.append(
            {
                "problem": "classification",
                "model": name,
                "selected": name == selected_clf_name,
                "primary_metric_name": "macro_f1",
                "cv_primary_mean": round(clf_cv[name]["macro_f1_mean"], 4),
                "cv_primary_std": round(clf_cv[name]["macro_f1_std"], 4),
                "test_primary": round(clf_test_metrics[name]["macro_f1"], 4),
                "secondary_metric_name": "accuracy",
                "cv_secondary_mean": round(clf_cv[name]["accuracy_mean"], 4),
                "cv_secondary_std": round(clf_cv[name]["accuracy_std"], 4),
                "test_secondary": round(clf_test_metrics[name]["accuracy"], 4),
            }
        )

    comparison_df = pd.DataFrame(comparison_rows)
    metrics_dir.mkdir(parents=True, exist_ok=True)
    comparison_csv_path = metrics_dir / "model_comparison.csv"
    comparison_df.to_csv(comparison_csv_path, index=False, encoding="utf-8")

    # Concrete error cases
    reg_test_subset = reg_df.loc[idx_reg_test].copy()
    reg_test_subset["predicted_year"] = np.round(reg_test_preds[selected_reg_name], 1)
    reg_test_subset["abs_error"] = np.abs(
        reg_test_subset["creation_date_earliest"] - reg_test_subset["predicted_year"]
    )
    reg_errors = reg_test_subset.sort_values("abs_error", ascending=False).head(5)

    clf_probs = selected_clf_estimator.predict_proba(X_clf_test)
    clf_classes = list(selected_clf_estimator.classes_)
    clf_test_subset = clf_df.loc[idx_clf_test].copy()
    clf_test_subset["predicted_department"] = clf_test_preds[selected_clf_name]
    clf_test_subset["predicted_prob"] = np.round(np.max(clf_probs, axis=1), 4)
    clf_misclassified = clf_test_subset[
        clf_test_subset["department_grouped"] != clf_test_subset["predicted_department"]
    ].sort_values("predicted_prob", ascending=False).head(5)

    error_rows: list[dict[str, Any]] = []
    for _, row in reg_errors.iterrows():
        error_rows.append(
            {
                "problem": "regression",
                "id": int(row["id"]),
                "title": str(row["title"]),
                "artist": str(row["artist"]),
                "actual": str(int(row["creation_date_earliest"])),
                "predicted": str(float(row["predicted_year"])),
                "detail": f"abs_error={row['abs_error']:.1f} years",
            }
        )
    for _, row in clf_misclassified.iterrows():
        error_rows.append(
            {
                "problem": "classification",
                "id": int(row["id"]),
                "title": str(row["title"]),
                "artist": str(row["artist"]),
                "actual": str(row["department_grouped"]),
                "predicted": str(row["predicted_department"]),
                "detail": f"top_prob={row['predicted_prob']:.4f}",
            }
        )
    error_cases_df = pd.DataFrame(error_rows)
    error_cases_path = metrics_dir / "error_cases.csv"
    error_cases_df.to_csv(error_cases_path, index=False, encoding="utf-8")

    # Plots
    real_vs_pred_path = metrics_dir / "real_vs_predicted.png"
    _plot_real_vs_predicted(
        y_reg_test,
        reg_test_preds[selected_reg_name],
        selected_reg_name,
        real_vs_pred_path,
    )

    confusion_path = metrics_dir / "confusion_matrix.png"
    _plot_confusion_matrix(
        y_clf_test,
        clf_test_preds[selected_clf_name],
        clf_classes,
        selected_clf_name,
        confusion_path,
    )

    # --- 4. Export selected models (fit on TRAIN) and metadata ---
    year_model_path = models_dir / "year_regressor.joblib"
    year_meta_path = models_dir / "year_regressor_meta.json"
    dept_model_path = models_dir / "department_classifier.joblib"
    dept_meta_path = models_dir / "department_classifier_meta.json"

    _atomic_joblib_dump(selected_reg_estimator, year_model_path)
    _atomic_joblib_dump(selected_clf_estimator, dept_model_path)

    python_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    year_meta = {
        "schema_version": SCHEMA_VERSION,
        "model_name": selected_reg_name,
        "feature_names": feature_cols,
        "feature_version": FEATURE_VERSION,
        "sklearn_version": sklearn.__version__,
        "python_version": python_ver,
        "random_state": RANDOM_SEED,
        "selection_rule": REG_SELECTION_RULE,
        "selection_reason": reg_selection_reason,
        "train_count": int(len(X_reg_train)),
        "test_count": int(len(X_reg_test)),
        "cv_metrics": {
            "mae": {"mean": reg_cv[selected_reg_name]["mae_mean"], "std": reg_cv[selected_reg_name]["mae_std"]},
            "r2": {"mean": reg_cv[selected_reg_name]["r2_mean"], "std": reg_cv[selected_reg_name]["r2_std"]},
        },
        "test_metrics": reg_test_metrics[selected_reg_name],
        "dataset_hash": dataset_info["dataset_hash"],
        "training_range": reg_stats["training_range"],
        "baseline_outperforms_selected": baseline_beats_reg,
    }

    dept_meta = {
        "schema_version": SCHEMA_VERSION,
        "model_name": selected_clf_name,
        "feature_names": feature_cols,
        "feature_version": FEATURE_VERSION,
        "sklearn_version": sklearn.__version__,
        "python_version": python_ver,
        "random_state": RANDOM_SEED,
        "selection_rule": CLF_SELECTION_RULE,
        "selection_reason": clf_selection_reason,
        "train_count": int(len(X_clf_train)),
        "test_count": int(len(X_clf_test)),
        "cv_metrics": {
            "macro_f1": {
                "mean": clf_cv[selected_clf_name]["macro_f1_mean"],
                "std": clf_cv[selected_clf_name]["macro_f1_std"],
            },
            "accuracy": {
                "mean": clf_cv[selected_clf_name]["accuracy_mean"],
                "std": clf_cv[selected_clf_name]["accuracy_std"],
            },
        },
        "test_metrics": clf_test_metrics[selected_clf_name],
        "dataset_hash": dataset_info["dataset_hash"],
        "class_labels": clf_classes,
        "baseline_outperforms_selected": baseline_beats_clf,
    }

    _atomic_write_text(year_meta_path, json.dumps(year_meta, indent=2, ensure_ascii=False))
    _atomic_write_text(dept_meta_path, json.dumps(dept_meta, indent=2, ensure_ascii=False))

    run_summary = {
        "dataset_info": dataset_info,
        "regression_stats": reg_stats,
        "classification_stats": clf_stats,
        "selected_regression_model": selected_reg_name,
        "regression_selection_reason": reg_selection_reason,
        "baseline_outperforms_regression": baseline_beats_reg,
        "selected_classification_model": selected_clf_name,
        "classification_selection_reason": clf_selection_reason,
        "baseline_outperforms_classification": baseline_beats_clf,
        "comparison": comparison_rows,
        "sample_error_cases": error_rows[:6],
        "artifacts": {
            "year_regressor": str(year_model_path),
            "year_regressor_meta": str(year_meta_path),
            "department_classifier": str(dept_model_path),
            "department_classifier_meta": str(dept_meta_path),
            "model_comparison_csv": str(comparison_csv_path),
            "real_vs_predicted_png": str(real_vs_pred_path),
            "confusion_matrix_png": str(confusion_path),
            "error_cases_csv": str(error_cases_path),
        },
    }
    run_summary_path = metrics_dir / "run_summary.json"
    _atomic_write_text(run_summary_path, json.dumps(run_summary, indent=2, ensure_ascii=False))
    return run_summary


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for ML training."""
    parser = argparse.ArgumentParser(description="Train regression and classification models.")
    parser.add_argument("--artworks-csv", type=Path, default=ARTWORKS_CSV)
    parser.add_argument("--features-csv", type=Path, default=FEATURES_CSV)
    parser.add_argument("--models-dir", type=Path, default=MODELS_DIR)
    parser.add_argument("--metrics-dir", type=Path, default=METRICS_DIR)
    args = parser.parse_args(argv)

    summary = train_pipeline(
        artworks_csv=args.artworks_csv,
        features_csv=args.features_csv,
        models_dir=args.models_dir,
        metrics_dir=args.metrics_dir,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
