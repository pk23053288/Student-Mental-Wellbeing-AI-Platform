# Demo Testing Guide: Student Wellbeing AI

This guide creates realistic dummy data so you can test the full project without manually entering student records.

## What the demo generator creates

The script creates:

- 1 admin account
- 3 teacher accounts
- 24 parent accounts
- 24 student accounts
- Teacher-to-student mappings by department
- Parent-to-child mappings, one parent per child
- 30 days of daily wellbeing check-ins for every student
- Low, moderate, and high-risk students so dashboard charts show meaningful patterns

The generated records emulate realistic daily student data:

- Attendance
- Study hours
- Assignment load
- Exam pressure
- Sleep hours
- Screen time
- Caffeine intake
- Physical activity
- Facial emotion
- Mood state
- Heart rate
- Previous intervention
- Response score
- Reward score
- Predicted stress/anxiety values using your trained model

## Step 1: Make sure the model exists

From the backend folder:

```bash
cd backend
python ml/train_model.py \
  --kaggle-dataset ziya07/student-emotional-and-psychological-state-dataset \
  --out artifacts/wellbeing_model.joblib
```

Expected result:

```text
Saved model: artifacts/wellbeing_model.joblib
Saved metrics: artifacts/metrics.json
```

## Step 2: Generate the demo database

From the backend folder:

```bash
python -m app.demo_seed --reset --days 30 --students 24
```

Use `--reset` when you want a clean database.

You can generate a larger demo:

```bash
python -m app.demo_seed --reset --days 60 --students 30
```

## Step 3: Start the backend

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:

```text
http://localhost:8000/docs
```

## Step 4: Start the frontend

From the frontend folder:

```bash
npm install
npm run dev
```

Open the Vite URL, usually:

```text
http://localhost:5173
```

## Demo login accounts

| Role | Email | Password | Expected access |
|---|---|---|---|
| Admin | admin@example.com | admin123 | All students |
| CSE Teacher | teacher.cse@example.com | demo123 | Only CSE students |
| ECE Teacher | teacher.ece@example.com | demo123 | Only ECE students |
| MBA Teacher | teacher.mba@example.com | demo123 | Only MBA students |
| Parent 1 | parent001@example.com | demo123 | Only student001's child record |
| Parent 2 | parent002@example.com | demo123 | Only student002's child record |
| Student 1 | student001@example.com | demo123 | Only their own record |
| Student 2 | student002@example.com | demo123 | Only their own record |

## Important privacy test

Login as:

```text
parent001@example.com / demo123
```

This parent should only see one child.

Then login as:

```text
teacher.cse@example.com / demo123
```

This teacher should see only CSE students.

Then login as:

```text
admin@example.com / admin123
```

Admin should see all demo students.

## API testing with curl

### Login as CSE teacher

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"teacher.cse@example.com","password":"demo123"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
```

### View dashboard

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/dashboard
```

### View visible students

```bash
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/students
```

### Submit one new daily check-in

Change `student_id` to a visible student ID from `/students`.

```bash
curl -X POST http://localhost:8000/daily-checkins \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": 1,
    "checkin_date": "2026-05-10",
    "attendance": 82,
    "study_hours": 5.5,
    "assignment_load": 6,
    "exam_pressure": 8,
    "sleep_hours": 5.2,
    "screen_time": 8,
    "caffeine_intake": 3,
    "physical_activity": 20,
    "facial_emotion": "sad",
    "mood_state": "anxious",
    "heart_rate": 98,
    "previous_intervention": "breathing_exercise",
    "response_score": 5,
    "reward_score": 4,
    "final_state": "needs_followup"
  }'
```

## Expected dashboard behavior

- Admin dashboard shows all students.
- Teacher dashboard shows only the teacher's department students.
- Parent dashboard shows only linked child data.
- Student dashboard shows only the student's own data.
- Risk distribution should contain a mix of low, moderate, high, and sometimes critical students.
- Each student should have historical trend data because 30 days of daily records are generated.


## Fix for `Can't get attribute WellbeingEnsemble`

If you trained the model with an older `train_model.py`, delete and retrain the artifact after copying this project update:

```bash
cd /mnt/d/student_wellbeing_ai/backend
source .venv/bin/activate
rm -f artifacts/wellbeing_model.joblib
python3.10 ml/train_model.py --kaggle-dataset ziya07/student-emotional-and-psychological-state-dataset --out artifacts/wellbeing_model.joblib
python3.10 -m app.demo_seed --reset --days 30 --students 24
```

The new model is saved with a stable class path: `app.services.model_bundle.WellbeingEnsemble`.
