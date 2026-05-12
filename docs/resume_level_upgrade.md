# Resume-Level Upgrade Notes

This version upgrades the Student Wellbeing AI project from a dashboard demo into a stronger full-stack AI product.

## Added Product Features

- Multi-role command center for admin, teacher, parent, student, and counsellor workflows.
- Student-facing wellbeing dashboard.
- Student wellbeing timeline showing recent day-wise risk events.
- Early-warning alerts using latest risk, risk escalation, and baseline anomaly signals.
- Case management model and API for counsellor follow-up.
- Audit logging model/API for sensitive wellbeing-data access.
- Parent-friendly AI summaries.
- Intervention planning endpoint.
- Cohort analytics endpoint for teacher/class-level monitoring.

## Added ML/AI Features

- Personalized baseline calculation from the last 30 days of check-ins.
- Baseline deviation signals for sleep, heart rate, and screen time.
- Explainable AI-style risk explanation using feature drivers.
- Risk escalation estimate from short-term stress/anxiety slope.
- Anomaly score based on deviation from each student's personal baseline.
- Intervention recommendation plan.
- Student RAG chatbot that uses:
  - Wellbeing knowledge base retrieval
  - Latest teacher/predictive model evaluation
  - Student risk explanation
  - Student summary
  - Session-wise chat memory

## New Important Endpoints

```text
GET  /alerts
GET  /cohort-analytics
GET  /students/{student_id}/timeline
GET  /students/{student_id}/baseline
GET  /students/{student_id}/explanation
GET  /students/{student_id}/forecast
GET  /students/{student_id}/summary
GET  /students/{student_id}/intervention-plan
POST /students/{student_id}/chat
GET  /students/{student_id}/chat/sessions
GET  /chat/sessions/{session_id}/messages
POST /cases
GET  /cases
GET  /admin/audit-logs
```

## New Demo Login

```text
counsellor@example.com / demo123
```

Run demo data again after replacing the project:

```bash
cd backend
source .venv/bin/activate
python3.10 -m app.demo_seed --reset --days 30 --students 24
```

Then run:

```bash
python3.10 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

## Safety Note

This is a decision-support system for educational wellbeing monitoring. It is not a medical diagnostic system. High or critical risk outputs should be reviewed by qualified humans.
