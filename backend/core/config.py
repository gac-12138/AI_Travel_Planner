from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(PROJECT_ROOT / ".env")


def _split_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


def _resolve_path(value: str | None, default: Path) -> Path:
    if not value:
        return default

    path = Path(value)
    if path.is_absolute():
        return path
    return (PROJECT_ROOT / path).resolve()


def _first_env(*keys: str, default: str | None = None) -> str | None:
    for key in keys:
        value = os.getenv(key)
        if value:
            return value
    return default


def _first_api_key(value: str | None) -> str | None:
    if not value:
        return None
    key = value.split(",", 1)[0].strip()
    if key.lower().startswith("bearer "):
        key = key[7:].strip()
    return key or None


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "AI Travel Planner API")
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    environment: str = os.getenv("APP_ENV", "development")

    project_root: Path = PROJECT_ROOT
    rag_data_path: Path = field(
        default_factory=lambda: _resolve_path(os.getenv("RAG_DATA_PATH"), PROJECT_ROOT / "json")
    )

    cors_origins: list[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv("CORS_ORIGINS"),
            ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
        )
    )
    cors_origin_regex: str | None = os.getenv(
        "CORS_ORIGIN_REGEX",
        r"^(https?://(localhost|127\.0\.0\.1|\[::1\])(:\d+)?|null)$",
    )

    minimax_api_key: str | None = field(
        default_factory=lambda: _first_api_key(
            _first_env("MINIMAX_API_KEY", "minimax_api_key", "minimax_api_keys")
        )
    )
    minimax_api_base: str = field(
        default_factory=lambda: (
            _first_env("MINIMAX_API_BASE", "MINIMAX_BASE_URL", "minimax_api_base", default="https://api.minimax.chat/v1")
            or "https://api.minimax.chat/v1"
        ).rstrip("/")
    )
    minimax_model: str = os.getenv("MINIMAX_MODEL", os.getenv("minimax_model", "MiniMax-M2.7"))
    minimax_timeout_seconds: float = float(os.getenv("MINIMAX_TIMEOUT_SECONDS", "30"))
    minimax_image_api_base: str = field(
        default_factory=lambda: (
            _first_env(
                "MINIMAX_IMAGE_API_BASE",
                "MINIMAX_IMAGE_BASE_URL",
                "minimax_image_api_base",
                default="https://api.minimaxi.com/v1",
            )
            or "https://api.minimaxi.com/v1"
        ).rstrip("/")
    )
    minimax_image_model: str = os.getenv("MINIMAX_IMAGE_MODEL", os.getenv("minimax_image_model", "image-01"))
    minimax_image_timeout_seconds: float = float(os.getenv("MINIMAX_IMAGE_TIMEOUT_SECONDS", "120"))

    weather_api_key: str | None = field(
        default_factory=lambda: _first_api_key(
            _first_env("WEATHER_API_KEY", "weather_api_key", "weather_api_keys")
        )
    )
    weather_api_base: str = field(
        default_factory=lambda: (
            _first_env("WEATHER_API_BASE", "weather_api_base", "UAPI_BASE_URL", default="https://uapis.cn")
            or "https://uapis.cn"
        ).rstrip("/")
    )
    weather_timeout_seconds: float = float(os.getenv("WEATHER_TIMEOUT_SECONDS", "12"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
