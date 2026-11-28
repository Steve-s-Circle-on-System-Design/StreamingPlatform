import re
from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings
from app.exceptions import (
    NoDatabaseModeError,
    UnsupportedDatabaseProviderError,
)


def normalize_postgres_url(url: str) -> str:
    return re.sub(
        r"^postgres(?:ql)?://",
        "postgresql+asyncpg://",
        url,
    )


def normalize_sqlite_url(url: str) -> str:
    return re.sub(
        r"^sqlite://",
        "sqlite+aiosqlite://",
        url,
    )


def create_database_engine(
    database_provider: str,
    database_url: str | None = None,
    database_mode: str | None = None,
    *,
    connect_args: dict[str, Any] | None = None,
) -> AsyncEngine:

    provider = database_provider.strip().lower()
    mode = database_mode.strip().lower() if database_mode else None

    if provider in ("postgresql", "postgres", "supabase", "neon"):
        if not database_url:
            raise ValueError("PostgreSQL database URL is required")

        db_url = normalize_postgres_url(database_url)

        if not db_url.startswith("postgresql+asyncpg://"):
            raise ValueError("Invalid PostgreSQL connection URL")

    elif provider == "sqlite":
        if not mode:
            raise NoDatabaseModeError()

        if mode == "memory":
            db_url = "sqlite+aiosqlite:///:memory:"

        elif mode == "file":
            if not database_url:
                raise ValueError("SQLite database URL is required")

            db_url = normalize_sqlite_url(database_url)

            if not db_url.startswith("sqlite+aiosqlite:///"):
                raise ValueError("Invalid SQLite connection URL")

            if db_url == "sqlite+aiosqlite:///:memory:":
                raise ValueError("File mode requires a file-based URL")

        else:
            raise ValueError(f"Unsupported SQLite mode: {mode}")

    else:
        raise UnsupportedDatabaseProviderError(provider)

    return create_async_engine(
        db_url,
        echo=False,
        connect_args=connect_args or {},
    )


engine = create_database_engine(
    database_provider=settings.DATABASE_PROVIDER,
    database_url=settings.DATABASE_URL,
    database_mode=settings.DATABASE_MODE,
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
