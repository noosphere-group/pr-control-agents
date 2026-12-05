# Using pr-control-agents with other agent services

The project is deliberately **tool- and model-agnostic** at its boundaries. Anything
that can run a shell command, call HTTP, or import Python can drive it, including
Claude Code, OpenAI Codex and Google Antigravity.

## The three interfaces

| Interface | Entry point | Use it for |
| --- | --- | --- |
| CLI | `python -m src.cli review-local` / `review-pr` | Local pre-push gate, called by any agent |
| HTTP | `POST /webhook/github`, `GET /health` | GitHub events / remote services |
| Python | `run_review(...)`, `build_graph(...)` | Embedding in another agent or service |

### CLI contract

```bash
uv run python -m src.cli review-local --base main
```

Exit codes: `0` approved, `1` changes requested, `2` error. That makes it a drop-in
pre-push / pre-commit gate for any agent.

---

## Pattern A — another agent runs the reviewer

Any agent that can execute commands (Claude Code, Codex, Antigravity, etc.) can run the
CLI. Ask it to run `make test` and then `review-local` before declaring a task done, and
to fix anything the reviewer flags.

### Claude Code

- Put the expectation in `CLAUDE.md` (e.g. "before finishing, run `make test` and
  `uv run python -m src.cli review-local --base main`").
- Or bind it to a hook: a command hook that runs the CLI and returns its exit code will
  block the turn when the verdict is `CHANGES_REQUESTED`.
- External command execution must be allowed in your Claude Code permissions.

### OpenAI Codex

- Add the same instructions to `AGENTS.md`; Codex CLI can run the command inside its
  sandbox.
- No special integration is needed, the repository already exposes the CLI.

### Google Antigravity

- Antigravity's agent can run terminal commands, so the CLI works as-is from its
  terminal.
- For a first-class experience, wrap `run_review` as an **MCP tool** (see below) and add
  the server to Antigravity's MCP configuration.

---

## Pattern B — use their models as the reviewer backend

`src/integrations/llm_factory.py` uses `ChatOpenAI`, so **any OpenAI-compatible endpoint**
works. Only the environment variables change (the `OPENCODE_*` names are kept for
backwards compatibility):

| Provider | `OPENCODE_BASE_URL` | Note |
| --- | --- | --- |
| OpenCode Go (default) | `https://opencode.ai/zen/go/v1` | Sends `x-opencode-session` automatically |
| OpenAI | `https://api.openai.com/v1` | `REVIEWER_MODEL=gpt-4.1-mini` etc. |
| OpenRouter | `https://openrouter.ai/api/v1` | Aggregates many vendors |
| Ollama (local) | `http://localhost:11434/v1` | Fully local, `REVIEWER_MODEL=llama3.1` |
| LiteLLM proxy | `http://localhost:4000/v1` | Front any provider, including Claude |

Example with OpenAI:

```dotenv
OPENCODE_API_KEY=sk-...
OPENCODE_BASE_URL=https://api.openai.com/v1
REVIEWER_MODEL=gpt-4.1-mini
QA_MODEL=gpt-4.1-mini
```

The OpenCode session header is only added for `opencode.ai` hosts, so other providers
receive a clean request.

> Anthropic's native API is **not** OpenAI-compatible. To use Claude as the reviewer,
> put a gateway in front (for example LiteLLM) and point `OPENCODE_BASE_URL` at it.

---

## Pattern C — CI / pull requests (no agent install)

The `AI PR Review` and `CI` workflows already run on GitHub. This is the lowest-friction
way to use the network regardless of which IDE or agent you code in.

---

## Optional: expose the graph as an MCP tool

To let an MCP-capable agent (Antigravity, Claude Code, etc.) call the reviewers directly,
wrap the Python API in a small stdio MCP server exposing a `review_diff` tool:

```python
from src.graph.workflow import run_review


def review_diff(diff: str, files: list[str]) -> str:
    state = run_review(diff, files)
    return state["comment_markdown"]
```

Register that server in the agent's MCP configuration; the agent then calls `review_diff`
with a diff and receives the Markdown verdict. This is an example extension, not shipped.

---

## Security notes

- Never run the reviewer over **untrusted** code in a process that holds write tokens or
  secrets: that is the classic *pwn-request* risk. The bundled GitHub workflow isolates
  the secret-less test job from the review job and only reviews same-repo PRs.
- Model-generated Markdown is sanitised before it is posted (mentions, HTML, backticks,
  control characters) and the comment size is bounded.
