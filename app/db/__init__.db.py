from pathlib import Path
from alembic import command
from alembic.config import Config

from app.db.config import DatabaseSettings


def initialize_database(settings: DatabaseSettings, alembic_ini_path: Path = Path("alembic.ini")) -> None:
    """Apply pending migrations safely without recreating or overwriting existing data."""
    if settings.db_provider == "d1":
        # D1 migrations are executed out-of-band via `wrangler d1 migrations apply`.
        return

    if settings.db_provider == "sqlite" and not settings.database_url:
        db_file = settings.sqlite_db_path.expanduser().resolve()
        db_file.parent.mkdir(parents=True, exist_ok=True)
        # Never unlink or overwrite db_file if it already exists.

    alembic_cfg = Config(str(alembic_ini_path))
    alembic_cfg.set_main_option("sqlalchemy.url", settings.resolved_database_url)
    command.upgrade(alembic_cfg, "head")