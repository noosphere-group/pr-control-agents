"""Asynchronous client for the GitHub REST API (PR diffs, comments, labels)."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel, Field

DEFAULT_API_URL = "https://api.github.com"
_API_VERSION = "2022-11-28"


class GitHubAPIError(RuntimeError):
    """Raised when the GitHub API returns a non-success status code."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"GitHub API error {status_code}: {message}")
        self.status_code = status_code


class ChangedFile(BaseModel):
    filename: str
    status: str = "modified"
    additions: int = 0
    deletions: int = 0
    patch: str | None = None


class PullRequestDiff(BaseModel):
    repo: str
    number: int
    files: list[ChangedFile] = Field(default_factory=list)

    def file_paths(self) -> list[str]:
        return [file.filename for file in self.files]

    def combined_diff(self) -> str:
        chunks: list[str] = []
        for file in self.files:
            if not file.patch:
                continue
            chunks.append(f"diff --git a/{file.filename} b/{file.filename}")
            chunks.append(f"--- a/{file.filename}")
            chunks.append(f"+++ b/{file.filename}")
            chunks.append(file.patch)
        return "\n".join(chunks)


class GitHubClient:
    """Thin async wrapper over the GitHub REST endpoints we need."""

    def __init__(
        self,
        token: str,
        base_url: str = DEFAULT_API_URL,
        *,
        client: httpx.AsyncClient | None = None,
        timeout: float = 30.0,
    ) -> None:
        if not token:
            raise ValueError("A GitHub token is required.")
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": _API_VERSION,
        }
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"), headers=headers, timeout=timeout
        )

    async def __aenter__(self) -> GitHubClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        response = await self._client.request(method, path, **kwargs)
        if response.status_code >= 400:
            raise GitHubAPIError(response.status_code, response.text[:500])
        return response

    async def get_pr_files(self, repo: str, pr_number: int) -> list[ChangedFile]:
        files: list[ChangedFile] = []
        page = 1
        per_page = 100
        while True:
            response = await self._request(
                "GET",
                f"/repos/{repo}/pulls/{pr_number}/files",
                params={"per_page": per_page, "page": page},
            )
            batch = response.json()
            files.extend(ChangedFile.model_validate(item) for item in batch)
            if len(batch) < per_page:
                break
            page += 1
        return files

    async def get_pr_diff(self, repo: str, pr_number: int) -> PullRequestDiff:
        files = await self.get_pr_files(repo, pr_number)
        return PullRequestDiff(repo=repo, number=pr_number, files=files)

    async def post_pr_comment(self, repo: str, pr_number: int, body: str) -> str:
        response = await self._request(
            "POST",
            f"/repos/{repo}/issues/{pr_number}/comments",
            json={"body": body},
        )
        return response.json().get("html_url", "")

    async def set_pr_labels(self, repo: str, pr_number: int, labels: list[str]) -> list[str]:
        response = await self._request(
            "PUT",
            f"/repos/{repo}/issues/{pr_number}/labels",
            json={"labels": labels},
        )
        return [label["name"] for label in response.json()]
