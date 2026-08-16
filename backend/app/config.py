from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "InsightFlow"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"

    # Security
    secret_key: str = "dev-secret-change-me"
    access_token_expire_minutes: int = 60 * 24

    # Database
    database_url: str = "sqlite:///./intelligence.db"

    # AI Provider
    # Values: "rule" (default, no key needed), "openai", "anthropic", "gemini"
    ai_provider: str = "rule"
    user_llm_api_key: str | None = None
    user_llm_base_url: str | None = None
    user_llm_model: str | None = None
    extraction_confidence_threshold: float = 0.6

    # AI reliability & safety (Phase 9)
    ai_retries: int = 3
    ai_retry_backoff_seconds: float = 0.5
    ai_timeout_seconds: int = 60
    ai_max_input_chars: int = 20000
    ai_prompt_injection_protection: bool = True

    # CORS
    cors_origins: str = "*"

    # GitHub integration (Phase 4)
    github_token: str | None = None
    github_repo: str | None = None

    # OAuth (Phase 9): GitHub OAuth app credentials. Empty disables OAuth login.
    oauth_github_client_id: str | None = None
    oauth_github_client_secret: str | None = None

    # OAuth: Google OAuth credentials (Google Cloud OAuth 2.0 client).
    # Empty disables Google sign-in.
    oauth_google_client_id: str | None = None
    oauth_google_client_secret: str | None = None

    # Observability (Phase 9)
    log_json: bool = True
    metrics_enabled: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
