# MindBridge AI Real Case Deep Testing Guide

This guide creates a realistic test environment for extensive dashboard, prediction, access control and RAG chatbot testing.

## What the real case seed creates

The seed creates a college style environment with:

- 1 admin account
- 4 teacher accounts across CSE, ECE, MBA and Design
- 2 counsellor accounts
- 24 student accounts
- 24 parent accounts
- teacher to student mappings
- parent to child mappings
- 75 days of daily wellbeing check ins by default
- high risk, moderate risk and low risk scenario arcs
- missing check in cases
- intervention success and intervention failure cases
- counsellor cases for high concern students
- preloaded student and teacher chat sessions
- audit logs
- a scenario manifest for testing reference

## Run the real case seed

From the backend folder:

```bash
cd /mnt/d/student_wellbeing_ai/backend
source .venv/bin/activate
python3.10 -m app.real_case_seed --reset --days 75
```

Then start the backend:

```bash
python3.10 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Start the frontend:

```bash
cd /mnt/d/student_wellbeing_ai/frontend
npm install
npm run dev
```

## Main test accounts

| Role | Email | Password | What to test |
|---|---|---|---|
| Admin | admin@example.com | admin123 | all students, audit logs, all scenarios |
| Teacher CSE | teacher.cse@example.com | demo123 | CSE assigned students only |
| Teacher ECE | teacher.ece@example.com | demo123 | ECE assigned students only |
| Teacher MBA | teacher.mba@example.com | demo123 | MBA assigned students only |
| Teacher Design | teacher.design@example.com | demo123 | Design assigned students only |
| Counsellor | counsellor@example.com | demo123 | cases and escalations |
| Student | real.student001@example.com | demo123 | student portal and student chatbot |
| Parent | real.parent001@example.com | demo123 | single child view |

## Scenario examples

| Student | Scenario | Expected behavior |
|---|---|---|
| Aarav Mehta | exam burnout rising | high risk near final days, teacher alert, counsellor case |
| Ananya Singh | recovery after support | risk improves after intervention |
| Rohan Verma | stable low risk | low risk comparison profile |
| Isha Nair | sleep crash | explanation should mention sleep and anxiety |
| Kabir Khan | missing checkins | timeline gaps and follow up need |
| Priya Reddy | sudden panic spike | anomaly and alert behavior |
| Sara Thomas | hidden high achiever | high attendance but still high stress |
| Nikhil Bansal | intervention not working | case escalation and low response scores |
| Tara Bose | critical week | critical risk and urgent human review |
| Neha Iyer | parent support improves | parent dashboard should show improvement |

The full generated scenario manifest is saved here:

```text
backend/data/testing/real_case_manifest.json
```

You can also call this API after login:

```text
GET /testing/scenarios
```

The endpoint returns only scenarios visible to the logged in role. Admin sees all scenarios, teachers see assigned students, parents see linked children and students see only themselves.

## Deep testing checklist

### Access control

1. Login as teacher.cse@example.com.
2. Open the student directory.
3. Confirm every student belongs to CSE.
4. Login as parent real.parent001@example.com.
5. Confirm only one child is visible.
6. Login as real.student001@example.com.
7. Confirm the student sees only their own portal.
8. Try opening another student URL manually and confirm the backend blocks the request.

### Predictive model behavior

1. Open Aarav Mehta and check rising stress near recent dates.
2. Open Ananya Singh and confirm risk improves over time.
3. Open Isha Nair and confirm sleep appears in explanations.
4. Open Tara Bose and confirm critical risk is visible.
5. Open Rohan Verma and confirm low risk comparison.

### RAG chatbot behavior

Student chatbot prompts:

```text
Why am I marked high risk this week
What can I do tonight before exams
Explain my stress and anxiety prediction in simple language
Summarize my wellbeing trend from recent days
```

Teacher chatbot prompts:

```text
Prepare a support plan for this student
How should I talk to the parent about this trend
What classroom adjustments would help this student
Should this student be escalated to a counsellor
```

### Case management

1. Login as teacher.
2. Open high risk student.
3. Review existing case or create a new case.
4. Login as counsellor.
5. Check that cases are visible.

### API test runner

After backend is running and real case seed has been executed:

```bash
cd /mnt/d/student_wellbeing_ai/backend
source .venv/bin/activate
python3.10 scripts/deep_test_api.py --base http://localhost:8000
```

The script tests login, access control, dashboard, alerts, testing scenarios and both chatbot flows.

## Important responsible AI note

MindBridge AI is a predictive educational support system. It does not diagnose mental health conditions, does not replace counsellors or medical professionals and should not be used as an emergency response system. High or critical risk predictions should always be reviewed by a responsible human.
