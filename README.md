# PR Control Agents

Autonomous multi-agent network that reviews Pull Requests, validates test/QA quality and publishes a consolidated verdict as a GitHub comment.

Built with **LangGraph**, **OpenCode Go** (OpenAI-compatible API) and the **GitHub REST API**.

## Architecture

```mermaid
flowchart LR
    GH[GitHub PR event] --> WH[FastAPI webhook<br/>HMAC verified]
    CLI[Local CLI<br/>git diff] --> G
    WH --> G[LangGraph workflow]
    G --> R[Code Reviewer agent]
    R -->|CHANGES_REQUESTED| F[Finalize]
    R -->|APPROVED| Q[QA Engineer agent]
    Q --> F[Finalize]
    F --> C[Markdown verdict]
    C --> GH
```

The graph is intentionally linear and strict: the **QA agent only runs if the Code
Reviewer approves**, so a security or correctness problem short-circuits the flow.

## Agents

| Agent | Responsibility | Output schema |
| --- | --- | --- |
| Code Reviewer | Bugs, security, weak typing, bad practices | `ReviewReport` |
| QA Engineer | Coverage, edge cases, missing tests | `QAReport` |

All LLM responses use **Pydantic v2 structured outputs**, so the graph always receives
validated objects instead of free text.

## Project layout

```
src/
  agents/          # reviewer.py, qa.py
  graph/           # state.py, workflow.py (LangGraph)
  integrations/    # llm_factory.py, github_client.py
  api/             # FastAPI webhook service
  models/          # Pydantic schemas
  config.py        # typed settings
  reporting.py     # Markdown rendering
tests/             # pytest suite (no network required)
```

## Quickstart

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env      # fill OPENCODE_API_KEY and GITHUB_TOKEN
uv run pytest             # unit tests, no API calls
```

Run a review against a local branch (after the CLI lands):

```bash
uv run python -m src.cli review-local --base main
```

## Configuration

| Variable | Description | Default |
| --- | --- | --- |
| `OPENCODE_API_KEY` | OpenCode Go API key | — |
| `OPENCODE_BASE_URL` | OpenAI-compatible endpoint | `https://opencode.ai/zen/go/v1` |
| `OPENCODE_SESSION` | Stable routing/cache session id | auto |
| `REVIEWER_MODEL` | Model used by the reviewer | `deepseek-v4.1-flash` |
| `QA_MODEL` | Model used by QA | `qwen3.8-flash` |
| `GITHUB_TOKEN` | Token for GitHub REST API | — |
| `GITHUB_WEBHOOK_SECRET` | HMAC secret for webhooks | — |

Secrets are never committed; `.env` is git-ignored.

## Roadmap

Delivered incrementally through the backlog in
[`docs/backlog.md`](docs/backlog.md): project foundation, LLM factory, LangGraph core,
GitHub integration, CI gate, local CLI, FastAPI webhook and Cloud Run deployment.

## License

MIT
