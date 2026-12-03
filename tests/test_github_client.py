from __future__ import annotations

import json

import httpx
import pytest
import respx
from src.integrations.github_client import GitHubAPIError, GitHubClient

FILES = [
    {
        "filename": "src/app.py",
        "status": "modified",
        "additions": 2,
        "deletions": 1,
        "patch": "@@ -1 +1,2 @@\n-x = 1\n+x = 1\n+y = 2",
    },
    {"filename": "assets/logo.png", "status": "added", "additions": 0, "deletions": 0},
]


async def test_get_pr_diff_builds_combined_diff() -> None:
    with respx.mock(base_url="https://api.github.com") as mock:
        route = mock.get("/repos/o/r/pulls/5/files").mock(
            return_value=httpx.Response(200, json=FILES)
        )
        async with GitHubClient(token="t") as gh:
            diff = await gh.get_pr_diff("o/r", 5)
        assert route.called

    assert diff.file_paths() == ["src/app.py", "assets/logo.png"]
    combined = diff.combined_diff()
    assert "diff --git a/src/app.py b/src/app.py" in combined
    assert "assets/logo.png" not in combined


async def test_get_pr_files_paginates() -> None:
    page_one = [dict(FILES[0], filename=f"f{i}.py") for i in range(100)]
    page_two = [dict(FILES[0], filename="last.py")]
    with respx.mock(base_url="https://api.github.com") as mock:
        mock.get("/repos/o/r/pulls/7/files").mock(
            side_effect=[httpx.Response(200, json=page_one), httpx.Response(200, json=page_two)]
        )
        async with GitHubClient(token="t") as gh:
            files = await gh.get_pr_files("o/r", 7)

    assert len(files) == 101
    assert files[-1].filename == "last.py"


async def test_post_pr_comment() -> None:
    with respx.mock(base_url="https://api.github.com") as mock:
        route = mock.post("/repos/o/r/issues/5/comments").mock(
            return_value=httpx.Response(201, json={"html_url": "https://example/comment"})
        )
        async with GitHubClient(token="t") as gh:
            url = await gh.post_pr_comment("o/r", 5, "hello")
        assert json.loads(route.calls.last.request.content) == {"body": "hello"}

    assert url == "https://example/comment"


async def test_set_pr_labels() -> None:
    with respx.mock(base_url="https://api.github.com") as mock:
        route = mock.put("/repos/o/r/issues/5/labels").mock(
            return_value=httpx.Response(200, json=[{"name": "ai-approved"}])
        )
        async with GitHubClient(token="t") as gh:
            labels = await gh.set_pr_labels("o/r", 5, ["ai-approved"])
        assert json.loads(route.calls.last.request.content) == {"labels": ["ai-approved"]}

    assert labels == ["ai-approved"]


async def test_error_raises() -> None:
    with respx.mock(base_url="https://api.github.com") as mock:
        mock.get("/repos/o/r/pulls/9/files").mock(return_value=httpx.Response(404, text="nope"))
        async with GitHubClient(token="t") as gh:
            with pytest.raises(GitHubAPIError) as exc:
                await gh.get_pr_diff("o/r", 9)
    assert exc.value.status_code == 404


def test_requires_token() -> None:
    with pytest.raises(ValueError):
        GitHubClient(token="")
