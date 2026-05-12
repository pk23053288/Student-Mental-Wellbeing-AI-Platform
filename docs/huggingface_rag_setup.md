# Hugging Face RAG Chatbot Setup

The student chatbot can now use the Hugging Face dataset:

```python
from datasets import load_dataset

ds = load_dataset("Amod/mental_health_counseling_conversations")
```

The project does **not** fine-tune a mental-health model on this data. It uses the dataset as a retrieval knowledge base for RAG so that the student chatbot can retrieve counselor-style question/answer examples and combine them with the student's latest predictive-model evaluation.

## 1. Install dependencies

From the backend folder:

```bash
cd /mnt/d/student_wellbeing_ai/backend
source .venv/bin/activate
python3.10 -m pip install -r requirements.txt
```

## 2. Login to Hugging Face if required

If Hugging Face asks for access/authentication:

```bash
huggingface-cli login
```

or set a token:

```bash
export HF_TOKEN=hf_your_token_here
```

## 3. Build the RAG index

```bash
python3.10 -m scripts.build_rag_index --max-docs 5000
```

This creates:

```text
backend/artifacts/rag_index.joblib
```

For the full dataset, use:

```bash
python3.10 -m scripts.build_rag_index --max-docs 0
```

## 4. Check RAG status

Run the backend:

```bash
python3.10 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then login and call:

```text
GET /rag/status
```

A ready setup returns `ready: true` and shows the dataset name and number of indexed documents.

## 5. How the chatbot uses RAG

For every student message, the chatbot builds a retrieval query using:

- the student's question
- latest stress/anxiety/risk prediction
- explainability factors
- intervention plan
- recent session memory

It retrieves similar counseling Q/A examples from `Amod/mental_health_counseling_conversations`, then produces a supportive response with safety boundaries.

## Safety note

This is an educational support assistant, not a clinical or diagnostic tool. For high-risk or emergency cases, the app should escalate to a qualified counsellor, trusted adult, institutional safeguarding process, or local emergency support.
