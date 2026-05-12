from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from statistics import mean
from typing import Any

from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from ..models import DailyCheckIn, Student

NEGATIVE_MOODS = {"sad", "anxious", "angry", "tired", "fear"}


def _level(score: float) -> str:
    if score >= 80: return "critical"
    if score >= 60: return "high"
    if score >= 35: return "moderate"
    return "low"


def get_history(db: Session, student_id: int, days: int = 90) -> list[DailyCheckIn]:
    rows = db.execute(
        select(DailyCheckIn)
        .where(DailyCheckIn.student_id == student_id)
        .order_by(desc(DailyCheckIn.checkin_date), desc(DailyCheckIn.id))
        .limit(days)
    ).scalars().all()
    return list(reversed(rows))


def latest_checkin(db: Session, student_id: int) -> DailyCheckIn | None:
    return db.execute(
        select(DailyCheckIn)
        .where(DailyCheckIn.student_id == student_id)
        .order_by(desc(DailyCheckIn.checkin_date), desc(DailyCheckIn.id))
        .limit(1)
    ).scalars().first()


def student_baseline(db: Session, student_id: int) -> dict[str, Any]:
    rows = get_history(db, student_id, 30)
    if not rows:
        return {"status": "missing", "message": "No check-ins yet."}
    def avg(field: str):
        vals = [float(getattr(r, field)) for r in rows if getattr(r, field) is not None]
        return round(mean(vals), 2) if vals else None
    latest = rows[-1]
    baseline = {
        "days_used": len(rows),
        "avg_sleep_hours": avg("sleep_hours"),
        "avg_heart_rate": avg("heart_rate"),
        "avg_screen_time": avg("screen_time"),
        "avg_stress": avg("stress_score_pred"),
        "avg_anxiety": avg("anxiety_score_pred"),
        "latest_sleep_deviation": round(float(latest.sleep_hours) - avg("sleep_hours"), 2) if avg("sleep_hours") is not None else None,
        "latest_hr_deviation": round(float(latest.heart_rate) - avg("heart_rate"), 2) if avg("heart_rate") is not None else None,
        "latest_screen_time_deviation": round(float(latest.screen_time) - avg("screen_time"), 2) if avg("screen_time") is not None else None,
    }
    return baseline


def explain_latest(db: Session, student_id: int) -> dict[str, Any]:
    row = latest_checkin(db, student_id)
    if not row:
        return {"status": "missing", "factors": [], "summary": "No check-in available yet."}
    factors: list[dict[str, Any]] = []
    def add(name, value, impact, reason):
        factors.append({"factor": name, "value": value, "impact": impact, "reason": reason})
    if row.sleep_hours < 5:
        add("Low sleep", row.sleep_hours, "high", "Sleep below 5 hours strongly increases stress and anxiety risk.")
    elif row.sleep_hours < 6.5:
        add("Reduced sleep", row.sleep_hours, "medium", "Sleep is below a healthy student baseline.")
    if row.exam_pressure >= 8:
        add("Exam pressure", row.exam_pressure, "high", "High exam pressure is one of the strongest academic stress signals.")
    elif row.exam_pressure >= 6:
        add("Exam pressure", row.exam_pressure, "medium", "Exam pressure is elevated and should be monitored.")
    if row.assignment_load >= 7:
        add("Assignment load", row.assignment_load, "medium", "Large workload can compound stress, especially near exams.")
    if row.screen_time >= 9:
        add("High screen time", row.screen_time, "medium", "High screen time may affect sleep quality and emotional regulation.")
    if row.physical_activity < 20:
        add("Low activity", row.physical_activity, "medium", "Low physical activity removes a protective wellbeing factor.")
    if row.heart_rate >= 100:
        add("Elevated heart rate", row.heart_rate, "medium", "Elevated heart rate can indicate physiological strain.")
    if (row.mood_state or "").lower() in NEGATIVE_MOODS or (row.facial_emotion or "").lower() in NEGATIVE_MOODS:
        add("Negative emotional signal", f"{row.mood_state}/{row.facial_emotion}", "high", "Mood and facial emotion show elevated emotional distress.")
    if not factors:
        add("Stable pattern", "normal", "low", "No strong risk drivers were detected today.")
    return {
        "status": "ok",
        "risk_tier": row.risk_tier,
        "stress_score": row.stress_score_pred,
        "anxiety_score": row.anxiety_score_pred,
        "factors": factors[:6],
        "summary": make_student_summary(db, student_id).get("summary", ""),
    }


def risk_escalation(db: Session, student_id: int) -> dict[str, Any]:
    rows = get_history(db, student_id, 10)
    if len(rows) < 3:
        return {"probability": 0.25, "level": "unknown", "reason": "Not enough trend history."}
    last3 = rows[-3:]
    stress_slope = float(last3[-1].stress_score_pred) - float(last3[0].stress_score_pred)
    anxiety_slope = float(last3[-1].anxiety_score_pred) - float(last3[0].anxiety_score_pred)
    low_sleep_days = sum(1 for r in rows[-7:] if r.sleep_hours < 5.5)
    high_exam = max(r.exam_pressure for r in rows[-5:]) >= 8
    score = 0.25 + max(0, stress_slope) / 100 + max(0, anxiety_slope) / 100 + low_sleep_days * 0.06 + (0.15 if high_exam else 0)
    score = max(0.05, min(0.95, score))
    return {"probability": round(score, 2), "level": _level(score * 100), "reason": "Based on 3-day score slope, low-sleep frequency, and current exam pressure."}


def anomaly_score(db: Session, student_id: int) -> dict[str, Any]:
    base = student_baseline(db, student_id)
    row = latest_checkin(db, student_id)
    if not row or base.get("status") == "missing" or base.get("days_used", 0) < 5:
        return {"is_anomaly": False, "score": 0, "signals": ["Not enough baseline data."]}
    signals = []
    score = 0
    if base.get("latest_sleep_deviation") is not None and base["latest_sleep_deviation"] <= -1.5:
        score += 35; signals.append("Sleep dropped significantly below personal baseline.")
    if base.get("latest_hr_deviation") is not None and base["latest_hr_deviation"] >= 12:
        score += 25; signals.append("Heart rate is unusually high for this student.")
    if base.get("latest_screen_time_deviation") is not None and base["latest_screen_time_deviation"] >= 2:
        score += 20; signals.append("Screen time is unusually high compared with baseline.")
    if row.risk_tier in {"high", "critical"}:
        score += 20; signals.append("Latest model risk is elevated.")
    return {"is_anomaly": score >= 45, "score": min(100, score), "signals": signals or ["No unusual deviation detected."]}


def recommend_actions(db: Session, student_id: int) -> dict[str, Any]:
    row = latest_checkin(db, student_id)
    if not row:
        return {"recommended": "Submit a daily check-in", "actions": ["Ask the student to complete today's wellbeing check-in."]}
    actions = []
    if row.risk_tier in {"critical", "high"}:
        actions.append("Schedule a teacher or mentor check-in within 24 hours.")
    if row.risk_tier == "critical":
        actions.append("Escalate to counsellor according to institution safeguarding policy.")
    if row.sleep_hours < 6:
        actions.append("Create a sleep recovery plan and reduce late-night screen exposure.")
    if row.exam_pressure >= 7:
        actions.append("Help the student break exam preparation into a manageable study plan.")
    if row.physical_activity < 25:
        actions.append("Suggest 20-30 minutes of light physical activity.")
    if row.screen_time >= 8:
        actions.append("Recommend a screen-time wind-down period before sleep.")
    if not actions:
        actions.append("Continue routine monitoring and positive reinforcement.")
    return {"recommended": row.recommended_intervention, "actions": actions[:5]}


def make_student_summary(db: Session, student_id: int) -> dict[str, Any]:
    student = db.get(Student, student_id)
    rows = get_history(db, student_id, 7)
    if not rows:
        return {"summary": "No recent data is available.", "parent_message": "No wellbeing check-in has been submitted yet."}
    avg_stress = round(mean([r.stress_score_pred for r in rows]), 1)
    avg_anxiety = round(mean([r.anxiety_score_pred for r in rows]), 1)
    latest = rows[-1]
    sleep_avg = round(mean([r.sleep_hours for r in rows]), 1)
    mood_counts = Counter([r.mood_state for r in rows])
    dominant_mood = mood_counts.most_common(1)[0][0]
    trend = "stable"
    if len(rows) >= 3:
        if rows[-1].stress_score_pred - rows[0].stress_score_pred > 8 or rows[-1].anxiety_score_pred - rows[0].anxiety_score_pred > 8:
            trend = "worsening"
        elif rows[0].stress_score_pred - rows[-1].stress_score_pred > 8 or rows[0].anxiety_score_pred - rows[-1].anxiety_score_pred > 8:
            trend = "improving"
    summary = f"{student.name if student else 'The student'} has a {latest.risk_tier} current risk tier. Over the last {len(rows)} days, average stress was {avg_stress}, average anxiety was {avg_anxiety}, average sleep was {sleep_avg} hours, and the dominant mood was {dominant_mood}. The short-term trend appears {trend}."
    parent = f"Today, {student.name if student else 'your child'} appears to be at {latest.risk_tier} wellbeing risk. A helpful next step is: {recommend_actions(db, student_id)['actions'][0]}"
    return {"summary": summary, "parent_message": parent, "trend": trend, "avg_stress": avg_stress, "avg_anxiety": avg_anxiety, "avg_sleep": sleep_avg}


def build_alerts(db: Session, student_ids: list[int]) -> list[dict[str, Any]]:
    alerts = []
    for sid in student_ids:
        stu = db.get(Student, sid)
        row = latest_checkin(db, sid)
        if not row:
            alerts.append({"student_id": sid, "student_name": stu.name if stu else "Unknown", "severity": "missing", "title": "No check-in submitted", "reason": "No latest wellbeing record found."})
            continue
        if row.risk_tier in {"high", "critical"}:
            alerts.append({"student_id": sid, "student_name": stu.name, "severity": row.risk_tier, "title": f"{row.risk_tier.title()} wellbeing risk", "reason": f"Stress {row.stress_score_pred:.1f}, anxiety {row.anxiety_score_pred:.1f}."})
        esc = risk_escalation(db, sid)
        if esc["probability"] >= 0.65:
            alerts.append({"student_id": sid, "student_name": stu.name, "severity": "high", "title": "Risk escalation likely", "reason": f"Estimated escalation probability {int(esc['probability']*100)}%."})
        anom = anomaly_score(db, sid)
        if anom["is_anomaly"]:
            alerts.append({"student_id": sid, "student_name": stu.name, "severity": "moderate", "title": "Unusual baseline deviation", "reason": "; ".join(anom["signals"][:2])})
    order = {"critical": 0, "high": 1, "moderate": 2, "missing": 3, "low": 4}
    return sorted(alerts, key=lambda x: order.get(x["severity"], 9))[:50]


def cohort_analytics(db: Session, student_ids: list[int]) -> dict[str, Any]:
    latest = [(db.get(Student, sid), latest_checkin(db, sid)) for sid in student_ids]
    latest = [(s,r) for s,r in latest if s is not None]
    risk_counts = Counter([(r.risk_tier if r else "missing") for _,r in latest])
    dept = defaultdict(lambda: {"students": 0, "avg_stress": [], "avg_anxiety": [], "high_risk": 0})
    for s,r in latest:
        d = dept[s.department]
        d["students"] += 1
        if r:
            d["avg_stress"].append(r.stress_score_pred)
            d["avg_anxiety"].append(r.anxiety_score_pred)
            if r.risk_tier in {"high", "critical"}: d["high_risk"] += 1
    dept_out = []
    for k,v in dept.items():
        dept_out.append({"department": k, "students": v["students"], "avg_stress": round(mean(v["avg_stress"]),1) if v["avg_stress"] else 0, "avg_anxiety": round(mean(v["avg_anxiety"]),1) if v["avg_anxiety"] else 0, "high_risk": v["high_risk"]})
    return {"risk_counts": dict(risk_counts), "departments": dept_out, "students_monitored": len(student_ids), "alerts": build_alerts(db, student_ids)[:10]}
