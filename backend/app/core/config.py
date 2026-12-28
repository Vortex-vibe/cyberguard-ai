"""Application settings (env-driven, safe local defaults)."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> parents: core, app, backend, project root
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "CyberGuard AI"
    version: str = "1.0.0"
    environment: str = "development"

    # Default SQLite file lives in backend/ (relative path resolved there).
    database_url: str = "sqlite:///./cyberguard.db"
    redis_url: str | None = None

    jwt_secret: str = "dev-only-change-me-before-production"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 7

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    # Administrator account: environment-only, no hardcoded credentials.
    # Set ADMIN_EMAIL / ADMIN_PASSWORD in the environment (see .env.example).
    # When unset, seed.py skips admin creation entirely.
    admin_email: str | None = None
    admin_password: str | None = None
    rate_limit_per_minute: int = 1000
    anomaly_contamination: float = 0.08

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    use_chroma_rag: bool = False

    model_dir: str | None = None
    report_dir: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_database_url(self) -> str:
        url = self.database_url
        if url.startswith("sqlite:///./") or url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
            rel = url.replace("sqlite:///", "", 1).lstrip("./") if url.startswith("sqlite:///./") else url.replace("sqlite:///", "", 1)
            if rel and rel != ":memory:" and not os.path.isabs(rel):
                return f"sqlite:///{(BACKEND_DIR / rel).as_posix()}"
        return url

    @property
    def model_path(self) -> Path:
        p = Path(self.model_dir) if self.model_dir else PROJECT_ROOT / "trained_models"
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def report_path(self) -> Path:
        p = Path(self.report_dir) if self.report_dir else PROJECT_ROOT / "generated_reports"
        if not p.is_absolute():
            p = (BACKEND_DIR / p).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def dataset_path(self) -> Path:
        p = PROJECT_ROOT / "datasets"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def screenshots_path(self) -> Path:
        return PROJECT_ROOT / "screenshots"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
