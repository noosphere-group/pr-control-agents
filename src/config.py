"""Centralised, typed configuration loaded from the environment."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    opencode_api_key: str = ""
    opencode_base_url: str = "https://opencode.ai/zen/go/v1"
    opencode_session: str = ""
    reviewer_model: str = "deepseek-v4.1-flash"
    qa_model: str = "qwen3.8-flash"
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 2
    max_diff_chars: int = 24000

    github_token: str = ""
    github_api_url: str = "https://api.github.com"
    github_webhook_secret: str = ""

    log_level: str = "INFO"
    host: str = "0.0.0.0"
    port: int = 8080


@lru_cache
def get_settings() -> Settings:
    return Settings()
