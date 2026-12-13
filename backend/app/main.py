from __future__ import annotations

import asyncio
import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .gateway import GatewayError, gateway
from .scheduler import scheduler
from .services import arsip_respons, impor_snapshot
from .routers import (
    admin,
    areas,
    cap,
    cek_titik,
    dashboard,
    desa,
    fasilitas,
    feed,
    foto,
    geo,
    ground,
    health,
    ikuti,
    wilayah,
    kajian,
    kata_terlarang,
    kesesuaian,
    lembar,
    peta,
    press,
    quakes,
    rekomendasi,
    status,
    volcanoes,
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Isi tabel kajian/desa/fasilitas yang masih kosong dari arsip tim data.
    await asyncio.to_thread(arsip_respons.muat)
    await asyncio.to_thread(arsip_respons.bongkar_data_arsip)
    await asyncio.to_thread(impor_snapshot.impor)
    scheduler.start()
    yield
    await scheduler.stop()
    await gateway.close()


app = FastAPI(
    title="Lensa MAGMA API",
    version="1.0.0",
    description="Backend resmi Lensa MAGMA: gateway server-side ke MAGMA Open API v2.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOW_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(self)")
    return response


@app.exception_handler(GatewayError)
async def gateway_error_handler(_request: Request, exc: GatewayError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error,
            "message": exc.message,
            "meta": {
                "source": config.SOURCE,
                "disclaimer": config.DISCLAIMER,
            },
        },
    )


for router in (
    health.router,
    status.router,
    volcanoes.router,
    rekomendasi.router,
    feed.router,
    cek_titik.router,
    kajian.router,
    desa.router,
    lembar.router,
    fasilitas.router,
    foto.router,
    kesesuaian.router,
    ground.router,
    quakes.router,
    areas.router,
    dashboard.router,
    cap.router,
    geo.router,
    peta.router,
    press.router,
    kata_terlarang.router,
    ikuti.router,
    wilayah.router,
    admin.router,
):
    app.include_router(router)


# Deploy satu layanan: bila hasil build frontend ada (FRONTEND_DIST), sajikan dari "/".
# Frontend memakai HashRouter, jadi tidak perlu fallback ke index.html.
_FRONTEND_DIST = Path(os.environ.get("FRONTEND_DIST", "")).expanduser() if os.environ.get("FRONTEND_DIST") else None

if _FRONTEND_DIST and (_FRONTEND_DIST / "index.html").is_file():
    # Dipasang paling akhir: rute API di atas tetap diprioritaskan.
    app.mount("/", StaticFiles(directory=_FRONTEND_DIST, html=True), name="frontend")
else:
    @app.get("/", include_in_schema=False)
    async def root() -> dict:
        return {
            "name": "Lensa MAGMA API",
            "ok": True,
            "docs": "/docs",
            "health": "/api/health",
            "source": config.SOURCE,
            "disclaimer": config.DISCLAIMER,
        }
