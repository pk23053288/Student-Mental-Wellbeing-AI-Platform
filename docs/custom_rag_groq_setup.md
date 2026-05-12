# Custom Student Mental Health RAG + Groq Setup

This version removes the Hugging Face counseling dataset dependency and uses a project-specific custom RAG dataset built for student wellbeing, parent guidance, teacher guidance, intervention planning, and safety-aware mental health support.

## Files added

```text
backend/data/rag/student_mental_health_rag_dataset.jsonl
backend/data/rag/student_mental_health_rag_dataset.csv
backend/scripts/build_rag_index.py
backend/app/services/rag_chatbot.py
```

## What the custom RAG dataset contains

The dataset includes 250+ structured guidance records across:

- Exam stress and academic pressure
- Sleep and recovery
- Anxiety and worry management
- Mood and emotional regulation
- Social support and peer pressure
- Screen time and digital habits
- Teacher support workflows
- Parent support workflows
- Intervention planning
- Crisis and responsible-AI safety boundaries

Each row contains:

```json
{
  "id": "SMH-0001",
  "domain": "exam_stress",
  "title": "Exam Stress & Study Pressure",
  "question": "Student concern/scenario",
  "answer": "Supportive guidance",
  "tags": ["student wellbeing", "mental health support"],
  "audience": "student/teacher/parent/counsellor",
  "risk_boundary": "escalate_to_human_support_if_severe"
}
```

## Build the RAG index

From the backend folder:

```bash
cd /mnt/d/student_wellbeing_ai/backend
source .venv/bin/activate
python3.10 -m pip install -r requirements.txt
python3.10 -m scripts.build_rag_index
```

This creates:

```text
backend/artifacts/rag_index.joblib
```

## Configure Groq

Create or edit:

```text
backend/.env
```

Add:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-8b-instant
GROQ_TEMPERATURE=0.35
GROQ_MAX_TOKENS=650
RAG_INDEX_PATH=artifacts/rag_index.joblib
```

## Start backend

```bash
python3.10 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Check RAG status

After login, call:

```text
GET /rag/status
```

Expected:

```json
{
  "ready": true,
  "llm_provider": "groq",
  "dataset_name": "custom_student_mental_health_rag_dataset_v1",
  "documents": 252,
  "retrieval": "tfidf_cosine_custom_dataset"
}
```

If `GROQ_API_KEY` is missing, the app still works using a safe template fallback, but the student chat experience will be less natural.

## Chatbot behavior

The student chatbot uses:

1. The student's latest predictive model evaluation
2. Stress/anxiety/risk tier
3. Explainability factors
4. Intervention plan
5. Session-wise memory
6. Retrieved custom RAG passages
7. Groq API for final response generation

The assistant is instructed to avoid diagnosis and to escalate urgent safety concerns to human support.
