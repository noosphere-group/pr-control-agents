from __future__ import annotations

from typing import Any

import pytest
from src.models.schemas import Finding, QAReport, ReviewReport, Verdict


class FakeStructuredLLM:
    """Deterministic stand-in for a ``with_structured_output`` runnable."""

    def __init__(self, result: Any) -> None:
        self._result = result
        self.calls: list[Any] = []

    def invoke(self, input: Any, **kwargs: Any) -> Any:
        self.calls.append(input)
        return self._result


@pytest.fixture
def approved_reviewer() -> ReviewReport:
    return ReviewReport(
        verdict=Verdict.APPROVED,
        summary="Looks good.",
        findings=[
            Finding(
                file="src/app.py",
                line=10,
                severity="low",
                category="style",
                message="Minor naming nit.",
            )
        ],
    )


@pytest.fixture
def rejected_reviewer() -> ReviewReport:
    return ReviewReport(
        verdict=Verdict.CHANGES_REQUESTED,
        summary="Contains a security issue.",
        findings=[
            Finding(
                file="src/app.py",
                severity="critical",
                category="security",
                message="SQL injection via string interpolation.",
            )
        ],
        blocking_issues=["SQL injection"],
    )


@pytest.fixture
def approved_qa() -> QAReport:
    return QAReport(
        verdict=Verdict.APPROVED,
        summary="Tests cover the new behaviour.",
        suggested_tests=[],
    )
