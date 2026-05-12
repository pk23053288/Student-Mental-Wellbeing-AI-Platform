from datetime import date, datetime
from sqlalchemy import String, Integer, Float, Date, DateTime, ForeignKey, UniqueConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), index=True)  # admin, teacher, parent, student
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Student(Base):
    __tablename__ = "students"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    roll_no: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    age: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(50))
    academic_year: Mapped[str] = mapped_column(String(50))
    department: Mapped[str] = mapped_column(String(120))
    user = relationship("User")

class TeacherStudent(Base):
    __tablename__ = "teacher_students"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    teacher_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    __table_args__ = (UniqueConstraint("teacher_user_id", "student_id"),)

class ParentStudent(Base):
    __tablename__ = "parent_students"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    relation: Mapped[str] = mapped_column(String(60), default="parent")
    __table_args__ = (UniqueConstraint("parent_user_id", "student_id"),)

class DailyCheckIn(Base):
    __tablename__ = "daily_checkins"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    checkin_date: Mapped[date] = mapped_column(Date, index=True)
    attendance: Mapped[float] = mapped_column(Float)
    study_hours: Mapped[float] = mapped_column(Float)
    assignment_load: Mapped[float] = mapped_column(Float)
    exam_pressure: Mapped[float] = mapped_column(Float)
    sleep_hours: Mapped[float] = mapped_column(Float)
    screen_time: Mapped[float] = mapped_column(Float)
    caffeine_intake: Mapped[float] = mapped_column(Float)
    physical_activity: Mapped[float] = mapped_column(Float)
    facial_emotion: Mapped[str] = mapped_column(String(80))
    mood_state: Mapped[str] = mapped_column(String(80))
    heart_rate: Mapped[float] = mapped_column(Float)
    previous_intervention: Mapped[str] = mapped_column(String(120), default="none")
    response_score: Mapped[float] = mapped_column(Float, default=0)
    reward_score: Mapped[float] = mapped_column(Float, default=0)
    final_state: Mapped[str] = mapped_column(String(80), default="unknown")
    stress_score_pred: Mapped[float] = mapped_column(Float)
    anxiety_score_pred: Mapped[float] = mapped_column(Float)
    stress_level_pred: Mapped[str] = mapped_column(String(80))
    anxiety_level_pred: Mapped[str] = mapped_column(String(80))
    risk_tier: Mapped[str] = mapped_column(String(80), index=True)
    recommended_intervention: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    __table_args__ = (UniqueConstraint("student_id", "checkin_date"),)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    viewer_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    viewer_role: Mapped[str] = mapped_column(String(30), index=True)
    student_id: Mapped[int | None] = mapped_column(ForeignKey("students.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(120), index=True)
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

class WellbeingCase(Base):
    __tablename__ = "wellbeing_cases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    opened_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assigned_to_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    risk_level: Mapped[str] = mapped_column(String(80), index=True)
    status: Mapped[str] = mapped_column(String(40), default="open", index=True)  # open, monitoring, resolved
    title: Mapped[str] = mapped_column(String(255))
    notes: Mapped[str] = mapped_column(Text, default="")
    intervention_plan: Mapped[str] = mapped_column(Text, default="")
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), default="Wellbeing chat")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("chat_sessions.id"), index=True)
    role: Mapped[str] = mapped_column(String(30), index=True)  # user, assistant, system
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
