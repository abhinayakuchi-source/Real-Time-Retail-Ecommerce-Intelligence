"""Central, validated configuration loaded from environment variables.

Secrets come only from the environment (.env locally). Nothing is hardcoded.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Mapping, Optional

from dotenv import load_dotenv
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VALID_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
REQUIRED_KEYS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
PLACEHOLDER_PASSWORDS = ("", "change_me")


class ConfigError(Exception):
    """Raised when configuration is missing or invalid."""


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _parse_int(env: Mapping[str, str], key: str, default: Optional[int] = None) -> int:
    raw = str(env.get(key, "")).strip()
    if not raw:
        if default is None:
            raise ConfigError(f"{key} is required")
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{key} must be an integer") from None
    if value <= 0:
        raise ConfigError(f"{key} must be greater than 0")
    return value


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str = field(repr=False)  # never shown in repr/logs
    log_level: str
    log_dir: Path
    data_raw_dir: Path
    db_connect_timeout: int
    fx_api_base_url: str

    @property
    def database_url(self) -> URL:
        """SQLAlchemy URL. URL.create escapes special characters in the password."""
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )


def load_settings(env: Optional[Mapping[str, str]] = None) -> Settings:
    """Build Settings from a mapping (defaults to os.environ). Does not read .env."""
    env = os.environ if env is None else env

    missing = [k for k in REQUIRED_KEYS if not str(env.get(k, "")).strip()]
    if missing:
        raise ConfigError(f"Missing required environment variable(s): {', '.join(missing)}")

    password = str(env["DB_PASSWORD"])
    if password.strip() in PLACEHOLDER_PASSWORDS:
        raise ConfigError("DB_PASSWORD is still a placeholder; set a real password in .env")

    log_level = str(env.get("LOG_LEVEL", "INFO")).strip().upper() or "INFO"
    if log_level not in VALID_LOG_LEVELS:
        raise ConfigError(f"LOG_LEVEL must be one of {', '.join(VALID_LOG_LEVELS)}")

    return Settings(
        db_host=str(env["DB_HOST"]).strip(),
        db_port=_parse_int(env, "DB_PORT"),
        db_name=str(env["DB_NAME"]).strip(),
        db_user=str(env["DB_USER"]).strip(),
        db_password=password,
        log_level=log_level,
        log_dir=_resolve_path(str(env.get("LOG_DIR", "logs")).strip() or "logs"),
        data_raw_dir=_resolve_path(str(env.get("DATA_RAW_DIR", "data/raw")).strip() or "data/raw"),
        db_connect_timeout=_parse_int(env, "DB_CONNECT_TIMEOUT", default=10),
        fx_api_base_url=str(env.get("FX_API_BASE_URL", "")).strip(),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load .env (if present) once, then return cached Settings."""
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    return load_settings()