from dataclasses import dataclass, field
from datetime import datetime
import os
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from dotenv import dotenv_values

from postgres_store import Postgres

BACKEND_DIR = Path(__file__).resolve().parent
KARACHI = ZoneInfo("Asia/Karachi")


def karachi_now() -> datetime:
    return datetime.now(KARACHI)


@dataclass(frozen=True)
class Settings:
    db_path: Path
    data_dir: Path = BACKEND_DIR / "data"
    frontend_origin: str = "http://127.0.0.1:5173"
    allow_direct_frontend: bool = False
    ai_enabled: bool = True
    openai_api_key: str = field(default="", repr=False)
    openai_model: str = "gpt-4o-mini"
    openai_vision_model: str = "gpt-4o-mini"
    database_url: str = field(default="", repr=False)
    hosted: bool = False
    deployment_origins: tuple[str, ...] = ()

    @property
    def database(self) -> Path | Postgres:
        return Postgres(self.database_url) if self.database_url else self.db_path

    @property
    def allowed_origins(self) -> set[str]:
        return {self.frontend_origin, *self.deployment_origins, "http://127.0.0.1:8000"}

    @property
    def allowed_hosts(self) -> list[str]:
        origins = (urlsplit(origin).hostname for origin in self.allowed_origins)
        return sorted({"localhost", "127.0.0.1", *(host for host in origins if host)})


def load_settings() -> Settings:
    values = {**dotenv_values(BACKEND_DIR / ".env", interpolate=False), **os.environ}

    def enabled(name: str, default: str) -> bool:
        return (values.get(name) or default).strip().lower() in {"1", "true", "yes", "on"}

    hosted = enabled("VERCEL", "false")
    domains = ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL")
    origins = tuple(f"https://{values[key]}" for key in domains if hosted and values.get(key))
    frontend_origin = (values.get("FRONTEND_ORIGIN") or (origins[0] if origins else "http://127.0.0.1:5173"))
    return Settings(
        db_path=(BACKEND_DIR / (values.get("DB_PATH") or "data/bijli.sqlite3")).resolve(),
        frontend_origin=frontend_origin.rstrip("/"),
        ai_enabled=enabled("AI_ENABLED", "false" if hosted else "true"),
        allow_direct_frontend=enabled("ALLOW_DIRECT_FRONTEND", "false"),
        openai_api_key=(values.get("OPENAI_API_KEY") or "").strip(),
        openai_model=(values.get("OPENAI_MODEL") or "gpt-4o-mini").strip(),
        openai_vision_model=(values.get("OPENAI_VISION_MODEL") or "gpt-4o-mini").strip(),
        database_url=(values.get("DATABASE_URL") or "").strip(),
        hosted=hosted,
        deployment_origins=origins,
    )
