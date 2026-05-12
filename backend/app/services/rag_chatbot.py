from __future__ import annotations

import math
import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import ChatMessage, ChatSession, Student, DailyCheckIn
from .wellbeing_intelligence import explain_latest, latest_checkin, make_student_summary, recommend_actions

try:
    from groq import Groq
except Exception:
    Groq = None  # type: ignore

BACKEND_ROOT = Path(__file__).resolve().parents[2]
RAG_INDEX_PATH = Path(os.getenv("RAG_INDEX_PATH", str(BACKEND_ROOT / "artifacts" / "rag_index.joblib")))
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
GROQ_TEMPERATURE = float(os.getenv("GROQ_TEMPERATURE", "0.35"))
GROQ_MAX_TOKENS = int(os.getenv("GROQ_MAX_TOKENS", "700"))
DATASET_NAME = "custom_student_wellbeing_rag_v2"

FALLBACK_KNOWLEDGE_BASE = [
    {"title": "Student high risk support", "audience": "student", "domain": "safety", "text": "A high or critical result is a signal to ask for human support. It is not a diagnosis. Speak with a trusted adult, teacher, counsellor or emergency support if there is any immediate safety concern."},
    {"title": "Student exam stress plan", "audience": "student", "domain": "exam_stress", "text": "Break revision into smaller blocks, write one next step, pause for breathing, protect sleep, and ask for help if the workload feels unmanageable."},
    {"title": "Teacher improvement plan", "audience": "teacher", "domain": "teacher_support", "text": "Use model output as a prioritisation signal. Speak privately, review workload and attendance, check sleep and exam pressure patterns, contact parents carefully, and escalate persistent high risk to a counsellor."},
    {"title": "Responsible AI boundary", "audience": "all", "domain": "safety", "text": "The platform supports wellbeing monitoring and intervention planning. It must not replace qualified counsellors, clinicians, emergency services or institutional safeguarding policies."},
]

_RAG_INDEX: dict[str, Any] | None = None


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def load_rag_index() -> dict[str, Any] | None:
    global _RAG_INDEX
    if _RAG_INDEX is not None:
        return _RAG_INDEX
    if not RAG_INDEX_PATH.exists():
        return None
    try:
        _RAG_INDEX = joblib.load(RAG_INDEX_PATH)
        return _RAG_INDEX
    except Exception as exc:
        print(f"Warning: could not load RAG index at {RAG_INDEX_PATH}: {exc}")
        return None


def groq_ready() -> bool:
    return bool(os.getenv("GROQ_API_KEY")) and Groq is not None


def rag_status() -> dict[str, Any]:
    idx = load_rag_index()
    if idx:
        docs = idx.get("docs", [])
        return {
            "ready": True,
            "llm_provider": "groq" if groq_ready() else "template_fallback_no_groq_key",
            "groq_model": GROQ_MODEL if groq_ready() else None,
            "path": str(RAG_INDEX_PATH),
            "dataset_name": idx.get("dataset_name", DATASET_NAME),
            "source_file": idx.get("source_file"),
            "documents": idx.get("count", len(docs)),
            "student_documents": sum(1 for d in docs if d.get("audience") in {"student", "all"}),
            "teacher_documents": sum(1 for d in docs if d.get("audience") in {"teacher", "all"}),
            "retrieval": idx.get("retrieval", "tfidf_cosine_custom_dataset"),
        }
    return {
        "ready": False,
        "llm_provider": "groq" if groq_ready() else "template_fallback_no_groq_key",
        "groq_model": GROQ_MODEL if groq_ready() else None,
        "path": str(RAG_INDEX_PATH),
        "documents": len(FALLBACK_KNOWLEDGE_BASE),
        "retrieval": "fallback_keyword",
        "message": "Run: python3.10 -m scripts.build_rag_index",
    }


def _audience_for_role(role: str) -> str:
    role = (role or "student").lower()
    if role in {"teacher", "admin", "counsellor"}:
        return "teacher"
    return "student"


def _audience_match(doc_audience: str, audience: str) -> bool:
    doc_audience = (doc_audience or "all").lower()
    return doc_audience == "all" or doc_audience == audience


def _retrieve_from_index(query: str, audience: str, k: int = 6) -> list[dict[str, Any]]:
    idx = load_rag_index()
    if not idx:
        return []
    vectorizer = idx["vectorizer"]
    matrix = idx["matrix"]
    docs = idx["docs"]
    q_vec = vectorizer.transform([query])
    scores = (matrix @ q_vec.T).toarray().ravel()
    if scores.size == 0:
        return []
    top_indices = scores.argsort()[::-1]
    results: list[dict[str, Any]] = []
    for pos in top_indices:
        d = docs[int(pos)]
        if not _audience_match(d.get("audience", "all"), audience):
            continue
        score = float(scores[pos])
        if score <= 0:
            continue
        results.append({
            "title": d.get("title", f"Student wellbeing guidance {pos}"),
            "domain": d.get("domain", "student_wellbeing"),
            "text": d.get("text", ""),
            "question": d.get("question", ""),
            "answer": d.get("answer", ""),
            "tags": d.get("tags", ""),
            "audience": d.get("audience", "all"),
            "score": score,
            "source": d.get("source", idx.get("dataset_name", DATASET_NAME)),
        })
        if len(results) >= k:
            break
    return results


def _retrieve_fallback(query: str, audience: str, k: int = 3) -> list[dict[str, Any]]:
    q = Counter(_tokens(query))
    scored = []
    for doc in FALLBACK_KNOWLEDGE_BASE:
        if not _audience_match(doc.get("audience", "all"), audience):
            continue
        d = Counter(_tokens(doc["title"] + " " + doc["text"]))
        common = set(q) & set(d)
        score = sum(q[t] * d[t] for t in common) / (math.sqrt(sum(v*v for v in q.values())) * math.sqrt(sum(v*v for v in d.values())) + 1e-9)
        scored.append((score, doc))
    selected = [d for score, d in sorted(scored, key=lambda x: x[0], reverse=True)[:k] if score > 0]
    return selected or [d for d in FALLBACK_KNOWLEDGE_BASE if _audience_match(d.get("audience", "all"), audience)][:2]


def retrieve(query: str, audience: str, k: int = 6) -> list[dict[str, Any]]:
    docs = _retrieve_from_index(query, audience, k=k)
    return docs if docs else _retrieve_fallback(query, audience, k=min(k, 3))


def get_or_create_session(db: Session, user_id: int, student_id: int, role: str, session_id: int | None = None) -> ChatSession:
    if session_id:
        session = db.get(ChatSession, session_id)
        if session and session.user_id == user_id and session.student_id == student_id:
            return session
    label = "Teacher support chat" if _audience_for_role(role) == "teacher" else "Student wellbeing chat"
    session = ChatSession(user_id=user_id, student_id=student_id, title=f"{label} {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def session_messages(db: Session, session_id: int, limit: int = 12) -> list[ChatMessage]:
    rows = db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(desc(ChatMessage.created_at)).limit(limit)).scalars().all()
    return list(reversed(rows))


def _shorten(text: str, max_chars: int = 900) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= max_chars else text[:max_chars].rsplit(" ", 1)[0] + "..."


def _student_history_context(db: Session, student_id: int, limit: int = 15) -> str:
    rows = db.execute(
        select(DailyCheckIn)
        .where(DailyCheckIn.student_id == student_id)
        .order_by(desc(DailyCheckIn.checkin_date), desc(DailyCheckIn.id))
        .limit(limit)
    ).scalars().all()
    if not rows:
        return 'No past daily results are available for this student yet.'
    lines = []
    stress_values = []
    anxiety_values = []
    high_days = 0
    for r in rows:
        stress_values.append(float(r.stress_score_pred or 0))
        anxiety_values.append(float(r.anxiety_score_pred or 0))
        if (r.risk_tier or '').lower() in {'high', 'critical'}:
            high_days += 1
        lines.append(
            f"{r.checkin_date}: risk={r.risk_tier}, stress={r.stress_score_pred:.1f}, anxiety={r.anxiety_score_pred:.1f}, "
            f"sleep={r.sleep_hours}, exam_pressure={r.exam_pressure}, mood={r.mood_state}, intervention={r.recommended_intervention}"
        )
    avg_stress = sum(stress_values) / len(stress_values)
    avg_anxiety = sum(anxiety_values) / len(anxiety_values)
    trend = (
        f"Past {len(rows)} daily results summary: average stress={avg_stress:.1f}, average anxiety={avg_anxiety:.1f}, "
        f"high_or_critical_days={high_days}. Recent daily record timeline follows."
    )
    return trend + "\n" + "\n".join(lines)


def _make_rag_context(docs: list[dict[str, Any]]) -> str:
    if not docs:
        return "No RAG passages were retrieved."
    parts = []
    for i, d in enumerate(docs[:6], start=1):
        question = _shorten(d.get("question", ""), 240)
        answer = _shorten(d.get("answer") or d.get("text", ""), 620)
        title = d.get("title", f"Guidance {i}")
        domain = d.get("domain", "student_wellbeing")
        audience = d.get("audience", "all")
        parts.append(f"Source {i} | {title} | domain={domain} | audience={audience}\nScenario: {question}\nGuidance: {answer}")
    return "\n\n".join(parts)


def _safety_note() -> str:
    return "This chatbot provides educational wellbeing support only. It is not a diagnosis or a replacement for a counsellor, clinician, emergency service or safeguarding team."


def _call_groq(system_prompt: str, user_prompt: str) -> str | None:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or Groq is None:
        return None
    try:
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            temperature=GROQ_TEMPERATURE,
            max_tokens=GROQ_MAX_TOKENS,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        print(f"Warning: Groq generation failed, using fallback response: {exc}")
        return None


def _template_fallback(message: str, role: str, risk_context: str, factor_text: str, actions: dict[str, Any], summary: dict[str, Any], rag_context: str, memory_text: str) -> str:
    if _audience_for_role(role) == "teacher":
        return (
            f"Student context: {risk_context}\n\n"
            f"Main model factors: {factor_text or 'No factor explanation is available yet.'}\n\n"
            f"Suggested improvement plan: {actions.get('recommended', 'Review the student trend and choose a low pressure support action.')}\n"
            f"Actions: {' '.join(actions.get('actions', []))}\n\n"
            f"Relevant teacher guidance from the RAG dataset:\n{_shorten(rag_context, 1700)}\n\n"
            "Use a private, supportive tone and escalate high or persistent risk to the counsellor."
        )
    return (
        f"Your latest wellbeing context: {risk_context}\n\n"
        f"Why the model may be concerned: {factor_text or 'Not enough factor detail is available yet.'}\n\n"
        f"What you can do today: {' '.join(actions.get('actions', [])[:3])}\n\n"
        f"Relevant student guidance from the RAG dataset:\n{_shorten(rag_context, 1700)}\n\n"
        "Ask a trusted adult, teacher or counsellor for help if the feeling is intense, persistent or unsafe."
    )


def build_answer(db: Session, user_id: int, user_role: str, student_id: int, message: str, session_id: int | None = None) -> dict[str, Any]:
    student = db.get(Student, student_id)
    audience = _audience_for_role(user_role)
    session = get_or_create_session(db, user_id, student_id, user_role, session_id)
    db.add(ChatMessage(session_id=session.id, role="user", content=message))

    latest = latest_checkin(db, student_id)
    summary = make_student_summary(db, student_id)
    explanation = explain_latest(db, student_id)
    actions = recommend_actions(db, student_id)
    history_context = _student_history_context(db, student_id, limit=18)
    memory = session_messages(db, session.id, 12)
    recent_memory = memory[-8:]
    memory_text = " | ".join([f"{m.role}: {m.content}" for m in recent_memory])

    risk_context = "No latest predictive model evaluation is available yet."
    if latest:
        risk_context = (
            f"Latest evaluation for {student.name if student else 'the student'}: "
            f"risk={latest.risk_tier}, stress={latest.stress_score_pred:.1f}, anxiety={latest.anxiety_score_pred:.1f}, "
            f"stress_level={latest.stress_level_pred}, anxiety_level={latest.anxiety_level_pred}, "
            f"mood={latest.mood_state}, sleep={latest.sleep_hours}h, exam_pressure={latest.exam_pressure}/10, "
            f"screen_time={latest.screen_time}h, heart_rate={latest.heart_rate} bpm."
        )
    factor_text = "; ".join([f"{f['factor']} ({f.get('impact', 'impact unknown')})" for f in explanation.get("factors", [])[:6]])

    retrieval_query = (
        f"Audience: {audience}\n"
        f"Message: {message}\n"
        f"Predictive context: {risk_context}\n"
        f"Model factors: {factor_text}\n"
        f"Recommended intervention: {actions.get('recommended', '')}\n"
        f"Student past results context: {history_context}\n"
        f"Recent memory: {memory_text}"
    )
    docs = retrieve(retrieval_query, audience=audience, k=6)
    rag_context = _make_rag_context(docs)

    if audience == "teacher":
        system_prompt = (
            "You are a teacher support assistant inside a student wellbeing platform. "
            "Use the predictive model context, explanation factors, student past result timeline, and teacher RAG passages to suggest improvement plans for the student. "
            "Do not diagnose. Use private, supportive, non labelling language. Prioritise practical classroom actions, parent communication, counsellor escalation when appropriate, and follow up monitoring."
        )
        final_instruction = "Write the answer in five short sections: Student status, Main drivers, Suggested teacher actions, Parent or counsellor coordination, Follow up plan."
    else:
        system_prompt = (
            "You are a supportive student wellbeing assistant inside an educational platform. "
            "Use the student's predictive model context and student RAG passages. Be warm, concise and practical. "
            "Do not diagnose mental illness. For crisis or immediate safety concerns, tell the student to contact a trusted adult, counsellor, emergency services or safeguarding support."
        )
        final_instruction = "Write the answer in four short sections: What I notice, Why this may be happening, What you can do today, When to ask for human help."

    user_prompt = (
        f"User role: {user_role}\n"
        f"Question:\n{message}\n\n"
        f"Predictive model context:\n{risk_context}\n\n"
        f"Explainability factors:\n{factor_text or 'No factor explanation available.'}\n\n"
        f"Recommended intervention plan:\n{actions}\n\n"
        f"Summary:\n{summary}\n\n"
        f"Student past daily results context:\n{_shorten(history_context, 2600)}\n\n"
        f"Recent session memory:\n{_shorten(memory_text, 1800) if memory_text else 'No prior messages in this session.'}\n\n"
        f"Retrieved RAG passages:\n{rag_context}\n\n"
        f"{final_instruction}"
    )
    answer = _call_groq(system_prompt, user_prompt)
    if not answer:
        answer = _template_fallback(message, user_role, risk_context, factor_text, actions, summary, rag_context, memory_text)

    db.add(ChatMessage(session_id=session.id, role="assistant", content=answer))
    session.updated_at = datetime.utcnow()
    db.commit()
    return {
        "session_id": session.id,
        "answer": answer,
        "sources": [f"{d.get('title', 'Guidance')} ({d.get('domain', 'student_wellbeing')})" for d in docs],
        "safety_note": _safety_note(),
        "rag_ready": rag_status().get("ready", False),
    }
