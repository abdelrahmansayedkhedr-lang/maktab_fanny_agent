# -*- coding: utf-8 -*-
"""ERTH v8 Configuration using pydantic-settings."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
LEGACY_DIR = REPO_ROOT / "maktab_fanny_agent_v3"
BACKEND_DIR = REPO_ROOT / "backend"
DATA_DIR = BACKEND_DIR / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ERTH v8 API"
    app_version: str = "8.0.0"
    api_prefix: str = "/api/v1"
    debug: bool = False

    database_url: str = f"sqlite:///{(DATA_DIR / 'erth.db').as_posix()}"
    master_key: str = ""  # Optional base64 Fernet key; auto-generated in data/.master.key if empty
    lan_token: str = ""   # Optional LAN bearer token when exposing on Wi-Fi
    tunnel_url: str = ""  # Optional public HTTPS tunnel URL for cloud agents
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://127.0.0.1:8765,http://localhost:8765"

    # Auth / SMTP / Google OAuth
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_from: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://127.0.0.1:8000/api/v1/auth/google/callback"

    session_ttl_seconds: int = 60 * 60 * 24 * 30  # 30 days
    otp_ttl_seconds: int = 60 * 10                # 10 minutes
    pairing_ttl_seconds: int = 60 * 60            # 1 hour

    upload_dir: Path = DATA_DIR / "uploads"
    output_dir: Path = DATA_DIR / "output"
    legacy_dir: Path = LEGACY_DIR

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.output_dir.mkdir(parents=True, exist_ok=True)
