# Student Portal and Teacher RAG Upgrade

This version adds two separated RAG scenarios.

## Student portal RAG

Students can open the Student Portal and view their latest predicted mental health state from the trained model. The portal shows stress score, anxiety score, risk tier, predicted levels, model explanation factors, trend chart, recommended intervention and a private session based chatbot.

The student chatbot retrieves from records with audience `student` and `all`. It is designed for supportive self understanding, daily coping steps, safe escalation guidance and plain language explanation of the model output.

## Teacher improvement RAG

Teachers can open any assigned student from the Student Directory and use the Teacher improvement chatbot. The teacher chatbot retrieves from records with audience `teacher` and `all`. It focuses on classroom support, parent communication, intervention planning, counsellor escalation, progress monitoring and privacy aware language.

## Custom RAG datasets

The new custom RAG files are stored in `backend/data/rag`.

- `student_mental_health_rag_dataset_v2.jsonl` contains the combined dataset.
- `student_mental_health_rag_dataset_v2.csv` contains the combined dataset in CSV form.
- `student_portal_rag_dataset.jsonl` contains student facing records.
- `student_portal_rag_dataset.csv` contains student facing records in CSV form.
- `teacher_improvement_rag_dataset.jsonl` contains teacher facing records.
- `teacher_improvement_rag_dataset.csv` contains teacher facing records in CSV form.

The combined dataset contains 2660 records. The RAG index stores the audience value and filters retrieval by user role.

## Groq based answer generation

The retrieval is local and fast using TF IDF. The final response is generated through Groq when `GROQ_API_KEY` is available. If the key is missing, the system uses a safe template fallback.

## Rebuild RAG index

Run from the backend folder.

```bash
python3.10 -m scripts.build_rag_index
```

## Run backend

```bash
python3.10 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Run frontend

```bash
npm run dev
```

## Symbol free UI rule

Decorative icon libraries and emoji style symbols were removed from the visible frontend. The UI uses text based navigation and plain labels.
