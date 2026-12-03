"""Code Reviewer agent: detects bugs, security issues and weak typing."""

from __future__ import annotations

from typing import Any, Protocol

from langchain_core.messages import HumanMessage, SystemMessage

from src.graph.state import AgentState
from src.models.schemas import ReviewReport


class StructuredLLM(Protocol):
    def invoke(self, input: Any, **kwargs: Any) -> Any: ...


REVIEWER_SYSTEM_PROMPT = """You are a rigorous senior software engineer performing a code review.

Focus on, in this order of importance:
1. Correctness bugs and logic errors.
2. Security vulnerabilities (injection, secrets, unsafe deserialization, SSRF, path traversal).
3. Weak or missing typing and error handling.
4. Performance and maintainability problems.
5. Idiomatic style consistent with the surrounding code.

Rules:
- Only return APPROVED when there are no high or critical issues.
- Any security issue, crash risk, or data-loss risk must be CRITICAL/HIGH and block the merge.
- Be concrete: cite the file and, when possible, the line, and propose a fix.
- Do not invent files or code that are not present in the diff.
- Keep the summary concise (2-4 sentences)."""


def build_reviewer_messages(state: AgentState) -> list[Any]:
    files = state.get("changed_files") or []
    listing = "\n".join(f"- {path}" for path in files) or "- (unknown)"
    diff = state.get("diff") or "(empty diff)"
    human = (
        f"Files changed:\n{listing}\n\n"
        "Review the following unified diff and return a structured report:\n"
        f"```diff\n{diff}\n```"
    )
    return [SystemMessage(content=REVIEWER_SYSTEM_PROMPT), HumanMessage(content=human)]


def _coerce_report(value: Any) -> ReviewReport:
    if isinstance(value, ReviewReport):
        return value
    return ReviewReport.model_validate(value)


def make_reviewer_node(llm: StructuredLLM) -> Any:
    """Create a LangGraph node bound to the given structured LLM."""

    def reviewer_node(state: AgentState) -> dict[str, Any]:
        report = _coerce_report(llm.invoke(build_reviewer_messages(state)))
        return {"reviewer_report": report}

    return reviewer_node
