from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg:///twiggy"
    data_dir: Path = BACKEND_DIR.parent / "data"
    trusted_proxy_hops: int = 0
    # Public addresses of this server. Local ones always work.
    allowed_hosts: list[str] = []
    allowed_origins: list[str] = ["http://localhost:*", "http://127.0.0.1:*"]

    gemini_api_key: SecretStr | None = None
    groq_api_key: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    # Tried in order, each written as provider:model.
    llm_targets: list[str] = [
        "gemini:gemini-3.5-flash-lite",
        "gemini:gemini-3.1-flash-lite",
        "groq:openai/gpt-oss-120b",
        "groq:qwen/qwen3.8-27b",
        "openrouter:z-ai/glm-5.3:free",
    ]

    # Counted over the last 24 hours, to protect the free LLM allowance.
    chat_messages_per_user: int = 60
    chat_messages_overall: int = 1000

    placed_seconds: int = 30
    accepted_seconds: int = 30
    preparing_seconds: int = 60
    out_for_delivery_seconds: int = 60

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        """Hosts such as Neon hand out plain postgres:// URLs."""
        _, separator, rest = url.partition("://")
        return f"postgresql+psycopg{separator}{rest}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
