from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .db import connect
from .errors import ApiError, error_response
from .routers import api, ground_movement, health, lembar_desa, meta, peta, regions, reports, volcanoes

settings = get_settings()

app = FastAPI(
    title="Lensa MAGMA API",
    version="0.2.0",
    description=(
        "API backend Lensa MAGMA. Menyajikan data resmi MAGMA PVMBG yang sudah diambil ke database lokal. "
        "Aplikasi ini bukan kanal peringatan resmi PVMBG."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit_api(request: Request, call_next):
    # Batasi hanya endpoint API (bukan /docs/openapi).
    path = request.url.path
    if path.startswith("/api/") or path.startswith("/feed/"):
        ip = (request.client.host if request.client else "unknown") or "unknown"
        now = time.monotonic()
        window = 60.0
        limit = max(1, settings.api_rate_limit_per_min)
        q = _RATE_BUCKETS[ip]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            retry_after = str(max(1, int(window - (now - q[0]))))
            return error_response(429, "terlalu_banyak_permintaan", "Terlalu banyak permintaan. Coba lagi nanti.", headers={"Retry-After": retry_after})
        q.append(now)
    return await call_next(request)


@app.on_event("startup")
def _startup() -> None:
    con = connect()
    con.close()


@app.exception_handler(ApiError)
async def _api_error(_: Request, exc: ApiError):
    return error_response(exc.status_code, exc.code, exc.message, headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError):
    return error_response(400, "parameter_tidak_valid", "Parameter permintaan tidak valid.")


@app.exception_handler(404)
async def _not_found(_: Request, __):
    return error_response(404, "tidak_ditemukan", "Endpoint tidak ditemukan.")


@app.exception_handler(Exception)
async def _unhandled(_: Request, __: Exception):
    # Jangan bocorkan detail internal/kredensial.
    return error_response(500, "kesalahan_server", "Terjadi kesalahan pada server.")


app.include_router(health.router, prefix="/api/v1")
app.include_router(meta.router, prefix="/api/v1")
app.include_router(volcanoes.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")

# Kontrak panduan tim v3.5 (/api/*)
app.include_router(api.router)
app.include_router(regions.router, prefix="/api/v1")
app.include_router(ground_movement.router, prefix="/api/v1")
app.include_router(lembar_desa.router)
app.include_router(peta.router)

# Alias feed di root sesuai panduan
from fastapi.responses import PlainTextResponse
from .routers.api import feed_atom as _feed_atom
from fastapi.responses import PlainTextResponse as _Plain

@app.get('/feed/perubahan-rekomendasi.atom', response_class=_Plain, include_in_schema=False)
def feed_atom_root():
    return _feed_atom()

@app.get('/api/health', include_in_schema=False)
def health_alias():
    # alias sederhana; detail ada di /api/v1/health
    return {'status': 'ok', 'detail': '/api/v1/health'}



@app.get("/")
def root():
    return {
        "name": "Lensa MAGMA API",
        "docs": "/docs",
        "health": "/api/v1/health",
        "note": "Aplikasi ini bukan kanal peringatan resmi PVMBG.",
    }

@app.get('/healthz', include_in_schema=False)
def healthz():
    try:
        con = connect()
        con.execute('SELECT 1').fetchone()
        con.close()
        return {'ok': True}
    except Exception:
        return JSONResponse(status_code=503, content={'ok': False})

