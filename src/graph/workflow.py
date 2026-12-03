"""LangGraph workflow wiring the Code Reviewer and QA Engineer agents."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.graph import END, START, StateGraph

from src.agents.qa import make_qa_node
from src.agents.reviewer import StructuredLLM, make_reviewer_node
from src.config import Settings, get_settings
from src.graph.state import AgentState
from src.integrations.llm_factory import structured_model
from src.models.schemas import FinalVerdict, QAReport, ReviewReport, Verdict
from src.reporting import render_comment
from src.utils import truncate_diff


def route_after_reviewer(state: AgentState) -> str:
    """Only run QA when the reviewer approved the change."""

    report = state.get("reviewer_report")
    if report is not None and report.verdict == Verdict.APPROVED:
        return "qa"
    return "finalize"


def _consolidate(state: AgentState) -> FinalVerdict:
    reviewer = state.get("reviewer_report")
    qa = state.get("qa_report")

    if reviewer is None or reviewer.verdict == Verdict.CHANGES_REQUESTED:
        overall = Verdict.CHANGES_REQUESTED
    elif qa is not None and qa.verdict == Verdict.CHANGES_REQUESTED:
        overall = Verdict.CHANGES_REQUESTED
    else:
        overall = Verdict.APPROVED

    return FinalVerdict(
        verdict=overall,
        reviewer=reviewer
        or ReviewReport(verdict=Verdict.CHANGES_REQUESTED, summary="No reviewer report."),
        qa=qa,
        comment_markdown=render_comment(reviewer, qa, overall),
    )


def make_finalize_node() -> Any:
    def finalize_node(state: AgentState) -> dict[str, Any]:
        result = _consolidate(state)
        return {
            "final_verdict": result.verdict.value,
            "comment_markdown": result.comment_markdown,
        }

    return finalize_node


def build_graph(reviewer_llm: StructuredLLM, qa_llm: StructuredLLM) -> Any:
    """Compile the Reviewer -> QA graph with injected LLM runnables."""

    builder = StateGraph(AgentState)
    builder.add_node("reviewer", make_reviewer_node(reviewer_llm))
    builder.add_node("qa", make_qa_node(qa_llm))
    builder.add_node("finalize", make_finalize_node())

    builder.add_edge(START, "reviewer")
    builder.add_conditional_edges(
        "reviewer",
        route_after_reviewer,
        {"qa": "qa", "finalize": "finalize"},
    )
    builder.add_edge("qa", "finalize")
    builder.add_edge("finalize", END)
    return builder.compile()


def build_default_graph(settings: Settings | None = None) -> Any:
    """Build the graph using models resolved from configuration."""

    settings = settings or get_settings()
    session_id = settings.opencode_session or uuid.uuid4().hex
    reviewer_llm = structured_model(
        "reviewer", ReviewReport, settings=settings, session_id=session_id
    )
    qa_llm = structured_model("qa", QAReport, settings=settings, session_id=session_id)
    return build_graph(reviewer_llm, qa_llm)


def run_review(
    diff: str,
    changed_files: list[str] | None = None,
    *,
    tests_passed: bool | None = None,
    tests_summary: str | None = None,
    settings: Settings | None = None,
    graph: Any | None = None,
) -> AgentState:
    """Run a full review and return the resulting state."""

    app = graph or build_default_graph(settings)
    settings = settings or get_settings()
    initial: AgentState = {
        "diff": truncate_diff(diff, settings.max_diff_chars),
        "changed_files": changed_files or [],
        "tests_passed": tests_passed,
        "tests_summary": tests_summary,
    }
    return app.invoke(initial)
