"""Data untuk lembar cetak (panduan v3.5): Lembar Desa (P9) dan Lembar Perubahan (P2).

Diadaptasi dari branch data-science (`lensa/lembar.py`) ke struktur backend Lensa ini.
Backend hanya menyerahkan DATA (dict JSON); tata letak A4, QR, dan CSS cetak ada di frontend.

Aturan yang berlaku di semua lembar:
- Kutipan PVMBG VERBATIM; kolom turunan berlabel "Informasi turunan Lensa".
- Tanggal cetak, "Cek MAGMA untuk informasi terkini", sumber, dan "bukan peringatan resmi"
  selalu ada.
- Gagal-tertutup: bagian yang gagal diperiksa bertanda `tidak_dapat_diperiksa`.
- Koordinat dipakai sekali untuk menyusun respons dan tidak disimpan.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .. import config
from ..gateway import GatewayError, gateway
from ..status import status_payload
from ..wms import LAYER_ZKGT, feature_info, prakiraan_layer
from .fasilitas import list_near, zona_fasilitas
from .kajian import category_summary, haversine_km, kajian_sekitar

WIB = timezone(timedelta(hours=7))
SUMBER = config.SOURCE
TURUNAN = config.DERIVED_LABEL
KALIMAT_CETAK = [
    "Cek MAGMA untuk informasi terkini.",
    f"Sumber: {SUMBER}",
    "Lembar ini bukan peringatan resmi PVMBG.",
]
LABEL_KAJIAN_KOSONG = (
    "Belum ada kajian PVMBG di sekitar titik ini. Kajian dibuat atas permintaan daerah, "
    "jadi ketiadaan kajian tidak berarti tidak ada bahaya."
)
LABEL_OSM = config.FACILITY_SOURCE_LABEL
LISENSI = "Data (c) kontributor OpenStreetMap, lisensi ODbL (openstreetmap.org/copyright)"
NAMA_JENIS = {
    "rumah_sakit": "rumah sakit",
    "puskesmas_klinik": "puskesmas/klinik",
    "sekolah": "sekolah",
    "kantor_desa": "kantor pemerintahan setempat",
    "titik_kumpul": "titik kumpul tercatat",
}
KONTAK_BPBD = Path(config.DATA_DIR) / "kontak_bpbd.json"
CATATAN_ZONA = (
    "Atribut peta ditampilkan apa adanya dari PVMBG. Ketiadaan zona pada peta tidak berarti "
    "tidak ada bahaya. Lembar ini bukan kanal peringatan resmi PVMBG."
)
TAMPIL_ZONA = {
    "zkgt": [
        ("unsur", "Kelas zona kerentanan"),
        ("keterangan", "Keterangan"),
        ("tahun", "Tahun peta"),
        ("wilayah", "Wilayah peta"),
    ],
    "prakiraan": [
        ("zona_perki", "Zona prakiraan bulan ini"),
        ("unsur", "Kelas zona kerentanan (peta dasar)"),
        ("keterangan", "Keterangan"),
        ("wilayah", "Wilayah peta"),
    ],
}


def _aman(fn, *args, **kwargs) -> dict[str, Any]:
    """Jalankan satu bagian lembar; kegagalan menjadi 'tidak_dapat_diperiksa'."""
    try:
        return fn(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        return {
            "status": "tidak_dapat_diperiksa",
            "alasan": type(exc).__name__,
            "catatan": "Bagian ini belum dapat disusun - lihat MAGMA.",
        }


async def _aman_async(fn, *args, **kwargs) -> dict[str, Any]:
    try:
        return await fn(*args, **kwargs)
    except Exception as exc:  # noqa: BLE001
        return {
            "status": "tidak_dapat_diperiksa",
            "alasan": type(exc).__name__,
            "catatan": "Bagian ini belum dapat disusun - lihat MAGMA.",
        }


def _validasi(lat: float, lon: float) -> tuple[float, float]:
    lat = float(lat)
    lon = float(lon)
    if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
        raise ValueError("lat/lon di luar rentang yang sah")
    return lat, lon


def kontak_bpbd(kabupaten: str | None) -> dict[str, Any]:
    """Teks statis dari situs resmi kabupaten (data/kontak_bpbd.json). Tidak pernah ditebak."""
    if not kabupaten:
        return {"status": "belum_diisi"}
    try:
        kunci = re.sub(
            r"^(?:kabupaten|kab\.?|kota)\s+", "", re.sub(r"\s+", " ", kabupaten.strip().lower())
        )
        d = json.loads(KONTAK_BPBD.read_text(encoding="utf-8")).get(kunci)
    except ValueError:
        return {
            "status": "belum_diisi",
            "catatan": "Berkas kontak BPBD tidak terbaca (format JSON salah); kontak tidak ditampilkan.",
        }
    except OSError:
        d = None
    if not d or not d.get("telepon") or not d.get("sumber_url"):
        return {"status": "belum_diisi", "catatan": "Kontak BPBD diisi manual dari situs resmi kabupaten."}
    return {
        "status": "ada",
        "nama": d.get("nama"),
        "telepon": d["telepon"],
        "sumber_url": d["sumber_url"],
        "diambil": d.get("diambil"),
        "catatan": "Teks statis dari situs resmi; periksa ulang sebelum dicetak.",
    }


async def _zona_blok(lat: float, lon: float) -> dict[str, Any]:
    lapisan = [
        ("zkgt", LAYER_ZKGT, "Zona Kerentanan Gerakan Tanah"),
        ("prakiraan", prakiraan_layer(), "Prakiraan Wilayah Potensi Gerakan Tanah"),
    ]
    hasil: list[dict[str, Any]] = []
    ada = False
    for kunci, layer, nama in lapisan:
        try:
            info = await feature_info(layer, lat, lon)
            attrs = info.get("attributes") or []
            status = "ada" if attrs else "tidak_ada"
            ada = ada or bool(attrs)
            zona = []
            for props in attrs:
                tampil = [
                    {"label": label, "nilai": props.get(key)}
                    for key, label in TAMPIL_ZONA.get(kunci, [])
                    if props.get(key) not in (None, "")
                ]
                zona.append({"atribut_lengkap": props, "tampil": tampil})
            hasil.append(
                {
                    "lapisan": layer,
                    "nama_lapisan": nama,
                    "status": status,
                    "zona": zona,
                    "is_stale": info.get("is_stale", False),
                    "diambil": info.get("fetched_at"),
                }
            )
        except GatewayError as exc:
            hasil.append(
                {
                    "lapisan": layer,
                    "nama_lapisan": nama,
                    "status": "tidak_dapat_diperiksa",
                    "zona": [],
                    "alasan": exc.message,
                }
            )
    return {
        "status": "ada" if ada else "kosong",
        "lapisan": hasil,
        "catatan": CATATAN_ZONA,
        "sumber": SUMBER,
        "turunan": False,
    }


async def _gunung_blok(lat: float, lon: float, radius_km: float = 50.0, maks: int = 3) -> dict[str, Any]:
    payload = await status_payload()
    gunung = payload.get("gunung") or []

    reports: dict[str, dict[str, Any]] = {}
    try:
        listing = await gateway.fetch_json("/api/v2/volcano/var", ttl=300)
        items = listing["data"] if isinstance(listing["data"], list) else []
        for it in items:
            code = (it.get("gunung_api") or {}).get("code")
            if code:
                reports[code] = {
                    "laporan": it.get("laporan_terakhir") or {},
                    "url": it.get("url"),
                }
    except Exception:  # noqa: BLE001 - rekomendasi bersifat best-effort
        reports = {}

    daftar: list[dict[str, Any]] = []
    for v in gunung:
        vlat, vlon = v.get("lat"), v.get("lon")
        if vlat is None or vlon is None:
            continue
        jarak = haversine_km(lat, lon, float(vlat), float(vlon))
        if jarak > radius_km:
            continue
        code = v.get("kode")
        rep = reports.get(code, {})
        laporan = rep.get("laporan") or {}
        daftar.append(
            {
                "kode": code,
                "nama": v.get("nama"),
                "jarak_km": jarak,
                "status_teks": v.get("statusText"),
                "status_tanggal": v.get("statusDate"),
                "rekomendasi": laporan.get("rekomendasi"),
                "noticenumber": laporan.get("noticenumber"),
                "tanggal": laporan.get("tanggal"),
                "url": rep.get("url") or v.get("url"),
                "sumber": SUMBER,
            }
        )
    daftar.sort(key=lambda item: item["jarak_km"])
    daftar = daftar[:maks]
    return {
        "status": "ada" if daftar else "tidak_ada_dalam_radius",
        "radius_km": radius_km,
        "daftar": daftar,
        "catatan": (
            "Jarak dihitung garis lurus dari titik ke koordinat gunung api pada daftar MAGMA; "
            "bukan jarak evakuasi dan bukan penilaian atas titik ini. Rekomendasi berlaku untuk "
            "wilayah yang disebut di dalam teksnya."
        ),
    }


def _kajian_blok(
    lat: float, lon: float, radius_km: float, kabupaten: str | None = None
) -> dict[str, Any]:
    rows = kajian_sekitar(lat, lon, radius_km, kabupaten=kabupaten)
    hasil = []
    for row in rows:
        rekom = row.get("rekomendasi")
        hasil.append(
            {
                "id": row.get("id"),
                "judul": row.get("judul"),
                "tanggal": row.get("tanggal"),
                "kabupaten_kota": row.get("kabupaten"),
                "kecamatan": row.get("kecamatan"),
                "jarak_km": row.get("jarak_km"),
                "cocok": row.get("cocok"),
                "lahan_relokasi": bool(row.get("is_relokasi")),
                "url": row.get("url"),
                "rekomendasi_asli": rekom,
                "rekomendasi_tampil": bool(rekom),
                "rekomendasi_catatan": None
                if rekom
                else "Teks rekomendasi tidak tersedia dari API; baca di halaman MAGMA.",
                "sumber": SUMBER,
            }
        )
    return {
        "status": "ada" if hasil else "kosong",
        "radius_km": radius_km,
        "jumlah": len(hasil),
        "hasil": hasil,
        "label_kosong": None if hasil else LABEL_KAJIAN_KOSONG,
        "catatan": (
            "Kajian bertitik dicari dalam radius; jaraknya dihitung Lensa (garis lurus), bukan "
            "informasi resmi PVMBG. Kajian tanpa titik yang sah ikut ditampilkan bila "
            "kabupatennya sama, tanpa jarak."
        ),
        "turunan_jarak": True,
        "kategori": category_summary(rows),
    }


def _fasilitas_blok(lat: float, lon: float, radius_km: float, batas_per_jenis: int) -> dict[str, Any]:
    rows = list_near(lat, lon, radius_km)
    per: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        per.setdefault(str(row.get("jenis") or "lain"), []).append(row)
    ringkas = []
    for jenis, items in per.items():
        ringkas.append(
            {
                "jenis": jenis,
                "nama_jenis": NAMA_JENIS.get(jenis, jenis),
                "ditampilkan": min(len(items), batas_per_jenis),
                "total_dalam_radius": len(items),
                "hasil": [
                    {
                        "id": item.get("id"),
                        "nama": item.get("nama"),
                        "jenis": jenis,
                        "jarak_km": item.get("jarak_km"),
                        "lat": item.get("lat"),
                        "lon": item.get("lon"),
                        "alamat": item.get("alamat"),
                        "zona_layer": item.get("zona_layer"),
                        "zona": zona_fasilitas(item),
                    }
                    for item in items[:batas_per_jenis]
                ],
            }
        )
    ringkas.sort(
        key=lambda item: min((h.get("jarak_km") or 0) for h in item["hasil"])
        if item["hasil"]
        else 0
    )
    return {
        "status": "ada" if rows else "kosong",
        "radius_km": radius_km,
        "per_jenis": ringkas,
        "label": LABEL_OSM,
        "lisensi": LISENSI,
        "catatan": (
            "Data fasilitas dari OpenStreetMap, mungkin tidak lengkap. BPBD yang memutuskan dan "
            "menghubungi fasilitas lewat jalur resmi."
        ),
    }


async def data_lembar_desa(
    lat: float,
    lon: float,
    *,
    nama: str | None = None,
    kabupaten: str | None = None,
    radius_kajian_km: float = config.KAJIAN_RADIUS_DEFAULT_KM,
    radius_fasilitas_km: float = 5.0,
    batas_fasilitas_per_jenis: int = 5,
    base_url: str = "",
    mode_beku: bool = False,
    sekarang: datetime | None = None,
) -> dict[str, Any]:
    lat, lon = _validasi(lat, lon)
    sekarang = sekarang or datetime.now(timezone.utc)
    zona = await _aman_async(_zona_blok, lat, lon)
    gunung = await _aman_async(_gunung_blok, lat, lon)
    kajian = _aman(_kajian_blok, lat, lon, radius_kajian_km, kabupaten)
    fasilitas = _aman(_fasilitas_blok, lat, lon, radius_fasilitas_km, batas_fasilitas_per_jenis)

    return {
        "jenis_lembar": "desa",
        "nama": nama or "Titik dipilih",
        "lat": lat,
        "lon": lon,
        "radius_kajian_km": radius_kajian_km,
        "zona_resmi": zona,
        "gunung_api_terdekat": gunung,
        "kajian_sekitar": kajian,
        "fasilitas": fasilitas,
        "kasus_mirip": {"status": "belum_tersedia"},
        "jenis_tindakan_terbanyak": (
            {"status": "ada", "kategori": kajian.get("kategori")}
            if isinstance(kajian, dict) and kajian.get("kategori")
            else {"status": "belum_tersedia"}
        ),
        "kontak_bpbd": kontak_bpbd(kabupaten),
        "tanggal_cetak": sekarang.isoformat(),
        "tautan_versi_terkini": f"{base_url}/#/lembar-desa?lat={lat}&lon={lon}",
        "kalimat_wajib": KALIMAT_CETAK,
        "sumber": SUMBER,
        "diterbitkan": None,
        "diambil": sekarang.isoformat(),
        "kedaluwarsa": False,
        "turunan": True,
        "catatan_turunan": TURUNAN,
        "mode_beku": mode_beku,
        "privasi": "Koordinat dipakai sekali untuk menyusun lembar ini dan tidak disimpan.",
    }


def data_lembar_perubahan(
    code: str,
    versions: list[dict[str, Any]],
    *,
    nama_gunung: str | None = None,
    base_url: str = "",
    sekarang: datetime | None = None,
) -> dict[str, Any]:
    """Versi terakhir vs sebelumnya dari daftar versi rekomendasi (urut waktu)."""
    sekarang = sekarang or datetime.now(timezone.utc)
    dasar = {
        "jenis_lembar": "perubahan",
        "code": code.upper(),
        "nama_gunung": nama_gunung,
        "tanggal_cetak": sekarang.isoformat(),
        "tautan_versi_terkini": f"{base_url}/#/jejak?code={code.upper()}",
        "kalimat_wajib": KALIMAT_CETAK,
        "sumber": SUMBER,
        "diambil": sekarang.isoformat(),
        "kedaluwarsa": False,
        "turunan": True,
        "catatan_turunan": TURUNAN,
    }
    ordered = sorted(
        versions, key=lambda v: (str(v.get("tanggal") or ""), str(v.get("noticenumber") or ""))
    )
    if not ordered:
        return {
            **dasar,
            "status": "belum_tersedia",
            "catatan": "Riwayat rekomendasi belum tersedia - lihat MAGMA.",
        }

    def _teks(v: dict[str, Any]) -> str | None:
        return v.get("teks") or v.get("rekomendasi")

    def _diff(v: dict[str, Any]) -> dict[str, Any]:
        raw = v.get("diff") or {}
        return {
            "changed": bool(raw.get("changed", raw.get("berubah", False))),
            "similarity": raw.get("similarity", raw.get("kemiripan", 1.0)),
            "addedSentences": raw.get("addedSentences", raw.get("ditambahkan", [])),
            "removedSentences": raw.get("removedSentences", raw.get("dihapus", [])),
        }

    baru = ordered[-1]
    lama = ordered[-2] if len(ordered) >= 2 else None
    out: dict[str, Any] = {
        **dasar,
        "status": "ada",
        "jumlah_versi": len(ordered),
        "baru": {
            "noticenumber": baru.get("noticenumber"),
            "teks_verbatim": _teks(baru),
            "tanggal": baru.get("tanggal"),
            "field": baru.get("fields"),
        },
    }
    if lama is None:
        out["lama"] = None
        out["catatan"] = (
            "Baru satu versi rekomendasi yang tercatat; belum ada perubahan untuk dibandingkan."
        )
        return out
    out["lama"] = {
        "noticenumber": lama.get("noticenumber"),
        "teks_verbatim": _teks(lama),
        "tanggal": lama.get("tanggal"),
        "field": lama.get("fields"),
    }
    out["perubahan_teks"] = _diff(baru)
    out["tidak_ada_perubahan_terstruktur"] = not out["perubahan_teks"]["changed"]
    out["peringatan_data"] = []
    return out
