"""
Generate a realistic real-case test environment for MindBridge AI.

This seed is designed for deep testing of role based access, student trends,
teacher review workflows, parent visibility, counsellor cases, RAG chatbot context,
alerts, audit logs, and predictive model outputs.

Run from backend folder:
    python -m app.real_case_seed --reset --days 75
"""
from __future__ import annotations

import argparse
import json
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

from sqlalchemy import delete, select

from .auth import hash_password
from .db import Base, SessionLocal, engine
from .models import (
    AuditLog,
    ChatMessage,
    ChatSession,
    DailyCheckIn,
    ParentStudent,
    Student,
    TeacherStudent,
    User,
    WellbeingCase,
)
from .services.ml_service import predict

PASSWORD = "demo123"

TEACHERS = [
    ("teacher.cse@example.com", "Dr. Meera Sharma", "CSE"),
    ("teacher.ece@example.com", "Prof. Arjun Menon", "ECE"),
    ("teacher.mba@example.com", "Dr. Kavita Rao", "MBA"),
    ("teacher.design@example.com", "Prof. Radhika Sen", "Design"),
]

COUNSELLORS = [
    ("counsellor@example.com", "Dr. Nisha Counsellor"),
    ("counsellor.second@example.com", "Dr. Farhan Counsellor"),
]

SCENARIOS = [
    {"name": "Aarav Mehta", "department": "CSE", "year": "2nd", "gender": "male", "scenario": "exam_burnout_rising", "summary": "High workload and exam pressure rise sharply in the final two weeks.", "expected": "teacher alert, high risk, counsellor follow up"},
    {"name": "Ananya Singh", "department": "CSE", "year": "2nd", "gender": "female", "scenario": "recovery_after_support", "summary": "Starts high risk, improves after teacher check in and sleep intervention.", "expected": "visible improvement trend"},
    {"name": "Rohan Verma", "department": "CSE", "year": "3rd", "gender": "male", "scenario": "stable_low_risk", "summary": "Healthy routine and consistent attendance.", "expected": "low risk baseline"},
    {"name": "Isha Nair", "department": "CSE", "year": "1st", "gender": "female", "scenario": "sleep_crash", "summary": "Sleep falls below healthy range and anxiety rises.", "expected": "sleep related explanation"},
    {"name": "Kabir Khan", "department": "CSE", "year": "4th", "gender": "male", "scenario": "missing_checkins", "summary": "Several missing days simulate non submission and follow up need.", "expected": "timeline gaps and teacher review"},
    {"name": "Priya Reddy", "department": "CSE", "year": "3rd", "gender": "female", "scenario": "sudden_panic_spike", "summary": "Mostly moderate but one week shows acute anxiety spike.", "expected": "anomaly signal and alert"},
    {"name": "Vivaan Joshi", "department": "ECE", "year": "2nd", "gender": "male", "scenario": "screen_time_overload", "summary": "High late screen time, caffeine and low activity.", "expected": "screen time and lifestyle recommendations"},
    {"name": "Mehak Gupta", "department": "ECE", "year": "1st", "gender": "female", "scenario": "social_isolation", "summary": "Mood becomes sad, attendance drops and support response stays weak.", "expected": "teacher parent support suggestion"},
    {"name": "Aditya Das", "department": "ECE", "year": "3rd", "gender": "male", "scenario": "stable_low_risk", "summary": "Low risk technical student with good recovery.", "expected": "low risk"},
    {"name": "Sara Thomas", "department": "ECE", "year": "4th", "gender": "female", "scenario": "hidden_high_achiever", "summary": "High attendance and study time hide poor sleep and high pressure.", "expected": "model should still detect high stress"},
    {"name": "Nikhil Bansal", "department": "ECE", "year": "2nd", "gender": "male", "scenario": "intervention_not_working", "summary": "Multiple interventions show low response scores.", "expected": "case escalation"},
    {"name": "Aditi Kulkarni", "department": "ECE", "year": "1st", "gender": "female", "scenario": "moderate_steady", "summary": "Moderate risk remains stable without critical spikes.", "expected": "monitor only"},
    {"name": "Yash Patil", "department": "MBA", "year": "2nd", "gender": "male", "scenario": "assignment_overload", "summary": "Assignment load rises before presentations.", "expected": "academic workload plan"},
    {"name": "Neha Iyer", "department": "MBA", "year": "1st", "gender": "female", "scenario": "parent_support_improves", "summary": "Parent support and routine changes improve risk.", "expected": "parent dashboard improvement"},
    {"name": "Reyansh Jain", "department": "MBA", "year": "3rd", "gender": "male", "scenario": "attendance_decline", "summary": "Attendance declines and anxiety increases gradually.", "expected": "teacher warning"},
    {"name": "Tara Bose", "department": "MBA", "year": "4th", "gender": "female", "scenario": "critical_week", "summary": "Critical week close to placement interview cycle.", "expected": "critical alert and case"},
    {"name": "Dev Malhotra", "department": "MBA", "year": "2nd", "gender": "male", "scenario": "stable_low_risk", "summary": "Healthy low risk comparison case.", "expected": "low risk"},
    {"name": "Sneha Pillai", "department": "MBA", "year": "1st", "gender": "female", "scenario": "mood_instability", "summary": "Mood changes frequently across weeks.", "expected": "instability explanation"},
    {"name": "Kunal Shah", "department": "Design", "year": "2nd", "gender": "male", "scenario": "creative_deadline_pressure", "summary": "Project deadline pressure and late work pattern.", "expected": "deadline support plan"},
    {"name": "Mira Chatterjee", "department": "Design", "year": "3rd", "gender": "female", "scenario": "recovery_after_support", "summary": "Improves after peer support and counsellor check in.", "expected": "positive intervention response"},
    {"name": "Aryan Kapoor", "department": "Design", "year": "1st", "gender": "male", "scenario": "moderate_steady", "summary": "Moderate risk with consistent mild anxiety.", "expected": "monitor"},
    {"name": "Diya Menon", "department": "Design", "year": "4th", "gender": "female", "scenario": "exam_burnout_rising", "summary": "Final year project and exams create rising risk.", "expected": "teacher and counsellor review"},
    {"name": "Harsh Agarwal", "department": "Design", "year": "2nd", "gender": "male", "scenario": "sleep_crash", "summary": "Sleep deficit dominates risk.", "expected": "sleep recommendation"},
    {"name": "Riya Sinha", "department": "Design", "year": "3rd", "gender": "female", "scenario": "stable_low_risk", "summary": "Stable comparison case.", "expected": "low risk"},
]

INTERVENTIONS = ["none", "breathing_exercise", "sleep_hygiene", "study_plan", "teacher_checkin", "parent_checkin", "counsellor_checkin", "peer_support"]


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def reset_database(db) -> None:
    for table in [ChatMessage, ChatSession, AuditLog, WellbeingCase, DailyCheckIn, TeacherStudent, ParentStudent, Student, User]:
        db.execute(delete(table))
    db.commit()


def upsert_user(db, email: str, name: str, role: str, password: str = PASSWORD) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user:
        user.name = name
        user.role = role
        user.password_hash = hash_password(password)
    else:
        user = User(email=email, name=name, role=role, password_hash=hash_password(password))
        db.add(user)
    db.commit()
    db.refresh(user)
    return user


def link_teacher(db, teacher_id: int, student_id: int) -> None:
    if not db.execute(select(TeacherStudent).where(TeacherStudent.teacher_user_id == teacher_id, TeacherStudent.student_id == student_id)).first():
        db.add(TeacherStudent(teacher_user_id=teacher_id, student_id=student_id))


def link_parent(db, parent_id: int, student_id: int) -> None:
    if not db.execute(select(ParentStudent).where(ParentStudent.parent_user_id == parent_id, ParentStudent.student_id == student_id)).first():
        db.add(ParentStudent(parent_user_id=parent_id, student_id=student_id, relation="parent"))


def scenario_intensity(kind: str, i: int, days: int) -> float:
    t = i / max(1, days - 1)
    if kind == "exam_burnout_rising": return clamp(0.20 + 0.85 * t + (0.25 if i > days - 15 else 0), 0, 1)
    if kind == "recovery_after_support": return clamp(0.90 - 0.75 * t, 0, 1)
    if kind == "stable_low_risk": return clamp(0.18 + 0.05 * math.sin(i / 7), 0, 1)
    if kind == "sleep_crash": return clamp(0.25 + 0.65 * max(0, t - 0.35) / 0.65, 0, 1)
    if kind == "missing_checkins": return clamp(0.40 + 0.20 * math.sin(i / 5), 0, 1)
    if kind == "sudden_panic_spike": return 0.92 if days - 24 <= i <= days - 17 else clamp(0.35 + 0.10 * math.sin(i / 6), 0, 1)
    if kind == "screen_time_overload": return clamp(0.35 + 0.45 * t, 0, 1)
    if kind == "social_isolation": return clamp(0.30 + 0.55 * t, 0, 1)
    if kind == "hidden_high_achiever": return clamp(0.50 + 0.35 * t, 0, 1)
    if kind == "intervention_not_working": return clamp(0.70 + 0.20 * math.sin(i / 4), 0, 1)
    if kind == "moderate_steady": return clamp(0.42 + 0.08 * math.sin(i / 8), 0, 1)
    if kind == "assignment_overload": return clamp(0.35 + 0.50 * max(0, t - 0.2) / 0.8, 0, 1)
    if kind == "parent_support_improves": return clamp(0.75 - 0.50 * max(0, t - 0.25) / 0.75, 0, 1)
    if kind == "attendance_decline": return clamp(0.30 + 0.55 * t, 0, 1)
    if kind == "critical_week": return 0.98 if days - 14 <= i <= days - 7 else clamp(0.55 + 0.15 * math.sin(i / 5), 0, 1)
    if kind == "mood_instability": return clamp(0.45 + 0.25 * math.sin(i / 2), 0, 1)
    if kind == "creative_deadline_pressure": return clamp(0.30 + 0.60 * max(0, t - 0.4) / 0.6, 0, 1)
    return 0.45


def mood_from_intensity(x: float, kind: str) -> Tuple[str, str]:
    if kind == "mood_instability":
        return random.choice(["happy", "neutral", "sad", "fear", "angry"]), random.choice(["neutral", "tired", "sad", "anxious", "happy"])
    if x < 0.30: return random.choice(["happy", "neutral"]), random.choice(["happy", "neutral"])
    if x < 0.55: return random.choice(["neutral", "sad"]), random.choice(["neutral", "tired"])
    if x < 0.78: return random.choice(["sad", "fear", "neutral"]), random.choice(["tired", "anxious", "sad"])
    return random.choice(["fear", "sad", "angry"]), random.choice(["anxious", "sad", "tired"])


def maybe_skip(kind: str, i: int, days: int) -> bool:
    if kind == "missing_checkins" and (i % 9 in {2, 3} or days - 10 <= i <= days - 8):
        return True
    return False


def generate_values(student: Student, checkin_date: date, scenario: str, day_index: int, days: int) -> dict:
    x = scenario_intensity(scenario, day_index, days)
    week_cycle = math.sin(day_index / 4.0)
    exam_final = 1.5 if day_index > days - 16 else 0
    facial, mood = mood_from_intensity(x, scenario)

    attendance = 96 - 36 * x + random.uniform(-4, 4)
    if scenario == "hidden_high_achiever": attendance = 92 + random.uniform(-3, 3)
    if scenario == "attendance_decline": attendance = 96 - 48 * (day_index / days) + random.uniform(-5, 2)

    sleep = 8.1 - 4.5 * x + random.uniform(-0.35, 0.35)
    if scenario in {"sleep_crash", "creative_deadline_pressure"}: sleep -= 0.9
    if scenario in {"recovery_after_support", "parent_support_improves"} and day_index > days * 0.5: sleep += 0.8

    exam_pressure = 1.5 + 8.0 * x + exam_final + random.uniform(-0.6, 0.6)
    assignment = 1.5 + 7.5 * x + 0.8 * week_cycle + random.uniform(-0.4, 0.7)
    if scenario in {"assignment_overload", "creative_deadline_pressure"}: assignment += 1.2

    screen = 2.8 + 8.5 * x + random.uniform(-0.6, 0.8)
    if scenario == "screen_time_overload": screen += 1.8

    activity = 85 - 75 * x + random.uniform(-8, 8)
    caffeine = 0.4 + 5.2 * x + random.uniform(-0.4, 0.7)
    heart = 64 + 50 * x + random.uniform(-4, 5)
    study = 2.2 + 5.2 * x + random.uniform(-0.8, 1.2)
    if scenario == "hidden_high_achiever": study += 2.0

    if scenario in {"recovery_after_support", "parent_support_improves"} and day_index > days * 0.45:
        previous = random.choice(["teacher_checkin", "sleep_hygiene", "parent_checkin", "peer_support"])
        response = random.uniform(6, 9.5)
        reward = random.uniform(6, 9.5)
        final_state = random.choice(["improved", "improved", "stable"])
    elif scenario == "intervention_not_working":
        previous = random.choice(["breathing_exercise", "study_plan", "teacher_checkin"])
        response = random.uniform(1, 3.5)
        reward = random.uniform(0.5, 3.5)
        final_state = "needs_followup"
    elif x > 0.72:
        previous = random.choice(["none", "breathing_exercise", "study_plan"])
        response = random.uniform(1, 5)
        reward = random.uniform(1, 5)
        final_state = random.choice(["needs_followup", "stable"])
    else:
        previous = random.choice(INTERVENTIONS)
        response = random.uniform(4, 9)
        reward = random.uniform(4, 9)
        final_state = random.choice(["stable", "improved"])

    payload = {
        "student_id": student.id,
        "checkin_date": checkin_date,
        "age": student.age,
        "gender": student.gender,
        "academic_year": student.academic_year,
        "department": student.department,
        "attendance": round(clamp(attendance, 35, 100), 2),
        "study_hours": round(clamp(study, 0, 12), 2),
        "assignment_load": round(clamp(assignment, 0, 10), 2),
        "exam_pressure": round(clamp(exam_pressure, 0, 10), 2),
        "sleep_hours": round(clamp(sleep, 2.2, 9.5), 2),
        "screen_time": round(clamp(screen, 1, 15), 2),
        "caffeine_intake": round(clamp(caffeine, 0, 8), 2),
        "physical_activity": round(clamp(activity, 0, 120), 2),
        "facial_emotion": facial,
        "mood_state": mood,
        "heart_rate": round(clamp(heart, 55, 132), 2),
        "previous_intervention": previous,
        "response_score": round(response, 2),
        "reward_score": round(reward, 2),
        "final_state": final_state,
    }
    pred = predict(payload)
    for k in ["age", "gender", "academic_year", "department"]:
        payload.pop(k, None)
    return payload | pred


def add_chat_seed(db, user: User, student: Student, role: str, scenario: str) -> None:
    title = "Student support chat" if role == "student" else "Teacher improvement planning"
    session = ChatSession(student_id=student.id, user_id=user.id, title=title, created_at=datetime.utcnow(), updated_at=datetime.utcnow())
    db.add(session)
    db.commit()
    db.refresh(session)
    if role == "student":
        messages = [
            ("user", "Why did the platform mark my wellbeing risk as high this week"),
            ("assistant", "The prediction appears influenced by sleep, exam pressure, mood and workload. This is only a predictive signal and should be discussed with a responsible adult if the concern continues."),
            ("user", "What can I do tonight before my exam"),
            ("assistant", "Use a short study plan, reduce screen time before sleep, take a calm breathing break and ask for help if you feel overwhelmed."),
        ]
    else:
        messages = [
            ("user", "Suggest a support plan for this student based on recent high risk signals"),
            ("assistant", "Review sleep, workload, attendance and mood trend. Start with a private check in, reduce avoidable deadline pressure, involve parent only with care and escalate to counsellor if risk remains high."),
        ]
    for role_name, content in messages:
        db.add(ChatMessage(session_id=session.id, role=role_name, content=content))
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a real-case test environment for MindBridge AI")
    parser.add_argument("--reset", action="store_true", help="Clear the database before seeding")
    parser.add_argument("--days", type=int, default=75, help="Number of historical days to generate")
    parser.add_argument("--seed", type=int, default=2026, help="Random seed")
    args = parser.parse_args()

    random.seed(args.seed)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if args.reset:
            reset_database(db)

        admin = upsert_user(db, "admin@example.com", "MindBridge Admin", "admin", "admin123")
        counsellors = [upsert_user(db, email, name, "counsellor", PASSWORD) for email, name in COUNSELLORS]
        teacher_by_department = {dept: upsert_user(db, email, name, "teacher", PASSWORD) for email, name, dept in TEACHERS}

        start_date = date.today() - timedelta(days=args.days - 1)
        manifest = {
            "scenario_set": "MindBridge AI real case deep testing set",
            "days": args.days,
            "usage": "Run python -m app.real_case_seed --reset --days 75, then use the accounts and scenario names to test dashboards, access control, alerts, chatbot memory, cases and trend analytics.",
            "scenarios": [],
        }

        created_students: List[Tuple[Student, dict, User, User]] = []
        for idx, cfg in enumerate(SCENARIOS, start=1):
            dept = cfg["department"]
            roll_no = f"{dept}-REAL-{idx:03d}"
            student_email = f"real.student{idx:03d}@example.com"
            parent_email = f"real.parent{idx:03d}@example.com"
            student_user = upsert_user(db, student_email, cfg["name"], "student", PASSWORD)
            parent_user = upsert_user(db, parent_email, f"Parent of {cfg['name'].split()[0]}", "parent", PASSWORD)
            student = db.execute(select(Student).where(Student.roll_no == roll_no)).scalar_one_or_none()
            if not student:
                student = Student(
                    user_id=student_user.id,
                    roll_no=roll_no,
                    name=cfg["name"],
                    age=random.randint(18, 23),
                    gender=cfg["gender"],
                    academic_year=cfg["year"],
                    department=dept,
                )
                db.add(student)
                db.commit()
                db.refresh(student)
            link_teacher(db, teacher_by_department[dept].id, student.id)
            link_parent(db, parent_user.id, student.id)
            created_students.append((student, cfg, student_user, parent_user))

        db.commit()

        for student, cfg, student_user, parent_user in created_students:
            for i in range(args.days):
                if maybe_skip(cfg["scenario"], i, args.days):
                    continue
                d = start_date + timedelta(days=i)
                values = generate_values(student, d, cfg["scenario"], i, args.days)
                existing = db.execute(select(DailyCheckIn).where(DailyCheckIn.student_id == student.id, DailyCheckIn.checkin_date == d)).scalar_one_or_none()
                if existing:
                    for key, value in values.items():
                        setattr(existing, key, value)
                else:
                    db.add(DailyCheckIn(**values))
            db.commit()

            latest = db.execute(select(DailyCheckIn).where(DailyCheckIn.student_id == student.id).order_by(DailyCheckIn.checkin_date.desc()).limit(1)).scalars().first()
            teacher = teacher_by_department[cfg["department"]]
            if latest and latest.risk_tier in {"high", "critical"}:
                db.add(WellbeingCase(
                    student_id=student.id,
                    opened_by_user_id=teacher.id,
                    assigned_to_user_id=random.choice(counsellors).id,
                    risk_level=latest.risk_tier,
                    status="open" if latest.risk_tier == "critical" else "monitoring",
                    title=f"Real case review for {student.name}",
                    notes=f"Scenario: {cfg['scenario']}. {cfg['summary']}",
                    intervention_plan="Teacher check in, parent communication where appropriate, sleep and workload review, counsellor escalation for sustained high risk.",
                    follow_up_date=date.today() + timedelta(days=3),
                ))
            add_chat_seed(db, student_user, student, "student", cfg["scenario"])
            if cfg["scenario"] in {"exam_burnout_rising", "critical_week", "intervention_not_working", "sudden_panic_spike"}:
                add_chat_seed(db, teacher, student, "teacher", cfg["scenario"])

            manifest["scenarios"].append({
                "student_name": student.name,
                "roll_no": student.roll_no,
                "department": student.department,
                "student_login": f"{student_user.email} / {PASSWORD}",
                "parent_login": f"{parent_user.email} / {PASSWORD}",
                "teacher_login": f"{teacher.email} / {PASSWORD}",
                "scenario": cfg["scenario"],
                "summary": cfg["summary"],
                "expected_testing_result": cfg["expected"],
                "latest_risk_tier": latest.risk_tier if latest else "missing",
                "latest_stress": latest.stress_score_pred if latest else None,
                "latest_anxiety": latest.anxiety_score_pred if latest else None,
            })

        db.add(AuditLog(viewer_user_id=admin.id, viewer_role="admin", student_id=None, action="real_case_seed", details=f"Created {len(created_students)} students for deep testing"))
        db.commit()

        out_dir = Path(__file__).resolve().parents[1] / "data" / "testing"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "real_case_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        print("MindBridge AI real case testing data ready")
        print(f"Students: {len(created_students)}")
        print(f"Days per scenario: {args.days}")
        print("Admin: admin@example.com / admin123")
        print("Teacher CSE: teacher.cse@example.com / demo123")
        print("Teacher ECE: teacher.ece@example.com / demo123")
        print("Teacher MBA: teacher.mba@example.com / demo123")
        print("Teacher Design: teacher.design@example.com / demo123")
        print("Counsellor: counsellor@example.com / demo123")
        print("Student example: real.student001@example.com / demo123")
        print("Parent example: real.parent001@example.com / demo123")
        print("Scenario manifest: backend/data/testing/real_case_manifest.json")
    finally:
        db.close()


if __name__ == "__main__":
    main()
