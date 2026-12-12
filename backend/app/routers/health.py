from __future__ import annotations

from fastapi import APIRouter

from .. import config
from ..gateway import gateway
from ..scheduler import scheduler

router = APIRouter(prefix="/api", tags=["meta"])


@router.get("/health")
async def health() -> dict:
    return {
        "ok": True,
        "source": config.SOURCE,
        "disclaimer": config.DISCLAIMER,
        "derivedLabel": config.DERIVED_LABEL,
        "baseUrl": config.MAGMA_BASE_URL,
        "throttlePerMinute": config.THROTTLE_PER_MINUTE,
        "dailyLimit": config.DAILY_LIMIT,
        "auth": gateway.token_status(),
        "scheduler": scheduler.status(),
    }


@router.get("/meta")
async def meta() -> dict:
    return {
        "source": config.SOURCE,
        "disclaimer": config.DISCLAIMER,
        "derivedLabel": config.DERIVED_LABEL,
        "auth": gateway.token_status(),
    }
