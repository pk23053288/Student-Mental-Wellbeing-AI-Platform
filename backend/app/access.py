from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import User, Student, TeacherStudent, ParentStudent, WellbeingCase

def visible_student_ids(db: Session, user: User) -> list[int]:
    if user.role == "admin":
        return [r[0] for r in db.execute(select(Student.id)).all()]
    if user.role == "teacher":
        return [r[0] for r in db.execute(select(TeacherStudent.student_id).where(TeacherStudent.teacher_user_id == user.id)).all()]
    if user.role == "parent":
        return [r[0] for r in db.execute(select(ParentStudent.student_id).where(ParentStudent.parent_user_id == user.id)).all()]
    if user.role == "counsellor":
        return [r[0] for r in db.execute(select(WellbeingCase.student_id).where(WellbeingCase.assigned_to_user_id == user.id)).all()]
    if user.role == "student":
        stu = db.execute(select(Student).where(Student.user_id == user.id)).scalar_one_or_none()
        return [stu.id] if stu else []
    return []

def assert_can_view_student(db: Session, user: User, student_id: int) -> None:
    if student_id not in visible_student_ids(db, user):
        raise HTTPException(status_code=403, detail="You are not allowed to view this student")
