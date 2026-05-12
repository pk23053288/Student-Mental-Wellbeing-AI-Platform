"""
Deep API smoke and access-control test runner for MindBridge AI.

Start backend first, then run:
    python scripts/deep_test_api.py --base http://localhost:8000

The script uses standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Dict


def request(base: str, method: str, path: str, token: str | None = None, body: dict | None = None) -> tuple[int, Any]:
    data = None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(base.rstrip("/") + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            raw = res.read().decode("utf-8")
            return res.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def login(base: str, email: str, password: str) -> str:
    code, data = request(base, "POST", "/auth/login", body={"email": email, "password": password})
    if code != 200:
        raise RuntimeError(f"Login failed for {email}: {code} {data}")
    return data["access_token"]


def check(name: str, condition: bool, detail: str = "") -> bool:
    status = "PASS" if condition else "FAIL"
    print(f"{status}  {name} {detail}")
    return condition


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    args = parser.parse_args()
    base = args.base
    passed = 0
    total = 0

    def run(name: str, condition: bool, detail: str = ""):
        nonlocal passed, total
        total += 1
        if check(name, condition, detail):
            passed += 1

    code, _ = request(base, "GET", "/health")
    run("backend health", code == 200, f"code {code}")

    code, _ = request(base, "GET", "/dashboard")
    run("unauthenticated dashboard rejected", code == 401, f"code {code}")

    admin = login(base, "admin@example.com", "admin123")
    teacher = login(base, "teacher.cse@example.com", "demo123")
    parent = login(base, "real.parent001@example.com", "demo123")
    student = login(base, "real.student001@example.com", "demo123")

    code, admin_students = request(base, "GET", "/students", admin)
    run("admin can view many students", code == 200 and len(admin_students) >= 20, f"count {len(admin_students) if isinstance(admin_students, list) else 'n/a'}")

    code, teacher_students = request(base, "GET", "/students", teacher)
    only_cse = code == 200 and teacher_students and all(s["department"] == "CSE" for s in teacher_students)
    run("teacher only sees assigned department students", only_cse, f"count {len(teacher_students) if isinstance(teacher_students, list) else 'n/a'}")

    code, parent_students = request(base, "GET", "/students", parent)
    run("parent sees only linked child", code == 200 and len(parent_students) == 1, f"count {len(parent_students) if isinstance(parent_students, list) else 'n/a'}")

    code, student_students = request(base, "GET", "/students", student)
    run("student sees own profile only", code == 200 and len(student_students) == 1, f"count {len(student_students) if isinstance(student_students, list) else 'n/a'}")

    first_id = teacher_students[0]["id"]
    code, latest = request(base, "GET", f"/students/{first_id}/latest", teacher)
    run("teacher can fetch latest model prediction", code == 200 and latest and "risk_tier" in latest, f"risk {latest.get('risk_tier') if isinstance(latest, dict) else 'n/a'}")

    code, alerts = request(base, "GET", "/alerts", teacher)
    run("teacher alerts endpoint works", code == 200 and "alerts" in alerts, f"alerts {len(alerts.get('alerts', [])) if isinstance(alerts, dict) else 'n/a'}")

    code, scenarios = request(base, "GET", "/testing/scenarios", teacher)
    run("teacher can view visible real-case scenarios", code == 200 and scenarios.get("generated_students", 0) > 0, f"visible {scenarios.get('generated_students') if isinstance(scenarios, dict) else 'n/a'}")

    code, chat = request(base, "POST", f"/students/{first_id}/chat", teacher, {"message": "Give me a concise improvement plan for this student", "session_id": None})
    run("teacher RAG chatbot responds", code == 200 and "answer" in chat, f"code {code}")

    code, chat_student = request(base, "POST", f"/students/{student_students[0]['id']}/chat", student, {"message": "Why am I marked high risk and what should I do next", "session_id": None})
    run("student RAG chatbot responds", code == 200 and "answer" in chat_student, f"code {code}")

    print(f"\nResult: {passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
