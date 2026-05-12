from datetime import date
from pydantic import BaseModel, EmailStr, Field

class LoginIn(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    name: str

class StudentOut(BaseModel):
    id: int
    roll_no: str
    name: str
    age: int
    gender: str
    academic_year: str
    department: str
    class Config:
        from_attributes = True

class DailyCheckInIn(BaseModel):
    student_id: int
    checkin_date: date
    attendance: float = Field(ge=0, le=100)
    study_hours: float = Field(ge=0, le=16)
    assignment_load: float = Field(ge=0, le=20)
    exam_pressure: float = Field(ge=0, le=10)
    sleep_hours: float = Field(ge=0, le=14)
    screen_time: float = Field(ge=0, le=18)
    caffeine_intake: float = Field(ge=0, le=12)
    physical_activity: float = Field(ge=0, le=180)
    facial_emotion: str
    mood_state: str
    heart_rate: float = Field(ge=35, le=160)
    previous_intervention: str = "none"
    response_score: float = 0
    reward_score: float = 0
    final_state: str = "unknown"

class PredictionOut(BaseModel):
    stress_score_pred: float
    anxiety_score_pred: float
    stress_level_pred: str
    anxiety_level_pred: str
    risk_tier: str
    recommended_intervention: str

class DailyCheckInOut(DailyCheckInIn, PredictionOut):
    id: int
    class Config:
        from_attributes = True

class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str
    role: str

class StudentCreate(BaseModel):
    roll_no: str
    name: str
    age: int
    gender: str
    academic_year: str
    department: str
    user_id: int | None = None

class LinkIn(BaseModel):
    user_id: int
    student_id: int


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1200)
    session_id: int | None = None

class ChatOut(BaseModel):
    session_id: int
    answer: str
    sources: list[str] = []
    safety_note: str | None = None
    rag_ready: bool = False

class CaseCreate(BaseModel):
    student_id: int
    risk_level: str = "high"
    title: str
    notes: str = ""
    intervention_plan: str = ""
    assigned_to_user_id: int | None = None
    follow_up_date: date | None = None

class CaseOut(BaseModel):
    id: int
    student_id: int
    risk_level: str
    status: str
    title: str
    notes: str
    intervention_plan: str
    follow_up_date: date | None = None
    class Config:
        from_attributes = True
