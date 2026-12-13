from __future__ import annotations

import asyncio
import logging
import time

from . import config

log = logging.getLogger("lensa.scheduler")

# Scheduler server-side (Bagian 6.5 & 14.4): memperbarui status resmi dan
# menjalankan uji kesesuaian memakai gerbang API yang sama (tanpa login
# tambahan). Nonaktif secara default; aktifkan dengan SCHEDULER_ENABLED=1.

def _pytest_running() -> bool:
    import sys
    return "pytest" in sys.modules

class ServerScheduler:
    def __init__(self) -> None:
        self._task: asyncio.Task[None] | None = None
        self._stopping = asyncio.Event()
        self._last_status = 0.0
        self._last_kesesuaian = 0.0
        self._last_snapshot = 0.0
        self._runs = {"status": 0, "kesesuaian": 0, "snapshot": 0, "kesalahan": 0}

    async def _run_status(self) -> None:
        from .status import status_payload
        payload = await status_payload()
        log.info("status diperbarui: mode=%s terverifikasi=%s", payload.get("mode"), payload.get("terverifikasi"))
        # Susun draf laporan untuk petugas BPBD bila ada perubahan. Tidak mengirim apa pun.
        from .services import deteksi
        await asyncio.to_thread(deteksi.periksa, terverifikasi=bool(payload.get("terverifikasi")))

    async def _run_kesesuaian(self) -> None:
        from .routers.kesesuaian import kesesuaian
        result = await kesesuaian()
        data = result.get("data", {}) if isinstance(result, dict) else {}
        log.info("uji kesesuaian: %s/%s cocok", data.get("cocok"), data.get("total"))

    async def _run_snapshot(self) -> None:
        from .services.snapshot import export_snapshot
        path = await asyncio.to_thread(export_snapshot)
        log.info("snapshot diperbarui: %s", path)

    async def _loop(self) -> None:
        # Small initial delay so startup/seed finishes first.
        try:
            await asyncio.wait_for(self._stopping.wait(), timeout=5)
            return
        except asyncio.TimeoutError:
            pass

        while not self._stopping.is_set():
            now = time.time()
            if now - self._last_status >= config.SCHEDULER_STATUS_SEC:
                try:
                    await self._run_status()
                    self._runs["status"] += 1
                except Exception as exc:  # noqa: BLE001
                    self._runs["kesalahan"] += 1
                    log.warning("refresh status gagal: %s", exc)
                self._last_status = time.time()

            if now - self._last_kesesuaian >= config.SCHEDULER_KESESUAIAN_SEC:
                try:
                    await self._run_kesesuaian()
                    self._runs["kesesuaian"] += 1
                except Exception as exc:  # noqa: BLE001
                    self._runs["kesalahan"] += 1
                    log.warning("uji kesesuaian gagal: %s", exc)
                self._last_kesesuaian = time.time()

            if now - self._last_snapshot >= config.SCHEDULER_SNAPSHOT_SEC:
                try:
                    await self._run_snapshot()
                    self._runs["snapshot"] += 1
                except Exception as exc:  # noqa: BLE001
                    self._runs["kesalahan"] += 1
                    log.warning("ekspor snapshot gagal: %s", exc)
                self._last_snapshot = time.time()

            try:
                await asyncio.wait_for(self._stopping.wait(), timeout=30)
            except asyncio.TimeoutError:
                continue

    def start(self) -> None:
        if not config.SCHEDULER_ENABLED:
            log.info("scheduler nonaktif (SCHEDULER_ENABLED=0)")
            return
        if _pytest_running():
            log.info("scheduler dilewati saat pytest")
            return
        if self._task is not None:
            return
        self._stopping = asyncio.Event()
        self._task = asyncio.create_task(self._loop())
        log.info(
            "scheduler aktif: status tiap %ss, kesesuaian tiap %ss, snapshot tiap %ss",
            config.SCHEDULER_STATUS_SEC,
            config.SCHEDULER_KESESUAIAN_SEC,
            config.SCHEDULER_SNAPSHOT_SEC,
        )

    async def stop(self) -> None:
        if self._task is None:
            return
        self._stopping.set()
        self._task.cancel()
        try:
            await self._task
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass
        self._task = None

    def status(self) -> dict:
        return {
            "enabled": config.SCHEDULER_ENABLED,
            "berjalan": self._task is not None and not self._task.done(),
            "status_detik": config.SCHEDULER_STATUS_SEC,
            "kesesuaian_detik": config.SCHEDULER_KESESUAIAN_SEC,
            "snapshot_detik": config.SCHEDULER_SNAPSHOT_SEC,
            "runs": dict(self._runs),
        }

scheduler = ServerScheduler()
