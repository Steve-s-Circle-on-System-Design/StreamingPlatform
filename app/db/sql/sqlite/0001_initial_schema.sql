-- Migration: 0001_initial_schema
-- Target: SQLite 3.24+ (Local persistent file-backed database)

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    account_type TEXT NOT NULL DEFAULT 'user'
        CHECK (account_type IN ('user', 'admin')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    refresh_token_hash TEXT,
    device_name TEXT NOT NULL,
    ip_address TEXT,
    location TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    last_used_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    revoked_at TEXT
);

CREATE INDEX IF NOT EXISTS ix_sessions_user_id
    ON sessions (user_id);
CREATE INDEX IF NOT EXISTS ix_sessions_user_id_revoked_at
    ON sessions (user_id, revoked_at);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    layout TEXT NOT NULL DEFAULT 'grid'
        CHECK (layout IN ('grid', 'clips')),
    theme TEXT NOT NULL DEFAULT 'system',
    captions_on INTEGER NOT NULL DEFAULT 0 CHECK (captions_on IN (0, 1)),
    explicit_setting TEXT NOT NULL DEFAULT 'warn'
        CHECK (explicit_setting IN ('hide', 'warn', 'play')),
    data_saver INTEGER NOT NULL DEFAULT 0 CHECK (data_saver IN (0, 1))
);

CREATE TABLE IF NOT EXISTS videos (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    title TEXT NOT NULL,
    description TEXT,
    visibility TEXT NOT NULL DEFAULT 'draft'
        CHECK (visibility IN ('public', 'private', 'draft')),
    processing_status TEXT NOT NULL DEFAULT 'uploading'
        CHECK (processing_status IN ('uploading', 'waiting', 'processing', 'ready', 'failed')),
    failure_reason TEXT,
    format TEXT,
    video_type TEXT CHECK (video_type IS NULL OR video_type IN ('short', 'long')),
    duration_seconds INTEGER CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    source_width INTEGER,
    source_height INTEGER,
    file_size INTEGER CHECK (file_size IS NULL OR file_size >= 0),
    is_explicit INTEGER NOT NULL DEFAULT 0 CHECK (is_explicit IN (0, 1)),
    is_gated INTEGER NOT NULL DEFAULT 0 CHECK (is_gated IN (0, 1)),
    is_removed INTEGER NOT NULL DEFAULT 0 CHECK (is_removed IN (0, 1)),
    removed_at TEXT,
    raw_storage_key TEXT,
    raw_deleted_at TEXT,
    thumbnail_key TEXT,
    thumbnail_is_custom INTEGER NOT NULL DEFAULT 0 CHECK (thumbnail_is_custom IN (0, 1)),
    preview_key TEXT,
    preview_count INTEGER NOT NULL DEFAULT 0 CHECK (preview_count >= 0),
    view_count INTEGER NOT NULL DEFAULT 0 CHECK (view_count >= 0),
    like_count INTEGER NOT NULL DEFAULT 0 CHECK (like_count >= 0),
    dislike_count INTEGER NOT NULL DEFAULT 0 CHECK (dislike_count >= 0),
    published_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS ix_videos_owner_id
    ON videos (owner_id);
CREATE INDEX IF NOT EXISTS ix_videos_visibility_status_published
    ON videos (visibility, processing_status, published_at);

CREATE TABLE IF NOT EXISTS video_renditions (
    id TEXT PRIMARY KEY,
    video_id TEXT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    resolution INTEGER NOT NULL CHECK (resolution IN (480, 720, 1080)),
    storage_key TEXT NOT NULL UNIQUE,
    bitrate INTEGER NOT NULL CHECK (bitrate > 0),
    file_size INTEGER NOT NULL CHECK (file_size >= 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (video_id, resolution)
);

CREATE INDEX IF NOT EXISTS ix_video_renditions_video_id
    ON video_renditions (video_id);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    video_id TEXT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'processing', 'done', 'failed')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts INTEGER NOT NULL DEFAULT 3 CHECK (max_attempts >= 1),
    last_error TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    started_at TEXT,
    finished_at TEXT,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS ix_jobs_status
    ON jobs (status);
CREATE INDEX IF NOT EXISTS ix_jobs_video_id
    ON jobs (video_id);

CREATE TABLE IF NOT EXISTS upload_sessions (
    id TEXT PRIMARY KEY,
    video_id TEXT NOT NULL UNIQUE REFERENCES videos(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    video_upload TEXT,
    mime_type TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_type TEXT NOT NULL,
    parts_completed INTEGER NOT NULL DEFAULT 0 CHECK (parts_completed >= 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS ix_upload_sessions_user_id
    ON upload_sessions (user_id);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_by TEXT REFERENCES users(id) ON DELETE SET NULL,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

INSERT INTO app_settings (key, value) VALUES
    ('max_upload_bytes', '314572800'),
    ('max_long_seconds', '5400'),
    ('allowed_formats', '["mp4","webm","mov","mkv"]')
ON CONFLICT (key) DO NOTHING;

INSERT INTO schema_migrations (version)
VALUES ('0001_initial_schema')
ON CONFLICT (version) DO NOTHING;

COMMIT;