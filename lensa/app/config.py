from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


def _split_csv(value: str) -> tuple[str, ...]:
    return tuple(o.strip() for o in value.split(",") if o.strip())


@dataclass(frozen=True)
class Settings:
    db_path: Path = Path("data/lensa.sqlite")
    magma_url: str = "https://vsi.esdm.go.id/data"
    magma_app_id: str | None = None
    magma_secret_key: str | None = None
    status_max_age_s: int = 900
    daily_soft_limit: int = 4500
    api_rate_limit_per_min: int = 120
    cors_origins: tuple[str, ...] = ("*",)

    @property
    def db_path_str(self) -> str:
        return str(self.db_path)


def get_settings() -> Settings:
    return Settings(
        db_path=Path(os.environ.get("LENSA_DB_PATH", "data/lensa.sqlite")),
        magma_url=os.environ.get("MAGMA_URL", "https://vsi.esdm.go.id/data").rstrip("/"),
        magma_app_id=os.environ.get("MAGMA_APP_ID"),
        magma_secret_key=os.environ.get("MAGMA_SECRET_KEY"),
        status_max_age_s=int(os.environ.get("LENSA_STATUS_MAX_AGE_S", "900")),
        daily_soft_limit=int(os.environ.get("LENSA_DAILY_SOFT_LIMIT", "4500")),
        api_rate_limit_per_min=int(os.environ.get("LENSA_API_RATE_LIMIT_PER_MIN", "120")),
        cors_origins=_split_csv(os.environ.get("LENSA_CORS_ORIGINS", "*")) or ("*",),
    )
