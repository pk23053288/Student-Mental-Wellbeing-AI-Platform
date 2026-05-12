"""Build the project-specific Student Mental Health RAG index.

Default dataset:
    backend/data/rag/student_mental_health_rag_dataset_v2.jsonl

Usage:
    python3.10 -m scripts.build_rag_index
    python3.10 -m scripts.build_rag_index --data data/rag/student_mental_health_rag_dataset_v2.jsonl

This script does NOT require Hugging Face or a local LLM. It creates a fast local
TF-IDF retrieval index. The final chatbot answer is generated through Groq in
app/services/rag_chatbot.py when GROQ_API_KEY is configured.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer

DEFAULT_DATA = BACKEND_ROOT / "data" / "rag" / "student_mental_health_rag_dataset_v2.jsonl"
DEFAULT_OUT = BACKEND_ROOT / "artifacts" / "rag_index.joblib"
DATASET_NAME = "custom_student_wellbeing_rag_v2"


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _read_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _load_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"RAG dataset not found: {path}")
    if path.suffix.lower() == ".jsonl":
        return _read_jsonl(path)
    if path.suffix.lower() == ".csv":
        return _read_csv(path)
    raise ValueError("Supported RAG dataset formats: .jsonl and .csv")


def _clean(value: Any) -> str:
    return " ".join(str(value or "").split())


def build_index(data_path: Path, out_path: Path, max_docs: int = 0) -> dict[str, Any]:
    rows = _load_rows(data_path)
    if max_docs and max_docs > 0:
        rows = rows[:max_docs]

    docs: list[dict[str, str]] = []
    for i, row in enumerate(rows):
        question = _clean(row.get("question") or row.get("context") or row.get("prompt"))
        answer = _clean(row.get("answer") or row.get("response") or row.get("completion"))
        title = _clean(row.get("title") or f"Student wellbeing guidance #{i + 1}")
        domain = _clean(row.get("domain") or "student_wellbeing")
        tags = row.get("tags", [])
        if isinstance(tags, list):
            tags_text = ", ".join(map(str, tags))
        else:
            tags_text = str(tags or "")
        if not question or not answer:
            continue
        text = (
            f"Title: {title}\n"
            f"Domain: {domain}\n"
            f"Tags: {tags_text}\n"
            f"Student concern or scenario: {question}\n"
            f"Supportive guidance: {answer}"
        )
        docs.append({
            "id": _clean(row.get("id") or str(i)),
            "title": title,
            "domain": domain,
            "tags": tags_text,
            "question": question,
            "answer": answer,
            "text": text,
            "source": _clean(row.get("source") or DATASET_NAME),
            "audience": _clean(row.get("audience") or "all"),
        })

    if not docs:
        raise RuntimeError("No usable RAG records found. Each row needs question/context and answer/response fields.")

    print(f"Building Student Mental Health RAG index from {data_path}")
    print(f"Documents used: {len(docs)}")
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=1,
        max_features=75000,
        sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform([d["text"] for d in docs])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset_name": DATASET_NAME,
        "source_file": str(data_path),
        "docs": docs,
        "vectorizer": vectorizer,
        "matrix": matrix,
        "count": len(docs),
        "retrieval": "tfidf_cosine_custom_dataset",
        "columns": ["id", "audience", "domain", "title", "question", "answer", "tags"],
    }
    joblib.dump(payload, out_path)
    print(f"Saved RAG index: {out_path}")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(DEFAULT_DATA), help="Path to custom RAG dataset .jsonl or .csv")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output joblib index path")
    parser.add_argument("--max-docs", type=int, default=0, help="0 means use all rows")
    args = parser.parse_args()
    build_index(Path(args.data), Path(args.out), args.max_docs)


if __name__ == "__main__":
    main()
