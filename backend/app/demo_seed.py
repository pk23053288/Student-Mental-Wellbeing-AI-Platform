"""
Create a realistic demo database for Student Wellbeing AI.

This script creates:
- Admin user
- Multiple teacher accounts
- Multiple parent accounts
- Multiple student accounts
- Teacher-to-student mappings
- Parent-to-child mappings
- 30+ days of daily wellbeing check-ins per student

Run from backend folder:
    python -m app.demo_seed --reset --days 30
"""
from __future__ import annotations

import argparse
import math
import random
from datetime import date, timedelta
from typing import Dict, List, Tuple

from sqlalchemy import delete, select

from .auth import hash_password
from .db import Base, SessionLocal, engine
from .models import DailyCheckIn, ParentStudent, Student, TeacherStudent, User, AuditLog, WellbeingCase, ChatSession, ChatMessage
from .services.ml_service import predict

PASSWORD = "demo123"

TEACHERS = [
    ("teacher.cse@example.com", "Dr. Meera Sharma", "CSE"),
    ("teacher.ece@example.com", "Prof. Arjun Menon", "ECE"),
    ("teacher.mba@example.com", "Dr. Kavita Rao", "MBA"),
]

STUDENT_NAMES = [
    "Aarav Mehta", "Ananya Singh", "Rohan Verma", "Isha Nair", "Kabir Khan",
    "Priya Reddy", "Vivaan Joshi", "Mehak Gupta", "Aditya Das", "Sara Thomas",
    "Nikhil Bansal", "Aditi Kulkarni", "Yash Patil", "Neha Iyer", "Reyansh Jain",
    "Tara Bose", "Dev Malhotra", "Sneha Pillai", "Kunal Shah", "Mira Chatterjee",
    "Aryan Kapoor", "Diya Menon", "Harsh Agarwal", "Riya Sinha", "Om Prakash",
    "Kiara Fernandes", "Manav Saxena", "Pooja Mishra", "Samar Roy", "Avni Desai",
]

DEPARTMENTS = ["CSE", "ECE", "MBA"]
YEARS = ["1st", "2nd", "3rd", "4th"]
GENDERS = ["male", "female"]
MOODS = ["happy", "neutral", "tired", "sad", "anxious"]
EMOTIONS = ["happy", "neutral", "sad", "fear", "angry"]
INTERVENTIONS = ["none", "breathing_exercise", "counselor_checkin", "study_plan", "sleep_hygiene", "peer_support"]
FINAL_STATES = ["improved", "stable", "needs_followup"]

RISK_PROFILES: Dict[str, Dict[str, Tuple[float, float]]] = {
    "low": {
        "attendance": (86, 99), "study_hours": (3.0, 7.0), "assignment_load": (1.0, 4.0),
        "exam_pressure": (1.0, 4.5), "sleep_hours": (6.7, 8.5), "screen_time": (2.0, 6.0),
        "caffeine_intake": (0, 2), "physical_activity": (35, 90), "heart_rate": (62, 84),
        "response_score": (6, 10), "reward_score": (6, 10),
    },
    "moderate": {
        "attendance": (72, 91), "study_hours": (2.0, 8.5), "assignment_load": (3.0, 7.0),
        "exam_pressure": (4.0, 7.5), "sleep_hours": (5.2, 7.2), "screen_time": (5.0, 9.0),
        "caffeine_intake": (1, 4), "physical_activity": (15, 55), "heart_rate": (78, 98),
        "response_score": (3, 7), "reward_score": (3, 7),
    },
    "high": {
        "attendance": (55, 82), "study_hours": (1.0, 10.0), "assignment_load": (6.0, 10.0),
        "exam_pressure": (7.0, 10.0), "sleep_hours": (3.5, 5.8), "screen_time": (8.0, 13.0),
        "caffeine_intake": (3, 7), "physical_activity": (0, 30), "heart_rate": (92, 118),
        "response_score": (0, 5), "reward_score": (0, 5),
    },
}


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def sample_range(profile: str, field: str) -> float:
    lo, hi = RISK_PROFILES[profile][field]
    return random.uniform(lo, hi)


def choose_mood(profile: str) -> tuple[str, str]:
    if profile == "low":
        moods = ["happy", "neutral", "neutral", "happy", "tired"]
        emotions = ["happy", "neutral", "neutral", "happy", "sad"]
    elif profile == "moderate":
        moods = ["neutral", "tired", "anxious", "sad", "neutral"]
        emotions = ["neutral", "sad", "fear", "neutral", "angry"]
    else:
        moods = ["anxious", "sad", "tired", "anxious", "sad"]
        emotions = ["fear", "sad", "angry", "fear", "neutral"]
    return random.choice(emotions), random.choice(moods)


def upsert_user(db, email: str, name: str, role: str, password: str = PASSWORD) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user:
        user.name = name
        user.role = role
        user.password_hash = hash_password(password)
        db.commit()
        db.refresh(user)
        return user
    user = User(email=email, name=name, role=role, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def link_teacher(db, teacher_id: int, student_id: int) -> None:
    exists = db.execute(
        select(TeacherStudent).where(
            TeacherStudent.teacher_user_id == teacher_id,
            TeacherStudent.student_id == student_id,
        )
    ).first()
    if not exists:
        db.add(TeacherStudent(teacher_user_id=teacher_id, student_id=student_id))


def link_parent(db, parent_id: int, student_id: int) -> None:
    exists = db.execute(
        select(ParentStudent).where(
            ParentStudent.parent_user_id == parent_id,
            ParentStudent.student_id == student_id,
        )
    ).first()
    if not exists:
        db.add(ParentStudent(parent_user_id=parent_id, student_id=student_id, relation="parent"))


def generate_checkin(student: Student, checkin_date: date, profile: str, day_index: int, total_days: int) -> dict:
    # Exam pressure rises near the last 7 days, creating visible trends in dashboard analytics.
    exam_wave = 1.5 * math.sin(day_index / 5.0)
    exam_boost = 1.8 if day_index > total_days - 8 else 0.0
    weekend_relief = -0.8 if checkin_date.weekday() >= 5 else 0.0
    facial_emotion, mood_state = choose_mood(profile)

    attendance = sample_range(profile, "attendance")
    sleep = sample_range(profile, "sleep_hours")
    activity = sample_range(profile, "physical_activity")

    # Give each check-in small natural noise while staying within realistic limits.
    payload = {
        "student_id": student.id,
        "checkin_date": checkin_date,
        "age": student.age,
        "gender": student.gender,
        "academic_year": student.academic_year,
        "department": student.department,
        "attendance": round(clamp(attendance + random.uniform(-3, 3), 45, 100), 2),
        "study_hours": round(clamp(sample_range(profile, "study_hours") + random.uniform(-0.5, 0.5), 0, 12), 2),
        "assignment_load": round(clamp(sample_range(profile, "assignment_load") + random.uniform(-0.7, 0.7), 0, 10), 2),
        "exam_pressure": round(clamp(sample_range(profile, "exam_pressure") + exam_wave + exam_boost + weekend_relief, 0, 10), 2),
        "sleep_hours": round(clamp(sleep + random.uniform(-0.4, 0.4), 2.5, 9.5), 2),
        "screen_time": round(clamp(sample_range(profile, "screen_time") + random.uniform(-0.7, 0.7), 0, 15), 2),
        "caffeine_intake": round(clamp(sample_range(profile, "caffeine_intake"), 0, 8), 2),
        "physical_activity": round(clamp(activity + random.uniform(-7, 7), 0, 120), 2),
        "facial_emotion": facial_emotion,
        "mood_state": mood_state,
        "heart_rate": round(clamp(sample_range(profile, "heart_rate") + random.uniform(-4, 4), 55, 130), 2),
        "previous_intervention": random.choice(INTERVENTIONS),
        "response_score": round(sample_range(profile, "response_score"), 2),
        "reward_score": round(sample_range(profile, "reward_score"), 2),
        "final_state": random.choice(FINAL_STATES),
    }
    pred = predict(payload)
    # DailyCheckIn does not store demographic fields; remove them after prediction.
    for key in ["age", "gender", "academic_year", "department"]:
        payload.pop(key, None)
    return payload | pred


def reset_demo_database(db) -> None:
    db.execute(delete(ChatMessage))
    db.execute(delete(ChatSession))
    db.execute(delete(AuditLog))
    db.execute(delete(WellbeingCase))
    db.execute(delete(DailyCheckIn))
    db.execute(delete(TeacherStudent))
    db.execute(delete(ParentStudent))
    db.execute(delete(Student))
    db.execute(delete(User))
    db.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate realistic demo data for Student Wellbeing AI")
    parser.add_argument("--reset", action="store_true", help="Delete existing demo database contents before creating new data")
    parser.add_argument("--days", type=int, default=30, help="Number of historical daily check-ins per student")
    parser.add_argument("--students", type=int, default=24, help="Number of demo students to create")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for repeatable dummy data")
    args = parser.parse_args()

    random.seed(args.seed)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if args.reset:
            reset_demo_database(db)

        admin = upsert_user(db, "admin@example.com", "System Admin", "admin", "admin123")
        counsellor = upsert_user(db, "counsellor@example.com", "Dr. Nisha Counsellor", "counsellor", PASSWORD)
        teachers = []
        for email, name, dept in TEACHERS:
            teachers.append((upsert_user(db, email, name, "teacher"), dept))

        students: List[Tuple[Student, str]] = []
        for idx, name in enumerate(STUDENT_NAMES[: args.students], start=1):
            dept = DEPARTMENTS[(idx - 1) % len(DEPARTMENTS)]
            year = YEARS[(idx - 1) % len(YEARS)]
            gender = GENDERS[(idx - 1) % len(GENDERS)]
            roll_no = f"{dept}-{idx:03d}"
            student_email = f"student{idx:03d}@example.com"
            parent_email = f"parent{idx:03d}@example.com"

            student_user = upsert_user(db, student_email, name, "student", PASSWORD)
            parent_user = upsert_user(db, parent_email, f"Parent of {name.split()[0]}", "parent", PASSWORD)

            student = db.execute(select(Student).where(Student.roll_no == roll_no)).scalar_one_or_none()
            if not student:
                student = Student(
                    user_id=student_user.id,
                    roll_no=roll_no,
                    name=name,
                    age=random.randint(18, 23),
                    gender=gender,
                    academic_year=year,
                    department=dept,
                )
                db.add(student)
                db.commit()
                db.refresh(student)
            else:
                student.user_id = student_user.id
                student.name = name
                student.department = dept
                db.commit()
                db.refresh(student)

            teacher = next(t for t, teacher_dept in teachers if teacher_dept == dept)
            link_teacher(db, teacher.id, student.id)
            link_parent(db, parent_user.id, student.id)

            # Mix profiles so every dashboard has low, moderate, and high-risk examples.
            profile = ["low", "moderate", "high", "moderate"][(idx - 1) % 4]
            students.append((student, profile))

        db.commit()

        start_date = date.today() - timedelta(days=args.days - 1)
        created = 0
        for student, profile in students:
            for day_idx in range(args.days):
                d = start_date + timedelta(days=day_idx)
                existing = db.execute(
                    select(DailyCheckIn).where(
                        DailyCheckIn.student_id == student.id,
                        DailyCheckIn.checkin_date == d,
                    )
                ).scalar_one_or_none()
                values = generate_checkin(student, d, profile, day_idx, args.days)
                if existing:
                    for key, value in values.items():
                        setattr(existing, key, value)
                else:
                    db.add(DailyCheckIn(**values))
                    created += 1
            db.commit()

        # Create a few realistic open cases for the counsellor workflow.
        for student, profile in students[: min(8, len(students))]:
            if profile == "high":
                exists = db.execute(select(WellbeingCase).where(WellbeingCase.student_id == student.id)).first()
                if not exists:
                    db.add(WellbeingCase(
                        student_id=student.id,
                        opened_by_user_id=admin.id,
                        assigned_to_user_id=counsellor.id,
                        risk_level="high",
                        title=f"Follow-up required for {student.name}",
                        notes="Demo case opened because the student has repeated high-risk wellbeing signals.",
                        intervention_plan="Counsellor review, sleep recovery plan, and academic workload conversation.",
                        status="open",
                    ))
        db.commit()

        print("\nDemo data ready")
        print(f"Users created: 1 admin, {len(teachers)} teachers, 1 counsellor, {len(students)} parents, {len(students)} students")
        print(f"Students created: {len(students)}")
        print(f"Daily check-ins generated/updated: {len(students) * args.days}")
        print("\nLogin accounts:")
        print("  Admin:   admin@example.com / admin123")
        print("  Teacher: teacher.cse@example.com / demo123")
        print("  Teacher: teacher.ece@example.com / demo123")
        print("  Teacher: teacher.mba@example.com / demo123")
        print("  Counsellor: counsellor@example.com / demo123")
        print("  Parent:  parent001@example.com / demo123")
        print("  Parent:  parent002@example.com / demo123")
        print("  Student: student001@example.com / demo123")
        print("  Student: student002@example.com / demo123")
        print("\nTesting idea:")
        print("  Login as teacher.cse@example.com: should only see CSE students.")
        print("  Login as parent001@example.com: should only see one child.")
        print("  Login as admin@example.com: should see all students.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
