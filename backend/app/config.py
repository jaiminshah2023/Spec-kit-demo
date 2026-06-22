"""Environment-driven application settings (constitution IV: env config, no secrets in code)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./app.db"

    llm_provider: str = "anthropic"
    anthropic_api_key: str = ""
    anthropic_base_url: str = ""
    extraction_model: str = "claude-sonnet-4-6"
    # Real Claude is used whenever an API key is present. Set LLM_OFFLINE_STUB=true to force the
    # deterministic offline stub even with a key (used by the test suite). With no key, the stub
    # is used automatically regardless of this flag.
    llm_offline_stub: bool = False

    app_role_header: str = "X-Council-Role"

    @property
    def llm_available(self) -> bool:
        return bool(self.anthropic_api_key) and not self.llm_offline_stub


settings = Settings()
