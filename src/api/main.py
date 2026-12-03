"""FastAPI service exposing a secure GitHub webhook and a health probe."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request, status

from src.config import Settings, get_settings
from src.models.schemas import Verdict

logger = logging.getLogger(__name__)

Processor = Callable[[str, int], Awaitable[None]]
_HANDLED_ACTIONS = {"opened", "synchronize", "reopened"}


def verify_signature(payload: bytes, signature: str | None, secret: str) -> bool:
    """Constant-time verification of GitHub's ``X-Hub-Signature-256`` header."""

    if not secret or not signature or not signature.startswith("sha256="):
        return False
    digest = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", signature)


async def process_pull_request(repo: str, pr_number: int) -> None:
    """Run the agent network for a PR and publish the verdict."""

    from src.graph.workflow import run_review
    from src.integrations.github_client import GitHubClient

    settings = get_settings()
    async with GitHubClient(settings.github_token, settings.github_api_url) as gh:
        pr_diff = await gh.get_pr_diff(repo, pr_number)
        state = await asyncio.to_thread(run_review, pr_diff.combined_diff(), pr_diff.file_paths())
        await gh.post_pr_comment(repo, pr_number, state["comment_markdown"])
        label = (
            "ai-approved"
            if state["final_verdict"] == Verdict.APPROVED.value
            else "changes-requested"
        )
        await gh.set_pr_labels(repo, pr_number, [label])


def create_app(
    settings: Settings | None = None,
    processor: Processor | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    handler: Processor = processor or process_pull_request

    app = FastAPI(title="pr-control-agents", version="0.1.0")

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/webhook/github", status_code=status.HTTP_202_ACCEPTED)
    async def github_webhook(
        request: Request,
        background: BackgroundTasks,
        x_hub_signature_256: str | None = Header(default=None),
        x_github_event: str | None = Header(default=None),
    ) -> dict[str, Any]:
        payload = await request.body()
        if not verify_signature(payload, x_hub_signature_256, settings.github_webhook_secret):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid signature"
            )

        try:
            event = json.loads(payload or b"{}")
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="invalid json") from exc

        if x_github_event != "pull_request" or event.get("action") not in _HANDLED_ACTIONS:
            return {"status": "ignored"}

        repo = (event.get("repository") or {}).get("full_name")
        number = (event.get("pull_request") or {}).get("number") or event.get("number")
        if not repo or not isinstance(number, int):
            return {"status": "ignored"}

        background.add_task(handler, repo, number)
        logger.info("queued review for %s#%s", repo, number)
        return {"status": "accepted", "repo": repo, "pr": number}

    return app


app = create_app()
