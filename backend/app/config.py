"""Application configuration loaded from environment variables.

A single `settings` instance is imported across the app. Every tunable
parameter lives here so there are no magic numbers scattered in the code.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- App ---
    app_env: str = "development"
    debug: bool = True
    api_title: str = "RepoMind API"

    # --- Datastores ---
    database_url: str = "postgresql+asyncpg://repomind:repomind@localhost:5432/repomind"
    redis_url: str = "redis://localhost:6379/0"

    # --- Auth ---
    jwt_secret: str = "dev-insecure-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7

    # --- Embeddings ---
    embedding_provider: str = "local"  # local | voyage | openai
    embedding_dim: int = 1024
    voyage_api_key: str | None = None
    voyage_model: str = "voyage-code-3"
    openai_api_key: str | None = None
    openai_embedding_model: str = "text-embedding-3-large"

    # --- LLM ---
    llm_provider: str = "local"  # local | anthropic | openai
    anthropic_api_key: str | None = None
    # Default to the current Opus; set ANTHROPIC_MODEL=claude-sonnet-5-5 or
    # claude-haiku-5-5 for cheaper, faster grounded answers.
    anthropic_model: str = "claude-opus-5-5"
    anthropic_effort: str = "medium"  # low | medium | high | xhigh | max
    # OpenAI chat model (reuses OPENAI_API_KEY, shared with the embedder).
    # Override with OPENAI_LLM_MODEL, e.g. gpt-4o, gpt-4.1, o4-mini.
    openai_llm_model: str = "gpt-4o-mini"
    llm_max_tokens: int = 1500

    # --- Ingestion safety ---
    max_repo_mb: int = 200
    clone_timeout_seconds: int = 180
    max_files_per_repo: int = 8000
    allowed_git_hosts: str = "github.com,gitlab.com,bitbucket.org"

    # --- Usage limits ---
    free_tier_max_repos: int = 5
    free_tier_daily_queries: int = 200

    # --- Retrieval tuning ---
    retrieval_vector_k: int = 24
    retrieval_lexical_k: int = 24
    retrieval_final_k: int = 10
    retrieval_graph_neighbors: int = 4
    retrieval_memory_k: int = 3  # top durable memories merged into a grounded answer
    answer_cache_ttl_seconds: int = 300

    # --- CORS ---
    cors_origins: str = "http://localhost:5173,http://localhost:8080"

    @field_validator("embedding_provider", "llm_provider")
    @classmethod
    def _lower(cls, v: str) -> str:
        return v.lower().strip()

    @property
    def is_production(self) -> bool:
        return self.app_env.lower().strip() in ("production", "prod")

    @model_validator(mode="after")
    def _harden_production(self) -> Settings:
        """Fail fast on insecure config in production rather than booting weak.

        A forgeable JWT secret or a wildcard CORS origin are silent, total
        auth bypasses; catching them at startup is cheaper than at incident.
        """
        if not self.is_production:
            return self
        if self.jwt_secret in ("dev-insecure-change-me", "") or len(self.jwt_secret) < 32:
            raise ValueError(
                "JWT_SECRET must be set to a strong value (>=32 chars) in production. "
                "Generate one with `openssl rand -hex 32`."
            )
        if "*" in self.cors_origins_list:
            raise ValueError(
                "CORS_ORIGINS must not be '*' in production (credentials are allowed). "
                "List explicit frontend origins instead."
            )
        if self.debug:
            raise ValueError("DEBUG must be false in production.")
        return self

    @property
    def allowed_git_hosts_list(self) -> list[str]:
        return [h.strip().lower() for h in self.allowed_git_hosts.split(",") if h.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sync_database_url(self) -> str:
        """psycopg-free sync URL for Alembic (uses asyncpg via async engine)."""
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
