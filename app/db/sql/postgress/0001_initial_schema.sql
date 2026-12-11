-- Migration: 0001_initial_schema
-- Target: PostgreSQL 14+ / Supabase
-- Idempotent: Safe to run on a clean or existing database without overwriting data.

BEGIN;

CREATE TABLE IF NOT EXISTS schema_migrations (
    version VARCHAR(64) PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    account_type VARCHAR(16) NOT NULL DEFAULT 'user'
        CHECK (account_type IN ('user', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    refresh_token_hash VARCHAR(255),
    device_name VARCHAR(255) NOT NULL,
    ip_address VARCHAR(45),
    location VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_used_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_sessions_user_id
    ON sessions (user_id);
CREATE INDEX IF NOT EXISTS ix_sessions_user_id_revoked_at
    ON sessions (user_id, revoked_at);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    layout VARCHAR(16) NOT NULL DEFAULT 'grid'
        CHECK (layout IN ('grid', 'clips')),
    theme VARCHAR(32) NOT NULL DEFAULT 'system',
    captions_on BOOLEAN NOT NULL DEFAULT FALSE,
    explicit_setting VARCHAR(16) NOT NULL DEFAULT 'warn'
        CHECK (explicit_setting IN ('hide', 'warn', 'play')),
    data_saver BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS videos (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    visibility VARCHAR(16) NOT NULL DEFAULT 'draft'
        CHECK (visibility IN ('public', 'private', 'draft')),
    processing_status VARCHAR(16) NOT NULL DEFAULT 'uploading'
        CHECK (processing_status IN ('uploading', 'waiting', 'processing', 'ready', 'failed')),
    failure_reason TEXT,
    format VARCHAR(32),
    video_type VARCHAR(16)
        CHECK (video_type IS NULL OR video_type IN ('short', 'long')),
    duration_seconds INTEGER CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    source_width INTEGER,
    source_height INTEGER,
    file_size BIGINT CHECK (file_size IS NULL OR file_size >= 0),
    is_explicit BOOLEAN NOT NULL DEFAULT FALSE,
    is_gated BOOLEAN NOT NULL DEFAULT FALSE,
    is_removed BOOLEAN NOT NULL DEFAULT FALSE,
    removed_at TIMESTAMPTZ,
    raw_storage_key VARCHAR(512),
    raw_deleted_at TIMESTAMPTZ,
    thumbnail_key VARCHAR(512),
    thumbnail_is_custom BOOLEAN NOT NULL DEFAULT FALSE,
    preview_key VARCHAR(512),
    preview_count INTEGER NOT NULL DEFAULT 0 CHECK (preview_count >= 0),
    view_count INTEGER NOT NULL DEFAULT 0 CHECK (view_count >= 0),
    like_count INTEGER NOT NULL DEFAULT 0 CHECK (like_count >= 0),
    dislike_count INTEGER NOT NULL DEFAULT 0 CHECK (dislike_count >= 0),
    published_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_videos_owner_id
    ON videos (owner_id);
CREATE INDEX IF NOT EXISTS ix_videos_visibility_status_published
    ON videos (visibility, processing_status, published_at);

CREATE TABLE IF NOT EXISTS video_renditions (
    id UUID PRIMARY KEY,
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    resolution INTEGER NOT NULL CHECK (resolution IN (480, 720, 1080)),
    storage_key VARCHAR(512) NOT NULL UNIQUE,
    bitrate INTEGER NOT NULL CHECK (bitrate > 0),
    file_size BIGINT NOT NULL CHECK (file_size >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_video_renditions_video_id_resolution UNIQUE (video_id, resolution)
);

CREATE INDEX IF NOT EXISTS ix_video_renditions_video_id
    ON video_renditions (video_id);

CREATE TABLE IF NOT EXISTS jobs (
    id UUID PRIMARY KEY,
    video_id UUID NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    type VARCHAR(64) NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'processing', 'done', 'failed')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts INTEGER NOT NULL DEFAULT 3 CHECK (max_attempts >= 1),
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_jobs_status
    ON jobs (status);
CREATE INDEX IF NOT EXISTS ix_jobs_video_id
    ON jobs (video_id);

CREATE TABLE IF NOT EXISTS upload_sessions (
    id UUID PRIMARY KEY,
    video_id UUID NOT NULL UNIQUE REFERENCES videos(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    video_upload VARCHAR(255),
    mime_type VARCHAR(128) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(32) NOT NULL,
    parts_completed INTEGER NOT NULL DEFAULT 0 CHECK (parts_completed >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_upload_sessions_user_id
    ON upload_sessions (user_id);

CREATE TABLE IF NOT EXISTS app_settings (
    key VARCHAR(100) PRIMARY KEY,
    value TEXT NOT NULL,
    updated_by UUID REFERENCES users(id) ON DELETE SET NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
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