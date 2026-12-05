"""Print the LangGraph structure as Mermaid, without calling any API."""

from __future__ import annotations

from src.graph.workflow import build_graph
from src.models.schemas import QAReport, ReviewReport, Verdict


class _Stub:
    def __init__(self, result):
        self._result = result

    def invoke(self, messages, **kwargs):
        return self._result


def main() -> None:
    reviewer = _Stub(ReviewReport(verdict=Verdict.APPROVED, summary="ok"))
    qa = _Stub(QAReport(verdict=Verdict.APPROVED, summary="ok"))
    app = build_graph(reviewer, qa)
    print(app.get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
