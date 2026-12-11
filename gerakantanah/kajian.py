"""Bangun tabel `kajian` dari respons gerakan tanah yang ter-cache (pull_gt.py).

Normalisasi:
- Teks HTML (deskripsi, rekomendasi) dibersihkan jadi teks biasa; isinya tidak diubah.
- Wilayah: kolom API (provinsi, kabupaten_kota, kecamatan, kelurahan) dipakai bila ada;
  bila kosong, dibaca dari JUDUL kajian ("... Kecamatan X, Kabupaten Y, Provinsi Z").
  Asal nilai dicatat di `wilayah_sumber` ('api' | 'judul' | NULL). Tidak ada tebakan.
- Koordinat hanya dari API dan hanya kalau berada di wilayah Indonesia; tidak di-geocode.
- Tanda kajian LAHAN RELOKASI dari judul (kajian calon lahan relokasi/huntap berbeda maksud
  dengan kajian kejadian gerakan tanah; harus ditandai supaya tidak tercampur).
"""
from __future__ import annotations

import html
import json
import re
import sqlite3

from lensa.gateway import DB_PATH

PROVINSI = [
    "Aceh", "Sumatera Utara", "Sumatera Barat", "Riau", "Kepulauan Riau", "Jambi", "Bengkulu",
    "Sumatera Selatan", "Kepulauan Bangka Belitung", "Lampung", "Banten", "DKI Jakarta",
    "Jawa Barat", "Jawa Tengah", "DI Yogyakarta", "Daerah Istimewa Yogyakarta", "Jawa Timur",
    "Bali", "Nusa Tenggara Barat", "Nusa Tenggara Timur", "Kalimantan Barat",
    "Kalimantan Tengah", "Kalimantan Selatan", "Kalimantan Timur", "Kalimantan Utara",
    "Sulawesi Utara", "Gorontalo", "Sulawesi Tengah", "Sulawesi Barat", "Sulawesi Selatan",
    "Sulawesi Tenggara", "Maluku Utara", "Maluku", "Papua Barat Daya", "Papua Barat",
    "Papua Selatan", "Papua Tengah", "Papua Pegunungan", "Papua",
]
_PROV_RX = "|".join(re.escape(p) for p in sorted(PROVINSI, key=len, reverse=True))
_BATAS = rf"(?=\s*,|\s+Provinsi\b|\s+(?:{_PROV_RX})\b|\s*$)"
RE_KAB = re.compile(rf"\b(Kabupaten|Kab\.?|Kota)\s+(.+?){_BATAS}", re.I)
RE_KEC = re.compile(rf"\b(?:Kecamatan|Kec\.)\s+(.+?)(?=\s*,|\s+dan\b|\s+(?:Kabupaten|Kab\.?|Kota)\b|\s*$)", re.I)
RE_PROV = re.compile(rf"(?:Provinsi\s+)?\b({_PROV_RX})\s*$", re.I)
RE_RELOKASI = re.compile(r"\brelokasi\b|\bhunian tetap\b|\bhuntap\b", re.I)
BATAS_INDONESIA = (-11.5, 6.5, 94.0, 141.5)


def bersihkan_html(s) -> str | None:
    if s is None:
        return None
    if isinstance(s, list):
        s = "\n".join(x for x in s if x)
    s = re.sub(r"<!--.*?-->", " ", s, flags=re.S)
    s = re.sub(r"<\s*(br|/p|/li|/div)\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s*\n\s*", "\n", s).strip()
    return s or None


def _judul_rapi(j: str) -> str:
    return re.sub(r"\s+", " ", j or "").strip()


def _kapital(s: str) -> str:
    return " ".join(w.capitalize() for w in s.split())


def norm_kabupaten(jenis: str, nama: str) -> str:
    j = "KOTA" if jenis.lower().startswith("kota") else "KABUPATEN"
    nama = re.sub(r"\s+", " ", nama).strip().upper()
    return f"{j} {nama}"


def wilayah_dari_judul(judul: str) -> dict:
    j = _judul_rapi(judul)
    kab = RE_KAB.search(j)
    kec = RE_KEC.search(j)
    prov = RE_PROV.search(j)
    return {"provinsi": prov.group(1).upper() if prov else None,
            "kabupaten_kota": norm_kabupaten(kab.group(1), kab.group(2)) if kab else None,
            "kecamatan": kec.group(1).strip(" .").upper() if kec else None,
            "kelurahan": None}


def koordinat(lat, lon) -> tuple[float | None, float | None, str | None]:
    """(lat, lon, catatan). Koordinat ditolak (None) bila kosong, 0,0 (pengisi), atau di luar Indonesia."""
    if lat is None or lon is None:
        return None, None, None
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None, None, "koordinat API bukan angka"
    if lat == 0 and lon == 0:
        return None, None, "koordinat API 0,0 (pengisi), tidak dipakai"
    a, b, c, d = BATAS_INDONESIA
    if not (a <= lat <= b and c <= lon <= d):
        return None, None, f"koordinat API {lat},{lon} di luar Indonesia, tidak dipakai"
    return lat, lon, None


# Judul bagian rekomendasi di dalam deskripsi, mis. "4. Kesimpulan dan Rekomendasi Teknis",
# "Rekomendasi Teknis :", "b. Rekomendasi", "Rekomendasi Teknis Berdasarkan Potensi Gerakan Tanah"
RE_JUDUL_REK = re.compile(
    r"^(?:[A-Za-z0-9]{1,3}(?:\s*\.\s*\d+)?\s*\.?\s*)?(?:Kesimpulan dan\s+)?Rekomendasi"
    r"(?:\s+Teknis)?(?:\s+Berdasarkan[^:]{0,60})?\s*:?$", re.I)
RE_AKHIR_REK = re.compile(r"^(?:Demikian|Foto\s*\d|Gambar\s*\d)|^.{0,80}\bini\s+(?:ini\s+)?(?:dapat|bisa)\s+di\s?(?:unduh|download)", re.I)


def bagian_rekomendasi(deskripsi: str | None) -> str | None:
    """Potong bagian rekomendasi dari deskripsi (judul bagian TERAKHIR sampai penutup).
    Gagal-tertutup: tanpa judul bagian yang jelas -> None (tampilkan tautan ke laporan lengkap)."""
    if not deskripsi:
        return None
    baris = deskripsi.split("\n")
    idx = [i for i, b in enumerate(baris) if len(b) < 90 and RE_JUDUL_REK.match(b.strip())]
    if not idx:
        return None
    isi = []
    for b in baris[idx[-1] + 1:]:
        if RE_AKHIR_REK.match(b.strip()):
            break
        isi.append(b)
    teks = "\n".join(isi).strip()
    return teks or None


def bangun_baris(item: dict, detail: dict | None, fetched_at: str | None) -> dict:
    judul = _judul_rapi(item.get("judul"))
    api_wil = {k: (item.get(k) or None) for k in ("provinsi", "kabupaten_kota", "kecamatan", "kelurahan")}
    if api_wil["kabupaten_kota"]:
        wil, sumber_wil = {k: (v.upper().strip() if v else None) for k, v in api_wil.items()}, "api"
    else:
        wil = wilayah_dari_judul(judul)
        sumber_wil = "judul" if wil["kabupaten_kota"] else None
    lat, lon, cat_koord = koordinat(item.get("latitude"), item.get("longitude"))
    lap = ((detail or {}).get("data") or {}).get("laporan") or {}
    rek_butir = [b for b in (bersihkan_html(x) for x in ((detail or {}).get("data") or {}).get("rekomendasi") or [])
                 if b]
    m_rel = RE_RELOKASI.search(judul)
    deskripsi = bersihkan_html(lap.get("deskripsi")) or bersihkan_html(item.get("deskripsi"))
    if rek_butir:
        rek_teks, rek_sumber = "\n".join(rek_butir), "detail.rekomendasi"
    else:
        rek_teks = bagian_rekomendasi(deskripsi)
        rek_sumber = "bagian_deskripsi" if rek_teks else None
    return {
        "id": item["id"], "judul": judul, "pelapor": item.get("pelapor"),
        "iso_datetime": item.get("iso_datetime"), "tanggal": (item.get("iso_datetime") or "")[:10] or None,
        **wil, "wilayah_sumber": sumber_wil,
        "lat": lat, "lon": lon, "koordinat_sumber": "api" if lat is not None else None,
        "koordinat_catatan": cat_koord,
        "lahan_relokasi": int(bool(m_rel)), "relokasi_bukti": m_rel.group(0) if m_rel else None,
        "deskripsi_teks": deskripsi,
        "kerentanan_teks": bersihkan_html(item.get("kerentanan")),
        "rekomendasi_butir_json": json.dumps(rek_butir, ensure_ascii=False),
        "rekomendasi_teks": rek_teks, "rekomendasi_sumber": rek_sumber,
        "detail_ada": int(detail is not None),
        "share_url": ((item.get("share") or {}).get("url")
                      or f"https://magma.esdm.go.id/landslide/investigation/{item['id']}/detail"),
        "fetched_at": fetched_at, "sumber": "MAGMA Indonesia, PVMBG",
    }


def muat_cache(con: sqlite3.Connection) -> tuple[dict, dict]:
    items, details = {}, {}
    for raw, fa in con.execute("SELECT raw_json, fetched_at FROM raw_response "
                               "WHERE source_endpoint='/api/v2/ground-movement' AND status_code=200"):
        for d in json.loads(raw).get("data", []):
            items[d["id"]] = (d, fa)
    for ep, raw in con.execute("SELECT source_endpoint, raw_json FROM raw_response "
                               "WHERE source_endpoint LIKE '/api/v2/ground-movement/%' AND status_code=200"):
        details[ep.rsplit("/", 1)[1]] = json.loads(raw)
    return items, details


def simpan(con: sqlite3.Connection) -> list[dict]:
    items, details = muat_cache(con)
    rows = [bangun_baris(it, details.get(i), fa) for i, (it, fa) in items.items()]
    con.execute("DROP TABLE IF EXISTS kajian")
    cols = list(rows[0]) if rows else []
    con.execute(f"CREATE TABLE kajian ({', '.join(cols)}, PRIMARY KEY (id))")
    for r in rows:
        con.execute(f"INSERT INTO kajian ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                    list(r.values()))
    con.execute("CREATE INDEX IF NOT EXISTS kajian_kab ON kajian (kabupaten_kota)")
    con.commit()
    return rows


if __name__ == "__main__":
    con = sqlite3.connect(DB_PATH)
    rows = simpan(con)
    n = len(rows)
    print(f"kajian: {n}; detail ada: {sum(r['detail_ada'] for r in rows)}; "
          f"koordinat: {sum(r['lat'] is not None for r in rows)}; "
          f"wilayah api/judul/kosong: {sum(r['wilayah_sumber']=='api' for r in rows)}/"
          f"{sum(r['wilayah_sumber']=='judul' for r in rows)}/{sum(r['wilayah_sumber'] is None for r in rows)}; "
          f"lahan relokasi: {sum(r['lahan_relokasi'] for r in rows)}")
