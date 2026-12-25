from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = "postgresql+psycopg:///twiggy"
    data_dir: Path = BACKEND_DIR.parent / "data"
    trusted_proxy_hops: int = 0
    # An entry may end in ":*" to allow any port.
    allowed_hosts: list[str] = ["localhost:*", "127.0.0.1:*"]
    allowed_origins: list[str] = ["http://localhost:*", "http://127.0.0.1:*"]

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
