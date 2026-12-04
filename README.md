# StreamingPlatform

## Overview 
A platform for streaming where users can upload and view videos.

## Architectural Overview
| Layer | Technology |
|---|---|
| Web framework | FastAPI |
| Database | PostgreSQL + (SQLite, Cloudflare D1 and Supabase through the database abstraction layer) |
| Migrations | Alembic|
| Authentication | JWT access and refresh tokens, with one session row per device |
| Password hashing | Hashed passwords (library to be decided) |
| Video processing | FFmpeg (via python-ffmpeg) |
| Background jobs | FastAPI BackgroundTasks plus a jobs table |
| File storage | Amazon S3 or Cloudflare R2 |
| Playback | Short-lived signed storage links |
| Config | `.env` for secrets, app_settings table for limits an admin can change |
| API docs | FastAPI built-in docs (`/docs`) |
| Frontend | Web app (framework to be decided) |

## Data Model (To be implemented)

```mermaid
erDiagram
    users ||--o{ videos : owns
    users ||--o{ sessions : "logs in on"
    users ||--|| user_preferences : has
    users ||--o{ upload_sessions : starts
    users ||--o{ app_settings : updates
    users ||--o{ watch_history : watches
    users ||--o{ video_votes : casts
    users ||--o{ share_links : creates
    users ||--o{ reports : files
    users ||--o{ feedback : sends
    users ||--o{ strikes : receives

    videos ||--o{ video_renditions : "has qualities"
    videos ||--o{ jobs : "processed by"
    videos ||--o| upload_sessions : "uploaded through"
    videos ||--o{ subtitles : has
    videos ||--o{ watch_history : "appears in"
    videos ||--o{ video_votes : receives
    videos ||--o{ share_links : "shared through"
    videos ||--o{ reports : receives
    videos ||--o{ feedback : gets

    users {
        uuid id PK
        string name
        string email UK
        string password_hash
        string account_type "user or admin"
        datetime created_at
    }

    sessions {
        uuid id PK
        uuid user_id FK
        string device_name
        string ip_address "never shown to users"
        string location "shown to users"
        datetime created_at
        datetime last_used_at
        datetime revoked_at "null = active"
    }

    user_preferences {
        uuid user_id PK, FK
        string layout "grid or clips"
        string theme
        boolean captions_on
        string explicit_setting "hide, warn or play"
        boolean data_saver
    }

    app_settings {
        string key PK "for example max_upload_bytes"
        string value
        uuid updated_by FK
        datetime updated_at
    }

    videos {
        uuid id PK
        uuid owner_id FK
        string title
        string description
        string visibility "draft, private or public"
        string processing_status "uploading, waiting, processing, ready or failed"
        string failure_reason
        string format
        string video_type "short or long"
        int duration_seconds
        int source_width
        int source_height
        bigint file_size
        boolean is_explicit
        boolean is_gated
        boolean is_removed
        datetime removed_at
        string raw_storage_key
        datetime raw_deleted_at
        string thumbnail_key
        boolean thumbnail_is_custom
        string preview_key "5 to 10 second clip"
        int view_count "cached"
        int like_count "cached"
        int dislike_count "cached, owner only"
        datetime published_at
        datetime created_at
        datetime updated_at
    }

    video_renditions {
        uuid id PK
        uuid video_id FK
        int resolution "480, 720 or 1080"
        string storage_key
        int bitrate
        bigint file_size
        datetime created_at
    }

    jobs {
        uuid id PK
        uuid video_id FK
        string type
        string status "waiting, processing, done or failed"
        int attempts
        int max_attempts
        string last_error
        datetime created_at
        datetime started_at
        datetime finished_at
        datetime updated_at
    }

    upload_sessions {
        uuid id PK
        uuid video_id FK
        uuid user_id FK
        string mime_type
        string file_name
        string file_type
        int parts_completed
        datetime created_at
        datetime updated_at
    }

    watch_history {
        uuid id PK
        uuid user_id FK
        uuid video_id FK
        datetime watched_at
    }

    video_votes {
        uuid user_id PK, FK
        uuid video_id PK, FK
        string value "like or dislike"
    }

    subtitles {
        uuid id PK
        uuid video_id FK
        string language
        string file_type ".srt or .vtt"
        string file_url
    }

    share_links {
        uuid id PK
        uuid video_id FK
        uuid created_by FK
        string code UK
        datetime expires_at "null = never"
        datetime revoked_at
        datetime created_at
    }

    reports {
        uuid id PK
        uuid reporter_id FK
        uuid video_id FK
        string reason
        string status "open, dismissed or actioned"
        datetime created_at
    }

    feedback {
        uuid id PK
        uuid video_id FK
        uuid sender_id FK
        string message
        datetime created_at
    }

    strikes {
        uuid id PK
        uuid user_id FK
        string reason
        datetime expires_at
        datetime created_at
    }
```
