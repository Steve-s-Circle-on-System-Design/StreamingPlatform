from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_provider: Literal["postgres", "supabase", "sqlite", "d1"] = "sqlite"
    database_url: Optional[str] = None

    # Configurable persistent storage location for file-backed SQLite
    sqlite_db_path: Path = Path("./data/streaming_platform.db")

    # Cloudflare D1 HTTP API credentials (used when db_provider == "d1")
    d1_account_id: Optional[str] = None
    d1_database_id: Optional[str] = None
    d1_api_token: Optional[str] = None

    @property
    def resolved_database_url(self) -> str:
        if self.db_provider == "sqlite":
            if self.database_url:
                return self.database_url
            abs_path = self.sqlite_db_path.expanduser().resolve()
            return f"sqlite:///{abs_path.as_posix()}"

        if self.db_provider in ("postgres", "supabase"):
            if not self.database_url:
                raise ValueError(f"DATABASE_URL is required when DB_PROVIDER={self.db_provider}")
            return self.database_url

        raise ValueError(
            "Cloudflare D1 uses the HTTP API provider rather than a direct SQLAlchemy URL."
        )


@lru_cache
def get_db_settings() -> DatabaseSettings:
    return DatabaseSettings()