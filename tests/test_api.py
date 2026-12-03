from __future__ import annotations

import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient
from src.api.main import create_app, verify_signature
from src.config import Settings

SECRET = "test-secret"


def _sign(payload: bytes, secret: str = SECRET) -> str:
    return "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


def _payload(action: str = "opened", number: int = 7) -> dict:
    return {
        "action": action,
        "number": number,
        "repository": {"full_name": "o/r"},
        "pull_request": {"number": number},
    }


@pytest.fixture
def calls() -> list[tuple[str, int]]:
    return []


@pytest.fixture
def client(calls: list[tuple[str, int]]) -> TestClient:
    async def fake_processor(repo: str, number: int) -> None:
        calls.append((repo, number))

    settings = Settings(github_webhook_secret=SECRET)
    return TestClient(create_app(settings=settings, processor=fake_processor))


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_verify_signature_roundtrip() -> None:
    body = b'{"a":1}'
    assert verify_signature(body, _sign(body), SECRET)
    assert not verify_signature(body, _sign(body, "other"), SECRET)
    assert not verify_signature(body, None, SECRET)
    assert not verify_signature(body, _sign(body), "")


def test_valid_webhook_queues_review(client: TestClient, calls: list[tuple[str, int]]) -> None:
    body = json.dumps(_payload()).encode()
    response = client.post(
        "/webhook/github",
        content=body,
        headers={"X-Hub-Signature-256": _sign(body), "X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "accepted"
    assert calls == [("o/r", 7)]


def test_invalid_signature_rejected(client: TestClient, calls: list[tuple[str, int]]) -> None:
    body = json.dumps(_payload()).encode()
    response = client.post(
        "/webhook/github",
        content=body,
        headers={"X-Hub-Signature-256": "sha256=deadbeef", "X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 401
    assert calls == []


def test_missing_signature_rejected(client: TestClient) -> None:
    response = client.post(
        "/webhook/github",
        content=json.dumps(_payload()).encode(),
        headers={"X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 401


def test_irrelevant_action_ignored(client: TestClient, calls: list[tuple[str, int]]) -> None:
    body = json.dumps(_payload(action="closed")).encode()
    response = client.post(
        "/webhook/github",
        content=body,
        headers={"X-Hub-Signature-256": _sign(body), "X-GitHub-Event": "pull_request"},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "ignored"
    assert calls == []


def test_other_event_ignored(client: TestClient, calls: list[tuple[str, int]]) -> None:
    body = json.dumps(_payload()).encode()
    response = client.post(
        "/webhook/github",
        content=body,
        headers={"X-Hub-Signature-256": _sign(body), "X-GitHub-Event": "push"},
    )
    assert response.json()["status"] == "ignored"
    assert calls == []
