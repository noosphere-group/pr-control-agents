from __future__ import annotations

import pytest
from src.config import Settings
from src.integrations.llm_factory import (
    MissingApiKeyError,
    build_chat_model,
    resolve_model_name,
    structured_model,
)
from src.models.schemas import ReviewReport


def _settings(**kwargs: object) -> Settings:
    base = {"opencode_api_key": "test-key", "opencode_base_url": "https://example.test/v1"}
    base.update(kwargs)
    return Settings(**base)  # type: ignore[arg-type]


def test_resolve_model_name_per_role() -> None:
    settings = _settings(reviewer_model="rev-model", qa_model="qa-model")
    assert resolve_model_name("reviewer", settings) == "rev-model"
    assert resolve_model_name("qa", settings) == "qa-model"


def test_build_chat_model_uses_config() -> None:
    model = build_chat_model("qa", settings=_settings(qa_model="qa-model"))
    assert model.model_name == "qa-model"
    assert model.max_retries == 2


def test_missing_api_key_raises() -> None:
    with pytest.raises(MissingApiKeyError):
        build_chat_model(settings=Settings(opencode_api_key=""))


def test_structured_model_binds_schema() -> None:
    model = structured_model("reviewer", ReviewReport, settings=_settings())
    assert model is not None


def test_sends_session_header_to_opencode() -> None:
    model = build_chat_model(
        "reviewer",
        settings=_settings(opencode_base_url="https://opencode.ai/zen/go/v1"),
    )
    assert "x-opencode-session" in (model.default_headers or {})


def test_omits_session_header_for_other_providers() -> None:
    model = build_chat_model(
        "reviewer",
        settings=_settings(opencode_base_url="https://api.openai.com/v1"),
    )
    assert "x-opencode-session" not in (model.default_headers or {})
