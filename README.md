# Student Wellbeing AI – Full Stack Psychological Regulation System

A production-style full-stack system for daily student mental-wellbeing monitoring using machine learning, role-based privacy, daily check-ins, teacher/parent dashboards, and adaptive intervention recommendations.

## What this project does

- Maintains separate role-based access for admin, teacher, parent, and student.
- Teachers can only view students assigned to them.
- Parents can only view their linked child/children.
- Students submit daily behavioral, academic, lifestyle, physiological, and emotional data.
- Backend predicts stress score, anxiety score, stress level, anxiety level, risk tier, and recommended intervention.
- Dashboards show latest condition, trends, daily check-ins, and high-risk students.
- Includes model training code for the KaggleHub Student Emotional and Psychological State Dataset.

## Tech stack

- Backend: FastAPI, SQLAlchemy, SQLite/PostgreSQL-ready, JWT auth
- ML: scikit-learn pipeline, ensemble models, intervention recommender
- Frontend: React + Vite + Recharts
- Storage: SQLite by default for easy local demo

## Folder structure

```text
student_wellbeing_ai/
  backend/
    app/
      main.py
      db.py
      models.py
      schemas.py
      auth.py
      access.py
      seed.py
      services/
        ml_service.py
        intervention.py
    ml/
      train_model.py
      model_card.md
    requirements.txt
    .env.example
  frontend/
    src/
      App.jsx
      api.js
      pages/
        Login.jsx
        Dashboard.jsx
        StudentDetail.jsx
        SubmitCheckin.jsx
      components/
        RiskBadge.jsx
    package.json
    vite.config.js
  docs/
    architecture.md
    database_schema.md
```

## Backend setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # Linux/macOS

python -m app.seed
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open API docs:

```text
http://localhost:8000/docs
```

Demo users:

```text
admin@example.com / admin123
teacher@example.com / teacher123
parent@example.com / parent123
student@example.com / student123
```

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

## Training the model on the KaggleHub dataset

The project is configured for this dataset:

```python
import kagglehub
path = kagglehub.dataset_download("ziya07/student-emotional-and-psychological-state-dataset")
print("Path to dataset files:", path)
```

Install requirements and train directly from KaggleHub:

```bash
cd backend
pip install -r requirements.txt
python ml/train_model.py --kaggle-dataset ziya07/student-emotional-and-psychological-state-dataset --out artifacts/wellbeing_model.joblib
```

You can also train from a local CSV or folder:

```bash
cd backend
python ml/train_model.py --data data/student_psychological_regulation.csv --out artifacts/wellbeing_model.joblib
```

The trainer automatically finds the largest CSV in the Kaggle download folder, normalizes column names to snake_case, maps common aliases, derives missing stress/anxiety levels from scores where possible, and saves metrics to `artifacts/metrics.json`.

The backend automatically loads `backend/artifacts/wellbeing_model.joblib` if it exists. If not, it falls back to a safe rule-based predictor for demo mode.

## Recommended dataset columns

The model trainer is written to work with columns like:

- age, gender, academic_year, department
- attendance, study_hours, assignment_load, exam_pressure
- sleep_hours, screen_time, caffeine_intake, physical_activity
- facial_emotion, mood_state, heart_rate
- previous_intervention, response_score, reward_score, final_state
- stress_score, anxiety_score, stress_level, anxiety_level

Column names are normalized internally to lowercase snake_case where possible.

## Privacy and data separation

Access is enforced in the backend:

- Admin sees all.
- Teacher sees only assigned students.
- Parent sees only linked children.
- Student sees only self.

Never rely only on frontend filtering for privacy.

### Windows-safe training command

If you see a `joblib/loky` warning about physical CPU cores on Windows, use the default safe mode:

```bash
python ml/train_model.py --kaggle-dataset ziya07/student-emotional-and-psychological-state-dataset --out artifacts/wellbeing_model.joblib --n-jobs 1
```

For faster training on a normal unrestricted machine, try `--n-jobs 4`.

## Realistic demo data for testing parents, teachers, and students

After training the model, generate a complete demo database:

```bash
cd backend
python -m app.demo_seed --reset --days 30 --students 24
```

Demo accounts:

```text
admin@example.com / admin123
teacher.cse@example.com / demo123
teacher.ece@example.com / demo123
teacher.mba@example.com / demo123
parent001@example.com / demo123
parent002@example.com / demo123
student001@example.com / demo123
student002@example.com / demo123
```

The demo data creates separate parent, teacher, and student access scopes so you can verify role-based data isolation. See `docs/demo_testing.md` for the full testing workflow.


## Upgraded multi-page UI

The frontend now includes a more engaging, product-style multi-page interface:

- Public landing page
- About page
- Platform details page
- Privacy/safety page
- Login page
- Dashboard page
- Students directory
- Student detail/trend page
- Analytics page
- Daily check-in page
- Intervention guide page

Run it with:

```bash
cd frontend
npm install
npm run dev
```

## Resume-Level Upgrade

This version includes advanced AI/product features: personalized baselines, explainable risk factors, early-warning alerts, risk escalation forecast, anomaly detection, intervention planning, counsellor case management, audit logs, and a student RAG chatbot with session-wise memory.

See `docs/resume_level_upgrade.md` for details.

## Hugging Face RAG chatbot dataset

The student chatbot can now use `Amod/mental_health_counseling_conversations` from Hugging Face as a RAG knowledge base.

Build the RAG index from the backend folder:

```bash
python3.10 -m pip install -r requirements.txt
huggingface-cli login   # only if access is required
python3.10 -m scripts.build_rag_index --max-docs 5000
```

Then start the backend and check:

```text
GET /rag/status
```

See `docs/huggingface_rag_setup.md` for details.


## Custom RAG Chatbot with Groq

This version includes a custom student mental health RAG dataset instead of depending on an external Hugging Face dataset. The dataset lives in:

```text
backend/data/rag/student_mental_health_rag_dataset.jsonl
backend/data/rag/student_mental_health_rag_dataset.csv
```

Build the retrieval index:

```bash
cd backend
python3.10 -m scripts.build_rag_index
```

Configure Groq in `backend/.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant
```

The chatbot combines the student's latest ML evaluation, personalized risk explanation, intervention recommendation, session memory, and retrieved custom RAG passages before calling Groq. See `docs/custom_rag_groq_setup.md`.

## Student portal and teacher RAG upgrade

This version includes a student portal where students can view their predicted wellbeing state and chat with a RAG assistant. Teachers can open assigned students and chat with a teacher support RAG assistant to generate improvement plans.

The custom RAG dataset has two audiences: student and teacher. Retrieval is filtered by the logged in user's role. The frontend avoids decorative symbols and uses text based navigation.

Rebuild the RAG index after changes:

```bash
cd backend
python3.10 -m scripts.build_rag_index
```


## Real case deep testing mode

To mimic a realistic college environment for extensive testing, run:

```bash
cd backend
python3.10 -m app.real_case_seed --reset --days 75
```

This creates a real-case testing database with 24 scenario driven students, parents, teachers, counsellors, 75 days of check-ins, alerts, cases and seeded chat memory. See `docs/real_case_deep_testing.md` for the complete test guide.

Run the API smoke test after the backend starts:

```bash
python3.10 scripts/deep_test_api.py --base http://localhost:8000
```
