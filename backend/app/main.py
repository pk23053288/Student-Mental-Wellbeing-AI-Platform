from datetime import date, datetime
import json
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, desc, func
from sqlalchemy.orm import Session
from .db import Base, engine, get_db
from .models import User, Student, DailyCheckIn, TeacherStudent, ParentStudent, AuditLog, WellbeingCase, ChatSession, ChatMessage
from .schemas import LoginIn, TokenOut, StudentOut, DailyCheckInIn, DailyCheckInOut, PredictionOut, UserCreate, StudentCreate, LinkIn, ChatIn, ChatOut, CaseCreate, CaseOut
from .auth import verify_password, create_token, current_user, require_role, hash_password
from .access import visible_student_ids, assert_can_view_student
from .services.ml_service import predict
from .services.wellbeing_intelligence import student_baseline, explain_latest, risk_escalation, anomaly_score, recommend_actions, make_student_summary, build_alerts, cohort_analytics
from .services.rag_chatbot import build_answer, rag_status

Base.metadata.create_all(bind=engine)

app = FastAPI(title="MindBridge AI", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def log_audit(db: Session, user: User, action: str, student_id: int | None = None, details: str = "") -> None:
    try:
        db.add(AuditLog(viewer_user_id=user.id, viewer_role=user.role, student_id=student_id, action=action, details=details))
        db.commit()
    except Exception:
        db.rollback()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid login")
    return TokenOut(access_token=create_token(user), role=user.role, name=user.name)

@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "name": user.name, "role": user.role}

@app.post("/admin/users")
def create_user(body: UserCreate, db: Session = Depends(get_db), _: User = Depends(require_role("admin"))):
    if body.role not in {"admin", "teacher", "parent", "student", "counsellor"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    if db.execute(select(User).where(User.email == body.email)).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    user = User(email=body.email, name=body.name, role=body.role, password_hash=hash_password(body.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"id": user.id, "email": user.email, "role": user.role}

@app.post("/admin/students", response_model=StudentOut)
def create_student(body: StudentCreate, db: Session = Depends(get_db), _: User = Depends(require_role("admin"))):
    stu = Student(**body.model_dump())
    db.add(stu); db.commit(); db.refresh(stu)
    return stu

@app.post("/admin/link-teacher")
def link_teacher(body: LinkIn, db: Session = Depends(get_db), _: User = Depends(require_role("admin"))):
    user = db.get(User, body.user_id)
    if not user or user.role != "teacher": raise HTTPException(status_code=400, detail="Teacher user not found")
    db.add(TeacherStudent(teacher_user_id=body.user_id, student_id=body.student_id))
    db.commit()
    return {"status": "linked"}

@app.post("/admin/link-parent")
def link_parent(body: LinkIn, db: Session = Depends(get_db), _: User = Depends(require_role("admin"))):
    user = db.get(User, body.user_id)
    if not user or user.role != "parent": raise HTTPException(status_code=400, detail="Parent user not found")
    db.add(ParentStudent(parent_user_id=body.user_id, student_id=body.student_id))
    db.commit()
    return {"status": "linked"}

@app.get("/students", response_model=list[StudentOut])
def list_students(db: Session = Depends(get_db), user: User = Depends(current_user)):
    ids = visible_student_ids(db, user)
    if not ids: return []
    return db.execute(select(Student).where(Student.id.in_(ids)).order_by(Student.name)).scalars().all()

@app.post("/predict", response_model=PredictionOut)
def predict_only(body: DailyCheckInIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, body.student_id)
    student = db.get(Student, body.student_id)
    payload = body.model_dump()
    payload.update({"age": student.age, "gender": student.gender, "academic_year": student.academic_year, "department": student.department})
    return predict(payload)

@app.post("/daily-checkins", response_model=DailyCheckInOut)
def create_checkin(body: DailyCheckInIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, body.student_id)
    student = db.get(Student, body.student_id)
    payload = body.model_dump()
    payload.update({"age": student.age, "gender": student.gender, "academic_year": student.academic_year, "department": student.department})
    pred = predict(payload)
    existing = db.execute(select(DailyCheckIn).where(DailyCheckIn.student_id == body.student_id, DailyCheckIn.checkin_date == body.checkin_date)).scalar_one_or_none()
    values = body.model_dump() | pred
    if existing:
        for k, v in values.items(): setattr(existing, k, v)
        db.commit(); db.refresh(existing)
        return existing
    row = DailyCheckIn(**values)
    db.add(row); db.commit(); db.refresh(row)
    return row

@app.get("/students/{student_id}/checkins", response_model=list[DailyCheckInOut])
def student_checkins(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    return db.execute(select(DailyCheckIn).where(DailyCheckIn.student_id == student_id).order_by(desc(DailyCheckIn.checkin_date)).limit(90)).scalars().all()

@app.get("/students/{student_id}/latest", response_model=DailyCheckInOut | None)
def student_latest(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    return db.execute(
        select(DailyCheckIn)
        .where(DailyCheckIn.student_id == student_id)
        .order_by(desc(DailyCheckIn.checkin_date), desc(DailyCheckIn.id))
        .limit(1)
    ).scalars().first()

@app.get("/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    ids = visible_student_ids(db, user)
    if not ids:
        return {"students": [], "risk_counts": {}, "high_risk": []}
    latest_rows = []
    for sid in ids:
        stu = db.get(Student, sid)
        row = db.execute(
            select(DailyCheckIn)
            .where(DailyCheckIn.student_id == sid)
            .order_by(desc(DailyCheckIn.checkin_date), desc(DailyCheckIn.id))
            .limit(1)
        ).scalars().first()
        latest_rows.append({
            "student": {"id": stu.id, "name": stu.name, "roll_no": stu.roll_no, "department": stu.department},
            "latest": None if row is None else {
                "date": str(row.checkin_date), "stress": row.stress_score_pred, "anxiety": row.anxiety_score_pred,
                "risk_tier": row.risk_tier, "intervention": row.recommended_intervention,
                "mood_state": row.mood_state, "sleep_hours": row.sleep_hours
            }
        })
    risk_counts = {}
    for item in latest_rows:
        tier = (item["latest"] or {}).get("risk_tier", "missing")
        risk_counts[tier] = risk_counts.get(tier, 0) + 1
    high_risk = [x for x in latest_rows if (x["latest"] or {}).get("risk_tier") in {"high", "critical"}]
    return {"students": latest_rows, "risk_counts": risk_counts, "high_risk": high_risk}


@app.get("/alerts")
def alerts(db: Session = Depends(get_db), user: User = Depends(current_user)):
    ids = visible_student_ids(db, user)
    log_audit(db, user, "view_alerts", None, f"{len(ids)} visible students")
    return {"alerts": build_alerts(db, ids)}

@app.get("/cohort-analytics")
def cohort(db: Session = Depends(get_db), user: User = Depends(current_user)):
    ids = visible_student_ids(db, user)
    log_audit(db, user, "view_cohort_analytics", None, f"{len(ids)} visible students")
    return cohort_analytics(db, ids)

@app.get("/students/{student_id}/timeline")
def timeline(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "view_student_timeline", student_id)
    rows = db.execute(select(DailyCheckIn).where(DailyCheckIn.student_id == student_id).order_by(desc(DailyCheckIn.checkin_date)).limit(30)).scalars().all()
    out = []
    for r in rows:
        out.append({
            "date": str(r.checkin_date),
            "risk_tier": r.risk_tier,
            "stress": r.stress_score_pred,
            "anxiety": r.anxiety_score_pred,
            "mood": r.mood_state,
            "sleep_hours": r.sleep_hours,
            "intervention": r.recommended_intervention,
            "event": f"{r.risk_tier.title()} risk: stress {r.stress_score_pred:.1f}, anxiety {r.anxiety_score_pred:.1f}, mood {r.mood_state}.",
        })
    return {"timeline": out}

@app.get("/students/{student_id}/baseline")
def baseline(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "view_student_baseline", student_id)
    return student_baseline(db, student_id)

@app.get("/students/{student_id}/explanation")
def explanation(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "view_student_explanation", student_id)
    return explain_latest(db, student_id)

@app.get("/students/{student_id}/forecast")
def forecast(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "view_student_forecast", student_id)
    return {"risk_escalation": risk_escalation(db, student_id), "anomaly": anomaly_score(db, student_id)}

@app.get("/students/{student_id}/summary")
def student_summary(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "view_student_summary", student_id)
    return make_student_summary(db, student_id)

@app.get("/students/{student_id}/intervention-plan")
def intervention_plan(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "view_intervention_plan", student_id)
    return recommend_actions(db, student_id)


@app.get("/testing/scenarios")
def testing_scenarios(db: Session = Depends(get_db), user: User = Depends(current_user)):
    manifest_path = Path(__file__).resolve().parents[1] / "data" / "testing" / "real_case_manifest.json"
    if not manifest_path.exists():
        return {"scenario_set": "not_loaded", "scenarios": []}
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    ids = set(visible_student_ids(db, user))
    visible_rolls = {db.get(Student, sid).roll_no for sid in ids if db.get(Student, sid)}
    if user.role == "admin":
        filtered = data.get("scenarios", [])
    else:
        filtered = [x for x in data.get("scenarios", []) if x.get("roll_no") in visible_rolls]
    log_audit(db, user, "view_testing_scenarios", None, f"{len(filtered)} scenario records visible")
    return {
        "scenario_set": data.get("scenario_set"),
        "days": data.get("days"),
        "generated_students": len(filtered),
        "usage": data.get("usage"),
        "scenarios": filtered,
    }

@app.get("/rag/status")
def get_rag_status(user: User = Depends(current_user)):
    return rag_status()

@app.post("/students/{student_id}/chat", response_model=ChatOut)
def chat(student_id: int, body: ChatIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    log_audit(db, user, "rag_chat_message", student_id, body.message[:120])
    return build_answer(db, user.id, user.role, student_id, body.message, body.session_id)

@app.get("/students/{student_id}/chat/sessions")
def chat_sessions(student_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    assert_can_view_student(db, user, student_id)
    rows = db.execute(select(ChatSession).where(ChatSession.student_id == student_id, ChatSession.user_id == user.id).order_by(desc(ChatSession.updated_at))).scalars().all()
    return [{"id": r.id, "title": r.title, "updated_at": r.updated_at.isoformat()} for r in rows]

@app.get("/chat/sessions/{session_id}/messages")
def chat_messages(session_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    session = db.get(ChatSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(status_code=404, detail="Chat session not found")
    assert_can_view_student(db, user, session.student_id)
    rows = db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at)).scalars().all()
    return [{"role": r.role, "content": r.content, "created_at": r.created_at.isoformat()} for r in rows]

@app.post("/cases", response_model=CaseOut)
def create_case(body: CaseCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if user.role not in {"admin", "teacher", "counsellor"}:
        raise HTTPException(status_code=403, detail="Only admin, teacher, or counsellor can create cases")
    assert_can_view_student(db, user, body.student_id)
    case = WellbeingCase(**body.model_dump(), opened_by_user_id=user.id)
    db.add(case); db.commit(); db.refresh(case)
    log_audit(db, user, "create_case", body.student_id, body.title)
    return case

@app.get("/cases", response_model=list[CaseOut])
def list_cases(db: Session = Depends(get_db), user: User = Depends(current_user)):
    ids = visible_student_ids(db, user)
    if user.role == "admin":
        rows = db.execute(select(WellbeingCase).order_by(desc(WellbeingCase.created_at)).limit(100)).scalars().all()
    else:
        rows = db.execute(select(WellbeingCase).where(WellbeingCase.student_id.in_(ids)).order_by(desc(WellbeingCase.created_at)).limit(100)).scalars().all() if ids else []
    return rows

@app.get("/admin/audit-logs")
def audit_logs(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    rows = db.execute(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(200)).scalars().all()
    return [{"id": r.id, "viewer_user_id": r.viewer_user_id, "role": r.viewer_role, "student_id": r.student_id, "action": r.action, "details": r.details, "created_at": r.created_at.isoformat()} for r in rows]
