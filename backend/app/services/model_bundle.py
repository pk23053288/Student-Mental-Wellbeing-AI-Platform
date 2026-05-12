"""Stable model bundle classes/helpers for joblib serialization.

Do not define custom model classes inside train_model.py when saving with joblib.
If a class is saved from a script executed as __main__, loading can fail from FastAPI
or demo_seed with errors such as: Can't get attribute 'WellbeingEnsemble'.
"""
from __future__ import annotations

import re
from typing import Dict, List

import numpy as np
import pandas as pd

ALIASES = {
    "student_age": "age",
    "year": "academic_year",
    "academic_level": "academic_year",
    "academic_year_level": "academic_year",
    "branch": "department",
    "course": "department",
    "program": "department",
    "attendance_percentage": "attendance",
    "attendance_rate": "attendance",
    "daily_study_hours": "study_hours",
    "study_time": "study_hours",
    "assignment_pressure": "assignment_load",
    "assignments": "assignment_load",
    "exam_stress": "exam_pressure",
    "sleep_duration": "sleep_hours",
    "sleep_quality_hours": "sleep_hours",
    "mobile_screen_time": "screen_time",
    "screen_time_hours": "screen_time",
    "caffeine_cups": "caffeine_intake",
    "physical_activity_minutes": "physical_activity",
    "exercise_minutes": "physical_activity",
    "emotion": "facial_emotion",
    "facial_expression": "facial_emotion",
    "current_mood": "mood_state",
    "mood": "mood_state",
    "pulse_rate": "heart_rate",
    "hr": "heart_rate",
    "intervention": "previous_intervention",
    "intervention_type": "previous_intervention",
    "student_stress_score": "stress_score",
    "stress": "stress_score",
    "anxiety": "anxiety_score",
    "student_anxiety_score": "anxiety_score",
    "stress_category": "stress_level",
    "anxiety_category": "anxiety_level",
}


def norm_col(c: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_")


def normalize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [norm_col(c) for c in df.columns]
    df = df.rename(columns={c: ALIASES.get(c, c) for c in df.columns})
    return df.loc[:, ~df.columns.duplicated()]


class WellbeingEnsemble:
    """Multi-output model wrapper with a stable import path for joblib."""

    def __init__(
        self,
        feature_cols: List[str],
        reg_models: Dict[str, object],
        cls_models: Dict[str, object],
        metadata: Dict[str, object] | None = None,
    ):
        self.feature_cols = feature_cols
        self.reg_models = reg_models
        self.cls_models = cls_models
        self.metadata = metadata or {}

    def predict(self, df: pd.DataFrame) -> dict:
        x = normalize_dataframe(df)
        for c in self.feature_cols:
            if c not in x.columns:
                x[c] = np.nan
        x = x[self.feature_cols]
        return {
            "stress_score_pred": self.reg_models["stress_score"].predict(x),
            "anxiety_score_pred": self.reg_models["anxiety_score"].predict(x),
            "stress_level_pred": self.cls_models["stress_level"].predict(x),
            "anxiety_level_pred": self.cls_models["anxiety_level"].predict(x),
        }
