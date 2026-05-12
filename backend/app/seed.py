from datetime import date, timedelta
from random import choice, randint, uniform
from sqlalchemy import select
from .db import Base, engine, SessionLocal
from .models import User, Student, TeacherStudent, ParentStudent, DailyCheckIn
from .auth import hash_password
from .services.ml_service import predict

Base.metadata.create_all(bind=engine)

def upsert_user(db, email, name, role, password):
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user: return user
    user = User(email=email, name=name, role=role, password_hash=hash_password(password))
    db.add(user); db.commit(); db.refresh(user)
    return user

def main():
    db = SessionLocal()
    admin = upsert_user(db, "admin@example.com", "Admin", "admin", "admin123")
    teacher = upsert_user(db, "teacher@example.com", "Dr. Sharma", "teacher", "teacher123")
    parent = upsert_user(db, "parent@example.com", "Parent Demo", "parent", "parent123")
    student_user = upsert_user(db, "student@example.com", "Aarav Student", "student", "student123")
    stu = db.execute(select(Student).where(Student.roll_no == "CSE-001")).scalar_one_or_none()
    if not stu:
        stu = Student(user_id=student_user.id, roll_no="CSE-001", name="Aarav Student", age=19, gender="male", academic_year="2nd", department="CSE")
        db.add(stu); db.commit(); db.refresh(stu)
    if not db.execute(select(TeacherStudent).where(TeacherStudent.teacher_user_id == teacher.id, TeacherStudent.student_id == stu.id)).first():
        db.add(TeacherStudent(teacher_user_id=teacher.id, student_id=stu.id))
    if not db.execute(select(ParentStudent).where(ParentStudent.parent_user_id == parent.id, ParentStudent.student_id == stu.id)).first():
        db.add(ParentStudent(parent_user_id=parent.id, student_id=stu.id))
    db.commit()
    moods = ["happy", "neutral", "tired", "sad", "anxious"]
    emotions = ["happy", "neutral", "sad", "fear", "angry"]
    for i in range(21):
        d = date.today() - timedelta(days=20-i)
        if db.execute(select(DailyCheckIn).where(DailyCheckIn.student_id == stu.id, DailyCheckIn.checkin_date == d)).first():
            continue
        payload = dict(
            student_id=stu.id, checkin_date=d, attendance=uniform(70, 98), study_hours=uniform(2, 8),
            assignment_load=uniform(1, 8), exam_pressure=uniform(2, 9), sleep_hours=uniform(4.5, 8),
            screen_time=uniform(4, 10), caffeine_intake=uniform(0, 4), physical_activity=uniform(10, 80),
            facial_emotion=choice(emotions), mood_state=choice(moods), heart_rate=uniform(65, 105),
            previous_intervention="none", response_score=uniform(0, 8), reward_score=uniform(0, 8), final_state="stable"
        )
        pred = predict(payload)
        db.add(DailyCheckIn(**(payload | pred)))
    db.commit(); db.close()
    print("Seed complete. Users: admin@example.com/admin123, teacher@example.com/teacher123, parent@example.com/parent123, student@example.com/student123")

if __name__ == "__main__":
    main()
