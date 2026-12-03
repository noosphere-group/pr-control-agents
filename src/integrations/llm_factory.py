"""Factory that builds OpenAI-compatible chat models for the OpenCode Zen API."""

from __future__ import annotations

import uuid
from typing import Any, Literal

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from src.config import Settings, get_settings

ModelRole = Literal["reviewer", "qa"]


class MissingApiKeyError(RuntimeError):
    """Raised when no OpenCode API key is configured."""


_ROLE_FIELD: dict[str, str] = {"reviewer": "reviewer_model", "qa": "qa_model"}


def resolve_model_name(role: ModelRole, settings: Settings) -> str:
    return getattr(settings, _ROLE_FIELD[role])


def build_chat_model(
    role: ModelRole = "reviewer",
    *,
    settings: Settings | None = None,
    session_id: str | None = None,
    **overrides: Any,
) -> ChatOpenAI:
    """Build a ``ChatOpenAI`` client pointed at the OpenCode Go endpoint."""

    settings = settings or get_settings()
    if not settings.opencode_api_key:
        raise MissingApiKeyError(
            "OPENCODE_API_KEY is not set. Copy .env.example to .env and fill it in."
        )

    session = session_id or settings.opencode_session or uuid.uuid4().hex
    headers = {"x-opencode-session": session}
    if "default_headers" in overrides:
        headers = {**headers, **(overrides.pop("default_headers") or {})}

    params: dict[str, Any] = {
        "model": resolve_model_name(role, settings),
        "api_key": settings.opencode_api_key,
        "base_url": settings.opencode_base_url,
        "timeout": settings.llm_timeout_seconds,
        "max_retries": settings.llm_max_retries,
        "temperature": 0,
        "default_headers": headers,
    }
    params.update(overrides)
    return ChatOpenAI(**params)


def structured_model(
    role: ModelRole,
    schema: type[BaseModel],
    *,
    settings: Settings | None = None,
    session_id: str | None = None,
) -> Any:
    """Return a runnable that emits an instance of ``schema``."""

    model = build_chat_model(role, settings=settings, session_id=session_id)
    return model.with_structured_output(schema)
