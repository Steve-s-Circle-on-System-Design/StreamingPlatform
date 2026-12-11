"""Initial database schema for StreamingPlatform.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-07 00:00:00+00:00
"""

from alembic import op
import sqlalchemy as sa

from app.db.types import GUID, UTCDateTime

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def _bool_default(value: bool) -> sa.TextClause:
    dialect = op.get_bind().dialect.name
    if dialect == "postgresql":
        return sa.text("true" if value else "false")
    return sa.text("1" if value else "0")


def upgrade() -> None:
    false_default = _bool_default(False)

    op.create_table(
        "users",
        sa.Column("id", GUID(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("account_type", sa.String(16), nullable=False, server_default="user"),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint("account_type IN ('user', 'admin')", name="ck_users_account_type"),
    )

    op.create_table(
        "sessions",
        sa.Column("id", GUID(), primary_key=True, nullable=False),
        sa.Column("user_id", GUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("refresh_token_hash", sa.String(255), nullable=True),
        sa.Column("device_name", sa.String(255), nullable=False),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("last_used_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("revoked_at", UTCDateTime(), nullable=True),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_user_id_revoked_at", "sessions", ["user_id", "revoked_at"])

    op.create_table(
        "user_preferences",
        sa.Column("user_id", GUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("layout", sa.String(16), nullable=False, server_default="grid"),
        sa.Column("theme", sa.String(32), nullable=False, server_default="system"),
        sa.Column("captions_on", sa.Boolean(), nullable=False, server_default=false_default),
        sa.Column("explicit_setting", sa.String(16), nullable=False, server_default="warn"),
        sa.Column("data_saver", sa.Boolean(), nullable=False, server_default=false_default),
        sa.CheckConstraint("layout IN ('grid', 'clips')", name="ck_user_preferences_layout"),
        sa.CheckConstraint(
            "explicit_setting IN ('hide', 'warn', 'play')",
            name="ck_user_preferences_explicit_setting",
        ),
    )

    op.create_table(
        "videos",
        sa.Column("id", GUID(), primary_key=True, nullable=False),
        sa.Column("owner_id", GUID(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("visibility", sa.String(16), nullable=False, server_default="draft"),
        sa.Column("processing_status", sa.String(16), nullable=False, server_default="uploading"),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("format", sa.String(32), nullable=True),
        sa.Column("video_type", sa.String(16), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("source_width", sa.Integer(), nullable=True),
        sa.Column("source_height", sa.Integer(), nullable=True),
        sa.Column("file_size", sa.BigInteger(), nullable=True),
        sa.Column("is_explicit", sa.Boolean(), nullable=False, server_default=false_default),
        sa.Column("is_gated", sa.Boolean(), nullable=False, server_default=false_default),
        sa.Column("is_removed", sa.Boolean(), nullable=False, server_default=false_default),
        sa.Column("removed_at", UTCDateTime(), nullable=True),
        sa.Column("raw_storage_key", sa.String(512), nullable=True),
        sa.Column("raw_deleted_at", UTCDateTime(), nullable=True),
        sa.Column("thumbnail_key", sa.String(512), nullable=True),
        sa.Column("thumbnail_is_custom", sa.Boolean(), nullable=False, server_default=false_default),
        sa.Column("preview_key", sa.String(512), nullable=True),
        sa.Column("preview_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("view_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("like_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("dislike_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("published_at", UTCDateTime(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("visibility IN ('public', 'private', 'draft')", name="ck_videos_visibility"),
        sa.CheckConstraint(
            "processing_status IN ('uploading', 'waiting', 'processing', 'ready', 'failed')",
            name="ck_videos_processing_status",
        ),
        sa.CheckConstraint("video_type IS NULL OR video_type IN ('short', 'long')", name="ck_videos_video_type"),
        sa.CheckConstraint("duration_seconds IS NULL OR duration_seconds >= 0", name="ck_videos_duration_non_negative"),
        sa.CheckConstraint("file_size IS NULL OR file_size >= 0", name="ck_videos_file_size_non_negative"),
        sa.CheckConstraint("preview_count >= 0", name="ck_videos_preview_count_non_negative"),
        sa.CheckConstraint("view_count >= 0", name="ck_videos_view_count_non_negative"),
        sa.CheckConstraint("like_count >= 0", name="ck_videos_like_count_non_negative"),
        sa.CheckConstraint("dislike_count >= 0", name="ck_videos_dislike_count_non_negative"),
    )
    op.create_index("ix_videos_owner_id", "videos", ["owner_id"])
    op.create_index(
        "ix_videos_visibility_status_published",
        "videos",
        ["visibility", "processing_status", "published_at"],
    )

    op.create_table(
        "video_renditions",
        sa.Column("id", GUID(), primary_key=True, nullable=False),
        sa.Column("video_id", GUID(), sa.ForeignKey("videos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resolution", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(512), nullable=False),
        sa.Column("bitrate", sa.Integer(), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("video_id", "resolution", name="uq_video_renditions_video_id_resolution"),
        sa.UniqueConstraint("storage_key", name="uq_video_renditions_storage_key"),
        sa.CheckConstraint("resolution IN (480, 720, 1080)", name="ck_video_renditions_resolution"),
        sa.CheckConstraint("bitrate > 0", name="ck_video_renditions_bitrate_positive"),
        sa.CheckConstraint("file_size >= 0", name="ck_video_renditions_file_size_non_negative"),
    )
    op.create_index("ix_video_renditions_video_id", "video_renditions", ["video_id"])

    op.create_table(
        "jobs",
        sa.Column("id", GUID(), primary_key=True, nullable=False),
        sa.Column("video_id", GUID(), sa.ForeignKey("videos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="waiting"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default=sa.text("3")),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("started_at", UTCDateTime(), nullable=True),
        sa.Column("finished_at", UTCDateTime(), nullable=True),
        sa.Column("updated_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("status IN ('waiting', 'processing', 'done', 'failed')", name="ck_jobs_status"),
        sa.CheckConstraint("attempts >= 0", name="ck_jobs_attempts_non_negative"),
        sa.CheckConstraint("max_attempts >= 1", name="ck_jobs_max_attempts_positive"),
    )
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_video_id", "jobs", ["video_id"])

    op.create_table(
        "upload_sessions",
        sa.Column("id", GUID(), primary_key=True, nullable=False),
        sa.Column("video_id", GUID(), sa.ForeignKey("videos.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", GUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("video_upload", sa.String(255), nullable=True),
        sa.Column("mime_type", sa.String(128), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_type", sa.String(32), nullable=False),
        sa.Column("parts_completed", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("video_id", name="uq_upload_sessions_video_id"),
        sa.CheckConstraint("parts_completed >= 0", name="ck_upload_sessions_parts_completed_non_negative"),
    )
    op.create_index("ix_upload_sessions_user_id", "upload_sessions", ["user_id"])

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(100), primary_key=True, nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_by", GUID(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_at", UTCDateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )

    # Idempotent default settings seed (PostgreSQL 9.5+ and SQLite 3.24+ compatible)
    op.execute(
        sa.text(
            """
            INSERT INTO app_settings (key, value)
            VALUES
                ('max_upload_bytes', '314572800'),
                ('max_long_seconds', '5400'),
                ('allowed_formats', '["mp4","webm","mov","mkv"]')
            ON CONFLICT (key) DO NOTHING
            """
        )
    )


def downgrade() -> None:
    op.drop_table("app_settings")
    op.drop_index("ix_upload_sessions_user_id", table_name="upload_sessions")
    op.drop_table("upload_sessions")
    op.drop_index("ix_jobs_video_id", table_name="jobs")
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_table("jobs")
    op.drop_index("ix_video_renditions_video_id", table_name="video_renditions")
    op.drop_table("video_renditions")
    op.drop_index("ix_videos_visibility_status_published", table_name="videos")
    op.drop_index("ix_videos_owner_id", table_name="videos")
    op.drop_table("videos")
    op.drop_table("user_preferences")
    op.drop_index("ix_sessions_user_id_revoked_at", table_name="sessions")
    op.drop_index("ix_sessions_user_id", table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("users")