"""Pydantic v2 schemas shared by the agents and integrations.

These models are the contract for every structured LLM response, so the graph
always receives deterministic, validatable data instead of free-form text.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Verdict(StrEnum):
    APPROVED = "APPROVED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Finding(BaseModel):
    """A single issue detected during code review."""

    file: str = Field(description="Path of the file the finding refers to.")
    line: int | None = Field(default=None, description="Approximate line number, if known.")
    severity: Severity = Field(description="Impact of the finding.")
    category: Literal[
        "bug", "security", "typing", "performance", "style", "maintainability", "other"
    ] = Field(default="other", description="Category of the finding.")
    message: str = Field(description="Concise description of the problem and a suggested fix.")


class ReviewReport(BaseModel):
    """Output produced by the Code Reviewer agent."""

    verdict: Verdict = Field(description="Whether the change is safe to move forward.")
    summary: str = Field(description="Two-to-four sentence high level review summary.")
    findings: list[Finding] = Field(default_factory=list, description="All detected issues.")
    blocking_issues: list[str] = Field(
        default_factory=list,
        description="Issues severe enough to block the merge.",
    )


class TestSuggestion(BaseModel):
    name: str = Field(description="Suggested test name.")
    description: str = Field(description="What the test should assert.")
    rationale: str = Field(default="", description="Why this test matters.")


class QAReport(BaseModel):
    """Output produced by the QA Engineer agent."""

    verdict: Verdict = Field(description="Whether test coverage is acceptable for the change.")
    summary: str = Field(description="Two-to-four sentence QA summary.")
    coverage_concerns: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)
    suggested_tests: list[TestSuggestion] = Field(default_factory=list)


class FinalVerdict(BaseModel):
    """The consolidated outcome returned by the graph."""

    verdict: Verdict
    reviewer: ReviewReport
    qa: QAReport | None = None
    comment_markdown: str = Field(description="Ready-to-post PR comment rendered as Markdown.")
