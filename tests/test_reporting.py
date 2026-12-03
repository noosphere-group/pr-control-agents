from __future__ import annotations

from src.models.schemas import Finding, QAReport, ReviewReport, Verdict
from src.reporting import render_comment, render_terminal_summary


def test_render_comment_includes_tables_and_verdict() -> None:
    reviewer = ReviewReport(
        verdict=Verdict.CHANGES_REQUESTED,
        summary="Security problem.",
        findings=[
            Finding(
                file="app.py",
                line=5,
                severity="critical",
                category="security",
                message="Hardcoded secret.",
            )
        ],
        blocking_issues=["Hardcoded secret"],
    )
    comment = render_comment(reviewer, None, Verdict.CHANGES_REQUESTED)

    assert "Automated PR Review" in comment
    assert "CHANGES_REQUESTED" in comment
    assert "`app.py:5`" in comment
    assert "Hardcoded secret" in comment


def test_render_comment_with_qa_section() -> None:
    reviewer = ReviewReport(verdict=Verdict.APPROVED, summary="ok")
    qa = QAReport(
        verdict=Verdict.APPROVED,
        summary="covered",
        suggested_tests=[],
    )
    comment = render_comment(reviewer, qa, Verdict.APPROVED)
    assert "Code Review" in comment
    assert "QA Review" in comment


def test_terminal_summary() -> None:
    out = render_terminal_summary(Verdict.APPROVED, "body")
    assert "FINAL VERDICT: APPROVED" in out
    assert "body" in out
