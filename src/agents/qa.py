"""QA Engineer agent: evaluates coverage, edge cases and missing tests."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from src.agents.reviewer import StructuredLLM
from src.graph.state import AgentState
from src.models.schemas import QAReport, ReviewReport

QA_SYSTEM_PROMPT = """You are a meticulous QA engineer reviewing a pull request.

Given the diff, the reviewer report and the test outcome, evaluate:
1. Whether the change is covered by meaningful automated tests.
2. Edge cases and failure modes that are not tested yet.
3. Regressions the change could introduce.
4. Test quality (assertions, determinism, isolation).

Rules:
- Return APPROVED when existing or newly added tests adequately cover the change.
- Return CHANGES_REQUESTED when important behaviour is untested, tests are flaky, or the
  test suite is failing.
- If the test suite failed, the verdict must be CHANGES_REQUESTED.
- Suggest concrete, named tests with a one-line description and rationale.
- Keep the summary concise (2-4 sentences)."""


def _format_reviewer(report: ReviewReport | None) -> str:
    if report is None:
        return "(no reviewer report)"
    findings = (
        "\n".join(f"- [{f.severity}] {f.file}: {f.message}" for f in report.findings)
        or "- (no findings)"
    )
    return f"Verdict: {report.verdict}\nSummary: {report.summary}\nFindings:\n{findings}"


def build_qa_messages(state: AgentState) -> list[Any]:
    files = state.get("changed_files") or []
    listing = "\n".join(f"- {path}" for path in files) or "- (unknown)"
    diff = state.get("diff") or "(empty diff)"
    tests_passed = state.get("tests_passed")
    tests_summary = state.get("tests_summary") or "(no test output provided)"
    status = "unknown" if tests_passed is None else ("passed" if tests_passed else "failed")
    human = (
        f"Files changed:\n{listing}\n\n"
        f"Test suite status: {status}\n"
        f"Test output:\n{tests_summary}\n\n"
        f"Reviewer report:\n{_format_reviewer(state.get('reviewer_report'))}\n\n"
        "Review the following unified diff and return a structured QA report:\n"
        f"```diff\n{diff}\n```"
    )
    return [SystemMessage(content=QA_SYSTEM_PROMPT), HumanMessage(content=human)]


def _coerce_report(value: Any) -> QAReport:
    if isinstance(value, QAReport):
        return value
    return QAReport.model_validate(value)


def make_qa_node(llm: StructuredLLM) -> Any:
    """Create the QA LangGraph node bound to the given structured LLM."""

    def qa_node(state: AgentState) -> dict[str, Any]:
        report = _coerce_report(llm.invoke(build_qa_messages(state)))
        return {"qa_report": report}

    return qa_node
