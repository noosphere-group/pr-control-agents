"""Integration tests that exercise the graph against the real OpenCode API.

They are skipped by default. Run them explicitly with:

    RUN_INTEGRATION=1 uv run pytest -m integration -v

Requires ``OPENCODE_API_KEY`` in the environment.
"""

from __future__ import annotations

import os

import pytest
from src.config import get_settings
from src.graph.workflow import run_review

_RUN = os.getenv("RUN_INTEGRATION") == "1" and bool(os.getenv("OPENCODE_API_KEY"))

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not _RUN, reason="set RUN_INTEGRATION=1 and OPENCODE_API_KEY to run"),
]

BAD_DIFF = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -0,0 +1,3 @@
+def get_user(conn, name):
+    query = "SELECT * FROM users WHERE name = '" + name + "'"
+    return conn.execute(query).fetchone()
"""

GOOD_DIFF = """diff --git a/math_utils.py b/math_utils.py
--- /dev/null
+++ b/math_utils.py
@@ -0,0 +1,3 @@
+def add(a: int, b: int) -> int:
+    \"\"\"Return the sum of two integers.\"\"\"
+    return a + b
diff --git a/tests/test_math_utils.py b/tests/test_math_utils.py
--- /dev/null
+++ b/tests/test_math_utils.py
@@ -0,0 +1,4 @@
+from math_utils import add
+def test_add() -> None:
+    assert add(2, 3) == 5
+    assert add(-1, 1) == 0
"""


def _settings():
    return get_settings().model_copy(update={"llm_timeout_seconds": 120.0, "llm_max_retries": 1})


def test_rejects_insecure_change() -> None:
    state = run_review(
        BAD_DIFF,
        ["app.py"],
        tests_passed=False,
        tests_summary="no tests found",
        settings=_settings(),
    )

    assert state["final_verdict"] == "CHANGES_REQUESTED"
    assert state.get("qa_report") is None
    severities = {finding.severity.value for finding in state["reviewer_report"].findings}
    assert severities & {"high", "critical"}


def test_approves_clean_tested_change() -> None:
    state = run_review(
        GOOD_DIFF,
        ["math_utils.py", "tests/test_math_utils.py"],
        tests_passed=True,
        tests_summary="2 passed",
        settings=_settings(),
    )

    assert state["qa_report"] is not None
    assert state["final_verdict"] == "APPROVED"
    assert "QA Review" in state["comment_markdown"]
