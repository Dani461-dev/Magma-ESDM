from __future__ import annotations

from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class SourceMeta(BaseModel):
    url: str
    diambil_pada: str | None = None
    umur_detik: int | None = None


class Envelope(BaseModel, Generic[T]):
    data: T
    sumber: SourceMeta | None = None
    stale: bool = False
    catatan_lensa: str | None = None


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class HealthJob(BaseModel):
    job: str
    terakhir_sukses: str | None = None
    umur_detik: int | None = None
    status: str


class HealthData(BaseModel):
    status: Literal["ok", "degraded"]
    waktu_server: str
    db: str
    jobs: list[HealthJob]
    kuota: dict[str, Any]


class VolcanoOut(BaseModel):
    code: str
    nama: str
    lat: float | None = None
    lon: float | None = None
    elevation_m: float | None = None
    smithsonian_id: str | None = None


class VolcanoStatusData(BaseModel):
    code: str
    status: Literal["available", "unavailable"]
    level: int | None = None
    nama_level: str | None = None
    tanggal: str | None = None


class ReportSummary(BaseModel):
    noticenumber: str
    code: str
    tanggal: str | None = None
    periode: str | None = None
    jenis_laporan: str | None = None
    status_level: int | None = None


class ReportDetail(ReportSummary):
    dibuat_oleh: str | None = None
    kutipan: dict[str, Any] = Field(default_factory=dict)
    share_url: str | None = None


class PagedData(BaseModel, Generic[T]):
    items: list[T]
    page: int
    limit: int
    total: int


class GroundMovementSummary(BaseModel):
    id: str
    judul: str | None = None
    provinsi: str | None = None
    kabupaten_kota: str | None = None
    kecamatan: str | None = None
    tanggal: str | None = None
    lahan_relokasi: bool | None = None


class GroundMovementDetail(GroundMovementSummary):
    deskripsi: str | None = None
    kerentanan: str | None = None
    rekomendasi: list[str] = Field(default_factory=list)
    share_url: str | None = None


class ConformityItem(BaseModel):
    code: str
    hasil: str
    waktu: str | None = None
    nilai_per_sumber: dict[str, Any] = Field(default_factory=dict)
