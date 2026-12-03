"""Shared graph state definition."""

from __future__ import annotations

from typing import TypedDict

from src.models.schemas import QAReport, ReviewReport


class AgentState(TypedDict, total=False):
    """State passed between the reviewer and QA nodes."""

    diff: str
    changed_files: list[str]
    tests_passed: bool | None
    tests_summary: str | None
    reviewer_report: ReviewReport | None
    qa_report: QAReport | None
    final_verdict: str | None
    comment_markdown: str | None
