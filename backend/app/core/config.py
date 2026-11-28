from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    awaaz_env: Literal["development", "test", "production"] = "development"
    awaaz_app_name: str = "AWAAZ"
    awaaz_log_level: str = "INFO"
    awaaz_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/awaaz.db"

    # Storage & Limits
    awaaz_storage_dir: str = "./data/uploads"
    awaaz_max_upload_bytes: int = 15 * 1024 * 1024  # 15 MB
    awaaz_max_pasted_chars: int = 50_000

    # Security
    awaaz_auth_mode: Literal["header_or_demo", "strict_token"] = "header_or_demo"
    awaaz_secret_key: str = "dev-insecure-secret-change-in-production"

    # LLM Provider
    llm_provider: Literal["auto", "openai", "anthropic", "gemini", "fallback"] = "auto"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-latest"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # Embedding Provider
    embedding_provider: Literal["auto", "openai", "gemini", "local_multilingual"] = "auto"
    openai_embedding_model: str = "text-embedding-3-small"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dim: int = 384

    # Voice Providers
    stt_provider: Literal["auto", "gemini", "openai", "deepgram", "fallback"] = "auto"
    tts_provider: Literal["auto", "gemini", "openai", "elevenlabs", "fallback"] = "auto"
    gemini_stt_model: str = "gemini-3.5-transcribe"
    gemini_tts_model: str = "gemini-3.8-flash-lite-tts"
    deepgram_api_key: str = ""
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = "EXAVITQu4vr4xnSDxMaL"

    # Agent Execution Budgets
    agent_max_iterations: int = 6
    agent_max_tool_calls: int = 6
    agent_token_budget: int = 6000
    agent_tool_timeout_seconds: float = 15.0

    @property
    def storage_path(self) -> Path:
        path = Path(self.awaaz_storage_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
