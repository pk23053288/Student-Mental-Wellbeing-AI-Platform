import os
import joblib
import pandas as pd
from . import model_bundle  # registers stable WellbeingEnsemble path for joblib
from .intervention import recommend_intervention

MODEL_PATH = os.getenv("MODEL_PATH", "artifacts/wellbeing_model.joblib")
_model = None

def load_model():
    global _model
    if _model is None and os.path.exists(MODEL_PATH):
        _model = joblib.load(MODEL_PATH)
    return _model

def _level(score: float) -> str:
    if score >= 80: return "critical"
    if score >= 60: return "high"
    if score >= 35: return "moderate"
    return "low"

def _risk(stress: float, anxiety: float, sleep: float, heart_rate: float) -> str:
    combined = 0.55 * stress + 0.45 * anxiety
    if sleep < 4.5: combined += 8
    if heart_rate > 105: combined += 6
    return _level(min(100, combined))

def rule_predict(payload: dict) -> dict:
    sleep_penalty = max(0, 7 - float(payload.get("sleep_hours", 7))) * 7
    exam = float(payload.get("exam_pressure", 0)) * 5.5
    assignments = float(payload.get("assignment_load", 0)) * 2.5
    screen = max(0, float(payload.get("screen_time", 0)) - 5) * 3.5
    activity_relief = min(12, float(payload.get("physical_activity", 0)) / 10)
    attendance_relief = max(0, float(payload.get("attendance", 80)) - 75) * 0.12
    hr_penalty = max(0, float(payload.get("heart_rate", 75)) - 85) * 0.45
    mood = str(payload.get("mood_state", "neutral")).lower()
    emotion = str(payload.get("facial_emotion", "neutral")).lower()
    mood_penalty = 0
    for key, val in {"sad": 15, "angry": 12, "fear": 14, "anxious": 16, "tired": 8, "neutral": 3, "happy": -8}.items():
        if key in mood or key in emotion:
            mood_penalty += val
    stress = min(100, max(0, 20 + sleep_penalty + exam + assignments + screen + hr_penalty + mood_penalty - activity_relief - attendance_relief))
    anxiety = min(100, max(0, 18 + sleep_penalty * 0.8 + exam * 1.1 + screen * 0.8 + hr_penalty * 1.3 + mood_penalty - activity_relief * 0.8))
    risk = _risk(stress, anxiety, float(payload.get("sleep_hours", 7)), float(payload.get("heart_rate", 75)))
    return {
        "stress_score_pred": round(stress, 2),
        "anxiety_score_pred": round(anxiety, 2),
        "stress_level_pred": _level(stress),
        "anxiety_level_pred": _level(anxiety),
        "risk_tier": risk,
        "recommended_intervention": recommend_intervention(risk, payload.get("mood_state", "neutral"), payload.get("previous_intervention", "none")),
    }

def predict(payload: dict) -> dict:
    model = load_model()
    if model is None:
        return rule_predict(payload)
    df = pd.DataFrame([payload])
    result = model.predict(df)
    stress = float(result["stress_score_pred"][0])
    anxiety = float(result["anxiety_score_pred"][0])
    stress_level = str(result["stress_level_pred"][0])
    anxiety_level = str(result["anxiety_level_pred"][0])
    risk = _risk(stress, anxiety, float(payload.get("sleep_hours", 7)), float(payload.get("heart_rate", 75)))
    return {
        "stress_score_pred": round(stress, 2),
        "anxiety_score_pred": round(anxiety, 2),
        "stress_level_pred": stress_level,
        "anxiety_level_pred": anxiety_level,
        "risk_tier": risk,
        "recommended_intervention": recommend_intervention(risk, payload.get("mood_state", "neutral"), payload.get("previous_intervention", "none")),
    }
