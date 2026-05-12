import argparse
import json
import os
from pathlib import Path
from typing import List, Tuple

# Avoid Windows joblib/loky CPU-detection warnings or crashes in restricted environments.
os.environ.setdefault("LOKY_MAX_CPU_COUNT", "4")

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
    VotingClassifier,
    VotingRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGETS_REG = ["stress_score", "anxiety_score"]
TARGETS_CLS = ["stress_level", "anxiety_level"]
KAGGLE_DATASET = "ziya07/student-emotional-and-psychological-state-dataset"

# The API/front-end daily check-in schema. The model will use whichever of these exist
# in the training dataset, plus any extra useful columns found in Kaggle's CSV.
PREFERRED_FEATURES = [
    "age", "gender", "academic_year", "department",
    "attendance", "study_hours", "assignment_load", "exam_pressure",
    "sleep_hours", "screen_time", "caffeine_intake", "physical_activity",
    "facial_emotion", "mood_state", "heart_rate",
    "previous_intervention", "response_score", "reward_score", "final_state",
]

from app.services.model_bundle import ALIASES, WellbeingEnsemble, normalize_dataframe


def score_to_level(score: float) -> str:
    try:
        s = float(score)
    except Exception:
        return "unknown"
    if s >= 80:
        return "critical"
    if s >= 60:
        return "high"
    if s >= 35:
        return "moderate"
    return "low"

def maybe_build_missing_targets(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "stress_score" not in df.columns and "stress_level" in df.columns:
        mapping = {"low": 20, "moderate": 45, "medium": 45, "high": 70, "critical": 90, "severe": 90}
        df["stress_score"] = df["stress_level"].astype(str).str.lower().map(mapping)
    if "anxiety_score" not in df.columns and "anxiety_level" in df.columns:
        mapping = {"low": 20, "moderate": 45, "medium": 45, "high": 70, "critical": 90, "severe": 90}
        df["anxiety_score"] = df["anxiety_level"].astype(str).str.lower().map(mapping)
    if "stress_level" not in df.columns and "stress_score" in df.columns:
        df["stress_level"] = df["stress_score"].apply(score_to_level)
    if "anxiety_level" not in df.columns and "anxiety_score" in df.columns:
        df["anxiety_level"] = df["anxiety_score"].apply(score_to_level)
    return df

def download_with_kagglehub(dataset_slug: str) -> Path:
    try:
        import kagglehub
    except ImportError as exc:
        raise RuntimeError(
            "kagglehub is not installed. Run: pip install kagglehub\n"
            "Then retry training with --kaggle-dataset."
        ) from exc
    path = Path(kagglehub.dataset_download(dataset_slug))
    print(f"Downloaded Kaggle dataset to: {path}")
    return path

def find_csv(dataset_path: Path, preferred_csv: str | None = None) -> Path:
    dataset_path = Path(dataset_path)
    if dataset_path.is_file() and dataset_path.suffix.lower() == ".csv":
        return dataset_path
    csvs = sorted(dataset_path.rglob("*.csv"))
    if not csvs:
        raise FileNotFoundError(f"No CSV files found under {dataset_path}")
    if preferred_csv:
        for csv in csvs:
            if csv.name.lower() == preferred_csv.lower():
                return csv
    # Use the largest CSV as default because Kaggle datasets may include metadata/example files.
    return max(csvs, key=lambda p: p.stat().st_size)

def load_dataset(args) -> Tuple[pd.DataFrame, str]:
    if args.data:
        csv_path = find_csv(Path(args.data), args.csv_name)
    else:
        dataset_path = download_with_kagglehub(args.kaggle_dataset)
        csv_path = find_csv(dataset_path, args.csv_name)
    print(f"Using CSV: {csv_path}")
    df = pd.read_csv(csv_path)
    return df, str(csv_path)

def build_preprocessor(X: pd.DataFrame, feature_cols: List[str]) -> ColumnTransformer:
    cat_cols = [c for c in feature_cols if X[c].dtype == "object" or str(X[c].dtype).startswith("category") or str(X[c].dtype) == "bool"]
    num_cols = [c for c in feature_cols if c not in cat_cols]
    return ColumnTransformer([
        ("num", Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]), num_cols),
        ("cat", Pipeline([
            ("imp", SimpleImputer(strategy="most_frequent")),
            ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=3)),
        ]), cat_cols),
    ])

def clean_targets(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for t in TARGETS_REG:
        df[t] = pd.to_numeric(df[t], errors="coerce")
    for t in TARGETS_CLS:
        df[t] = df[t].astype(str).str.strip().str.lower().replace({"medium": "moderate", "nan": np.nan, "none": np.nan})
    df = df.dropna(subset=TARGETS_REG + TARGETS_CLS)
    return df

def main():
    ap = argparse.ArgumentParser(description="Train the Student Wellbeing AI model from CSV or KaggleHub.")
    ap.add_argument("--data", default=None, help="CSV file or folder containing a CSV. Optional if --kaggle-dataset is used.")
    ap.add_argument("--kaggle-dataset", default=KAGGLE_DATASET, help="Kaggle dataset slug used when --data is not supplied.")
    ap.add_argument("--csv-name", default=None, help="Optional exact CSV filename inside the Kaggle dataset folder.")
    ap.add_argument("--out", default="artifacts/wellbeing_model.joblib")
    ap.add_argument("--metrics-out", default="artifacts/metrics.json")
    ap.add_argument("--test-size", type=float, default=0.2)
    ap.add_argument("--n-jobs", type=int, default=1, help="Parallel workers for tree models. Use 1 on Windows/restricted systems; use 4 or 8 on stronger machines.")
    args = ap.parse_args()

    raw_df, source = load_dataset(args)
    df = normalize_dataframe(raw_df)
    df = maybe_build_missing_targets(df)

    missing = [c for c in TARGETS_REG + TARGETS_CLS if c not in df.columns]
    if missing:
        raise ValueError(
            f"Missing target columns after normalization: {missing}.\n"
            f"Available columns: {list(df.columns)}\n"
            "Expected score/level columns such as stress_score, anxiety_score, stress_level, anxiety_level."
        )

    df = clean_targets(df)
    if len(df) < 50:
        raise ValueError(f"Only {len(df)} usable rows after cleaning. Check dataset target columns and missing values.")

    drop_cols = set(TARGETS_REG + TARGETS_CLS)
    # Remove ID-like fields and leakage columns that directly describe outcomes/rewards.
    leakage_patterns = ("student_id", "id", "name", "email", "phone", "risk", "target", "label")
    feature_cols = [c for c in df.columns if c not in drop_cols and not any(p == c or c.endswith("_" + p) for p in leakage_patterns)]
    # Prefer stable app features first, then retain additional Kaggle columns.
    feature_cols = [c for c in PREFERRED_FEATURES if c in feature_cols] + [c for c in feature_cols if c not in PREFERRED_FEATURES]

    X = df[feature_cols]
    yreg = df[TARGETS_REG]
    ycls = df[TARGETS_CLS]
    pre = build_preprocessor(X, feature_cols)

    stratify = ycls["stress_level"] if ycls["stress_level"].nunique() > 1 and ycls["stress_level"].value_counts().min() >= 2 else None
    X_train, X_test, yreg_train, yreg_test, ycls_train, ycls_test = train_test_split(
        X, yreg, ycls, test_size=args.test_size, random_state=42, stratify=stratify
    )

    reg_models = {}
    cls_models = {}
    metrics = {
        "source_csv": source,
        "rows_used": int(len(df)),
        "features_used": feature_cols,
        "targets": TARGETS_REG + TARGETS_CLS,
    }

    for target in TARGETS_REG:
        model = Pipeline([("pre", pre), ("model", VotingRegressor([
            ("rf", RandomForestRegressor(n_estimators=500, random_state=42, n_jobs=args.n_jobs, min_samples_leaf=2)),
            ("et", ExtraTreesRegressor(n_estimators=600, random_state=7, n_jobs=args.n_jobs, min_samples_leaf=2)),
            ("hgb", HistGradientBoostingRegressor(max_iter=250, learning_rate=0.045, l2_regularization=0.05, random_state=11)),
        ]))])
        model.fit(X_train, yreg_train[target])
        pred = model.predict(X_test)
        reg_models[target] = model
        metrics[target] = {
            "mae": float(mean_absolute_error(yreg_test[target], pred)),
            "r2": float(r2_score(yreg_test[target], pred)),
        }

    for target in TARGETS_CLS:
        model = Pipeline([("pre", pre), ("model", VotingClassifier([
            ("rf", RandomForestClassifier(n_estimators=500, random_state=42, n_jobs=args.n_jobs, class_weight="balanced_subsample")),
            ("et", ExtraTreesClassifier(n_estimators=600, random_state=7, n_jobs=args.n_jobs, class_weight="balanced")),
            ("hgb", HistGradientBoostingClassifier(max_iter=250, learning_rate=0.045, l2_regularization=0.05, random_state=11)),
        ], voting="soft"))])
        model.fit(X_train, ycls_train[target])
        pred = model.predict(X_test)
        cls_models[target] = model
        metrics[target] = {
            "accuracy": float(accuracy_score(ycls_test[target], pred)),
            "macro_f1": float(f1_score(ycls_test[target], pred, average="macro")),
        }

    bundle = WellbeingEnsemble(feature_cols, reg_models, cls_models, metadata=metrics)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out_path)

    metrics_path = Path(args.metrics_out)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print("\nSaved model:", out_path)
    print("Saved metrics:", metrics_path)
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()
