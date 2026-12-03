from __future__ import annotations

import pytest
from pydantic import ValidationError
from src.models.schemas import QAReport, ReviewReport, Severity, Verdict


def test_review_report_parses_llm_payload() -> None:
    report = ReviewReport.model_validate(
        {
            "verdict": "APPROVED",
            "summary": "Fine.",
            "findings": [
                {
                    "file": "a.py",
                    "line": 3,
                    "severity": "high",
                    "category": "bug",
                    "message": "Unhandled None.",
                }
            ],
        }
    )
    assert report.verdict is Verdict.APPROVED
    assert report.findings[0].severity is Severity.HIGH


def test_review_report_defaults() -> None:
    report = ReviewReport(verdict=Verdict.APPROVED, summary="ok")
    assert report.findings == []
    assert report.blocking_issues == []


def test_invalid_verdict_rejected() -> None:
    with pytest.raises(ValidationError):
        ReviewReport(verdict="maybe", summary="ok")


def test_qa_report_defaults() -> None:
    report = QAReport(verdict=Verdict.CHANGES_REQUESTED, summary="Needs tests.")
    assert report.coverage_concerns == []
    assert report.suggested_tests == []
