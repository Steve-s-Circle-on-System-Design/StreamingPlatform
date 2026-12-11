# Database Architecture & Configuration

This document describes the database schema architecture, supported providers, migration workflows, and offline/local persistence setup for **StreamingPlatform**.

## Supported Database Providers

StreamingPlatform uses a provider-agnostic Database Abstraction Layer (DAL) backed by SQLAlchemy 2.0 and Alembic, with provider-specific SQL migrations for engines that require them.

| Provider | `DB_PROVIDER` | Connection & Migration Tool | Engine-Specific Notes |
| :--- | :--- | :--- | :--- |
| **PostgreSQL** | `postgres` | `DATABASE_URL` + Alembic | Native `UUID`, `TIMESTAMPTZ`, and `BOOLEAN` types. Uses standard connection pooling. |
| **Supabase** | `supabase` | `DATABASE_URL` + Alembic | Use the **direct connection** (port `5432`) for Alembic migrations and the **transaction pooler** (port `6543`) for FastAPI runtime with `sslmode=require`. |
| **Local SQLite** | `sqlite` | `SQLITE_DB_PATH` + Alembic | File-backed persistence. `PRAGMA foreign_keys=ON` and `WAL` mode are enabled per connection. Existing database files are never overwritten on restart. |
| **Cloudflare D1** | `d1` | `D1_*` vars + Wrangler CLI | Uses `db/sql/d1/*.sql`. Executed via `wrangler d1 migrations apply <db-name>`. |

---

## Environment Configuration (`.env`)

Configure your active database provider in your `.env` file using one of the options below.

### Option A: Local Persistent SQLite (Default / Offline-Capable)

```dotenv
DB_PROVIDER=sqlite
SQLITE_DB_PATH=./data/streaming_platform.db
```

### Option B: PostgreSQL

```dotenv
DB_PROVIDER=postgres
DATABASE_URL=postgresql+psycopg://postgres:password@localhost:5432/streaming_platform
```

### Option C: Supabase (PostgreSQL)

```dotenv
DB_PROVIDER=supabase
DATABASE_URL=postgresql+psycopg://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
```

### Option D: Cloudflare D1

```dotenv
DB_PROVIDER=d1
D1_ACCOUNT_ID=<cloudflare-account-id>
D1_DATABASE_ID=<d1-database-uuid>
D1_API_TOKEN=<cloudflare-api-token>
```

---

## Running Migrations

### 1. PostgreSQL, Supabase, or Local SQLite (via Alembic)

Alembic is the primary migration tool for direct-connection databases. It automatically detects SQLite and enables `render_as_batch=True` for safe incremental `ALTER TABLE` operations.

```bash
# Apply all pending migrations to a clean or existing database
alembic upgrade head

# Generate a new incremental migration after updating app/db/models.py
alembic revision --autogenerate -m "describe_schema_change"

# Roll back the most recent migration
alembic downgrade -1
```

### 2. Raw SQL Initialization (Without Alembic)

Idempotent SQL scripts are maintained under `db/sql/` for direct database bootstrapping and CI pipelines. These scripts use `CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`, and `ON CONFLICT DO NOTHING` so they never overwrite existing data.

```bash
# PostgreSQL / Supabase
psql "$DATABASE_URL" -f db/sql/postgres/0001_initial_schema.sql

# Local SQLite (creates file if missing; preserves existing data if present)
mkdir -p data && sqlite3 data/streaming_platform.db < db/sql/sqlite/0001_initial_schema.sql
```

### 3. Cloudflare D1 (via Wrangler)

Cloudflare D1 manages transactions and migration history (`d1_migrations`) automatically. Apply the D1-adapted SQL files using Wrangler:

```bash
# Apply to local Wrangler D1 instance
wrangler d1 migrations apply streaming-platform-db --local

# Apply to remote production D1 database
wrangler d1 migrations apply streaming-platform-db --remote
```

---

## Schema Design & Portability Notes

* **Client-Side UUID Primary Keys:** All entities use UUIDs (native `UUID` on PostgreSQL/Supabase, `CHAR(36)`/`TEXT` on SQLite/D1) instead of `SERIAL` or `AUTOINCREMENT`. This keeps keys portable across engines and prevents primary key collisions during future offline synchronization.
* **Portable `CHECK` Constraints:** Enumerated values (such as `visibility`, `processing_status`, and `jobs.status`) are stored as `VARCHAR`/`TEXT` with explicit `CHECK` constraints rather than PostgreSQL-only native `ENUM` types.
* **Separated Video States:** `videos.visibility` (`draft`, `private`, `public`) and `videos.processing_status` (`uploading`, `waiting`, `processing`, `ready`, `failed`) are maintained as separate columns so creators can configure visibility before transcoding finishes without exposing unready videos.
* **Key Indexes:**
  * `videos(owner_id)` for creator studio listings.
  * `videos(visibility, processing_status, published_at)` for public feed queries.
  * `jobs(status)` for background worker polling.
* **Default App Settings:** Initial migrations idempotently seed `app_settings` with `max_upload_bytes` (`314572800`), `max_long_seconds` (`5400`), and `allowed_formats` (`["mp4","webm","mov","mkv"]`) without overwriting admin-modified values.

---

## Offline & Local Persistence Architecture

While full offline synchronization is outside the scope of the initial schema, the database layer is designed to support it without future refactoring:

1. **Configurable Storage Location:** `SQLITE_DB_PATH` lets local, desktop, or edge deployments store the SQLite database file in any persistent directory.
2. **Non-Destructive Initialization:** Startup initialization (`app/db/init_db.py`) creates missing parent directories and runs `alembic upgrade head`, ensuring existing local database files are never recreated, truncated, or overwritten.
3. **Decoupled Sync Boundary:** Application services depend strictly on the `DatabaseProvider` protocol (`app/db/provider.py`). Because all primary keys are UUIDs, timestamps are normalized to UTC, and mutable tables track `updated_at`, a future caching or offline sync layer can wrap `DatabaseProvider` without modifying models, migrations, or repositories.
