"""Manual smoke test of the reviewer -> QA graph against the real LLM.

Usage:
    OPENCODE_API_KEY=... uv run python -m scripts.smoke_graph

Runs two scenarios and exits non-zero if the expected verdicts are not met.
"""

from __future__ import annotations

import os
import sys

from src.config import get_settings
from src.graph.workflow import run_review
from src.models.schemas import Verdict

BAD_DIFF = """diff --git a/app.py b/app.py
+def get_user(conn, name):
+    query = "SELECT * FROM users WHERE name = '" + name + "'"
+    return conn.execute(query).fetchone()
"""

GOOD_DIFF = """diff --git a/math_utils.py b/math_utils.py
+def add(a: int, b: int) -> int:
+    \"\"\"Return the sum of two integers.\"\"\"
+    return a + b
diff --git a/tests/test_math_utils.py b/tests/test_math_utils.py
+from math_utils import add
+def test_add() -> None:
+    assert add(2, 3) == 5
+    assert add(-1, 1) == 0
"""


def _settings():
    return get_settings().model_copy(update={"llm_timeout_seconds": 120.0, "llm_max_retries": 1})


def _run(diff: str, files: list[str], passed: bool, summary: str):
    print(f"\n>>> running graph on {len(files)} file(s)...", flush=True)
    state = run_review(
        diff, files, tests_passed=passed, tests_summary=summary, settings=_settings()
    )
    reviewer = state["reviewer_report"]
    qa = state.get("qa_report")
    print(f"    reviewer : {reviewer.verdict} ({len(reviewer.findings)} findings)")
    print(f"    qa       : {qa.verdict if qa else 'skipped'}")
    print(f"    final    : {state['final_verdict']}")
    return state


def main() -> int:
    if not os.getenv("OPENCODE_API_KEY"):
        print("error: set OPENCODE_API_KEY first.", file=sys.stderr)
        return 2

    failures = 0

    print("=" * 60)
    print("SCENARIO 1: SQL injection (expect CHANGES_REQUESTED, QA skipped)")
    print("=" * 60)
    state = _run(BAD_DIFF, ["app.py"], False, "no tests found")
    if state["final_verdict"] != Verdict.CHANGES_REQUESTED.value:
        print("    FAIL: expected CHANGES_REQUESTED")
        failures += 1
    if state.get("qa_report") is not None:
        print("    FAIL: QA should have been skipped")
        failures += 1

    print("\n" + "=" * 60)
    print("SCENARIO 2: clean typed change + tests (expect APPROVED)")
    print("=" * 60)
    state = _run(
        GOOD_DIFF,
        ["math_utils.py", "tests/test_math_utils.py"],
        True,
        "2 passed",
    )
    if state["final_verdict"] != Verdict.APPROVED.value:
        print("    FAIL: expected APPROVED")
        failures += 1
    if state.get("qa_report") is None:
        print("    FAIL: QA should have run")
        failures += 1

    print("\n" + "=" * 60)
    print("RESULT:", "PASS" if failures == 0 else f"FAIL ({failures} checks)")
    print("=" * 60)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
