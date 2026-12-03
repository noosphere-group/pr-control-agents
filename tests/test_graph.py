from __future__ import annotations

from src.graph.state import AgentState
from src.graph.workflow import build_graph, route_after_reviewer
from src.models.schemas import QAReport, ReviewReport, Verdict

from tests.conftest import FakeStructuredLLM


def _run(state: AgentState, reviewer, qa):
    app = build_graph(FakeStructuredLLM(reviewer), FakeStructuredLLM(qa))
    return app.invoke(state)


def test_approved_path_runs_qa(approved_reviewer, approved_qa) -> None:
    qa_llm = FakeStructuredLLM(approved_qa)
    reviewer_llm = FakeStructuredLLM(approved_reviewer)
    app = build_graph(reviewer_llm, qa_llm)
    result = app.invoke({"diff": "diff --git a/x", "changed_files": ["x.py"]})

    assert result["final_verdict"] == Verdict.APPROVED.value
    assert result["qa_report"] is not None
    assert len(qa_llm.calls) == 1
    assert "Code Review" in result["comment_markdown"]
    assert "QA Review" in result["comment_markdown"]


def test_rejected_reviewer_skips_qa(rejected_reviewer, approved_qa) -> None:
    qa_llm = FakeStructuredLLM(approved_qa)
    app = build_graph(FakeStructuredLLM(rejected_reviewer), qa_llm)
    result = app.invoke({"diff": "diff", "changed_files": ["x.py"]})

    assert result["final_verdict"] == Verdict.CHANGES_REQUESTED.value
    assert result.get("qa_report") is None
    assert qa_llm.calls == []
    assert "QA Review" not in result["comment_markdown"]


def test_qa_can_block_approved_reviewer(approved_reviewer) -> None:
    qa_block = QAReport(verdict=Verdict.CHANGES_REQUESTED, summary="No tests.")
    app = build_graph(FakeStructuredLLM(approved_reviewer), FakeStructuredLLM(qa_block))
    result = app.invoke({"diff": "diff", "changed_files": ["x.py"]})

    assert result["final_verdict"] == Verdict.CHANGES_REQUESTED.value


def test_route_after_reviewer() -> None:
    approved = ReviewReport(verdict=Verdict.APPROVED, summary="ok")
    rejected = ReviewReport(verdict=Verdict.CHANGES_REQUESTED, summary="no")
    assert route_after_reviewer({"reviewer_report": approved}) == "qa"
    assert route_after_reviewer({"reviewer_report": rejected}) == "finalize"
    assert route_after_reviewer({}) == "finalize"
