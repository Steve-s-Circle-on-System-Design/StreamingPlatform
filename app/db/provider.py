from contextlib import contextmanager
from typing import Iterator, Protocol, Any

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session as DBSession, sessionmaker

from app.db.config import DatabaseSettings


class DatabaseProvider(Protocol):
    """Provider-independent contract consumed by FastAPI dependencies and repositories."""

    @property
    def provider_name(self) -> str: ...

    @contextmanager
    def session(self) -> Iterator[Any]: ...

    def health_check(self) -> bool: ...


class SQLAlchemyProvider:
    """Unified provider for PostgreSQL, Supabase, and persistent file-backed SQLite."""

    def __init__(self, settings: DatabaseSettings) -> None:
        self._settings = settings
        url = settings.resolved_database_url
        connect_args: dict[str, Any] = {}

        if settings.db_provider == "sqlite":
            # Ensure parent directory exists; never delete or overwrite an existing DB file.
            if not settings.database_url:
                settings.sqlite_db_path.expanduser().resolve().parent.mkdir(
                    parents=True, exist_ok=True
                )
            connect_args["check_same_thread"] = False

        self.engine: Engine = create_engine(
            url,
            connect_args=connect_args,
            pool_pre_ping=True,
            future=True,
        )

        if self.engine.dialect.name == "sqlite":
            self._configure_sqlite_pragmas(self.engine)

        self._session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )

    @staticmethod
    def _configure_sqlite_pragmas(engine: Engine) -> None:
        @event.listens_for(engine, "connect")
        def _on_connect(dbapi_connection, _record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
            cursor.execute("PRAGMA busy_timeout=5000;")
            cursor.close()

    @property
    def provider_name(self) -> str:
        return self._settings.db_provider

    @contextmanager
    def session(self) -> Iterator[DBSession]:
        db = self._session_factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def health_check(self) -> bool:
        with self.engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        return True