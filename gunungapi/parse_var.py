"""Parser kalimat gempa dari laporan aktivitas gunung api (VAR) MAGMA.

Contoh masukan:
    "4 kali gempa Hembusan dengan amplitudo 7.0-19.0 mm dan lama gempa 25.0-47.0 detik."
Keluaran: dict berisi jenis, jumlah, amplitudo, S-P, lama gempa, amplitudo dominan.

Prinsip gagal-aman: kalau ada angka di kalimat yang tidak terbaca oleh pola yang dikenal,
atau nilai tidak lolos cek kewajaran, `yakin` = False dan kartu harus menampilkan
kalimat asli, bukan angka hasil parse.
"""
from __future__ import annotations

import re
import unicodedata

FIELDS = ("jenis", "jumlah", "amp_min", "amp_max", "sp_min", "sp_max",
          "dur_min", "dur_max", "amp_dominan")

NUM = r"(\d+(?:[.,]\d+)?)"
RANGE = rf"{NUM}(?:\s*(?:-|–|—|s\.?d\.?|sampai|hingga)\s*{NUM})?"

# Kamus jenis: bentuk teks (huruf kecil, tanpa awalan "gempa") -> nama kanonik.
# Jenis yang tidak ada di sini tetap diparse, tetapi ditandai jenis_dikenal=False
# ("perlu tinjauan").
JENIS_KANONIK = {
    "letusan/erupsi": "Letusan/Erupsi",
    "letusan": "Letusan/Erupsi",
    "erupsi": "Letusan/Erupsi",
    "awan panas letusan": "Awan Panas Letusan",
    "awan panas guguran": "Awan Panas Guguran",
    "guguran": "Guguran",
    "hembusan": "Hembusan",
    "harmonik": "Harmonik",
    "tremor harmonik": "Tremor Harmonik",
    "tremor non-harmonik": "Tremor Non-Harmonik",
    "tremor menerus": "Tremor Menerus",
    "tremor menerus (microtremor)": "Tremor Menerus",
    "tremor": "Tremor",
    "low frequency": "Low Frequency",
    "frekuensi rendah": "Low Frequency",
    "hybrid/fase banyak": "Hybrid/Fase Banyak",
    "hybrid": "Hybrid/Fase Banyak",
    "fase banyak": "Hybrid/Fase Banyak",
    "multiphase": "Hybrid/Fase Banyak",
    "vulkanik dangkal": "Vulkanik Dangkal",
    "vulkanik dalam": "Vulkanik Dalam",
    "tektonik lokal": "Tektonik Lokal",
    "tektonik jauh": "Tektonik Jauh",
    "tektonik terasa": "Tektonik Terasa",
    "terasa": "Terasa",
    "getaran banjir": "Getaran Banjir",
    "tornillo": "Tornillo",
    "very long period": "Very Long Period",
    "deep volcanic": "Vulkanik Dalam",
    "shallow volcanic": "Vulkanik Dangkal",
}

_RE_COUNT = re.compile(r"^\s*(\d+)\s*(?:kali|x)\b\s*(?:gempa\s+)?", re.I)
_RE_AMP = re.compile(rf"amplitudo\s*(?:maksimum\s*)?:?\s*{RANGE}\s*mm", re.I)
_RE_DOM = re.compile(rf"(?:dominan|dominant)\s*:?\s*{NUM}\s*mm", re.I)
_RE_SP = re.compile(rf"S\s*-\s*P\s*:?\s*{RANGE}\s*(?:detik|dtk|s)\b", re.I)
_RE_DUR = re.compile(rf"(?:lama\s+gempa|durasi)\s*:?\s*{RANGE}\s*(?:detik|dtk|s)\b", re.I)
_RE_JENIS_END = re.compile(
    r"\s*(?:,|\bdengan\b|\bterekam\b|\bamplitudo\b|\bS\s*-\s*P\b|\blama\b|\.|$)", re.I)
_RE_TREMOR_NOCOUNT = re.compile(r"^\s*(?:gempa\s+)?(tremor[^,.]*?)\s+terekam\b", re.I)
_DIGIT = re.compile(r"\d")
_RE_NIHIL = re.compile(r"^[-•*\s]*(?:kegempaan|gempa|aktivitas kegempaan)\s+(?:nihil|tidak (?:ada|terekam))\.?$", re.I)


def _f(x: str | None) -> float | None:
    return None if x is None else float(x.replace(",", "."))


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", " ", s).strip()


def canon_jenis(raw: str | None) -> tuple[str | None, bool]:
    if not raw:
        return None, False
    key = re.sub(r"^gempa\s+", "", raw.strip().lower())
    key = re.sub(r"\s+", " ", key)
    if key in JENIS_KANONIK:
        return JENIS_KANONIK[key], True
    return raw.strip(), False


def parse_kalimat(kalimat: str) -> dict:
    """Parse satu kalimat gempa. Selalu mengembalikan dict dengan kunci FIELDS +
    `kalimat`, `yakin`, `jenis_dikenal`, `nihil`, `alasan`."""
    text = _norm(kalimat)
    out: dict = {k: None for k in FIELDS}
    out.update(kalimat=kalimat, yakin=True, jenis_dikenal=False, nihil=False, alasan=[])
    consumed: list[tuple[int, int]] = []

    # Pernyataan "tidak ada gempa" (mis. "- Kegempaan nihil"): bukan angka, tampilkan apa adanya.
    if _RE_NIHIL.match(text):
        out["nihil"] = True
        return out

    m = _RE_COUNT.match(text)
    if m:
        out["jumlah"] = int(m.group(1))
        consumed.append(m.span())
        rest_start = m.end()
        j = _RE_JENIS_END.search(text, rest_start)
        jenis_raw = text[rest_start:j.start()] if j else text[rest_start:]
    else:
        t = _RE_TREMOR_NOCOUNT.match(text)
        jenis_raw = t.group(1) if t else None
        if t:
            consumed.append(t.span(1))
    if jenis_raw:
        consumed.append((text.find(jenis_raw), text.find(jenis_raw) + len(jenis_raw)))
    out["jenis"], out["jenis_dikenal"] = canon_jenis(jenis_raw)

    def take(rx, lo, hi):
        mm = rx.search(text)
        if not mm:
            return
        a = _f(mm.group(1))
        b = _f(mm.group(2)) if mm.lastindex and mm.lastindex >= 2 else None
        out[lo] = a
        if hi:
            out[hi] = b if b is not None else a
        consumed.append(mm.span())

    take(_RE_AMP, "amp_min", "amp_max")
    take(_RE_DOM, "amp_dominan", None)
    take(_RE_SP, "sp_min", "sp_max")
    take(_RE_DUR, "dur_min", "dur_max")

    # Cek: ada angka yang tidak terbaca?
    mask = list(text)
    for a, b in consumed:
        for i in range(max(a, 0), min(b, len(mask))):
            mask[i] = " "
    leftover = "".join(mask)
    if _DIGIT.search(leftover):
        out["yakin"] = False
        out["alasan"].append("ada angka yang tidak terbaca: " + re.sub(r"\s+", " ", leftover).strip())

    # Cek kewajaran
    if out["jenis"] is None:
        out["yakin"] = False
        out["alasan"].append("jenis gempa tidak terbaca")
    if out["jumlah"] is not None and out["jumlah"] < 0:
        out["yakin"] = False
        out["alasan"].append("jumlah negatif")
    for lo, hi in (("amp_min", "amp_max"), ("sp_min", "sp_max"), ("dur_min", "dur_max")):
        if out[lo] is not None and out[hi] is not None and out[lo] > out[hi]:
            out["yakin"] = False
            out["alasan"].append(f"{lo} > {hi}")
    if out["jumlah"] is None and out["amp_min"] is None:
        out["yakin"] = False
        out["alasan"].append("tidak ada jumlah maupun amplitudo")
    if not out["jenis_dikenal"] and out["jenis"] is not None:
        out["alasan"].append("jenis belum ada di kamus (perlu tinjauan)")
    return out


def parse_laporan(deskripsi: list[str] | str | None) -> list[dict]:
    """Parse seluruh `laporan_terakhir.gempa.deskripsi` (list kalimat)."""
    if not deskripsi:
        return []
    if isinstance(deskripsi, str):
        deskripsi = [deskripsi]
    return [parse_kalimat(s) for s in deskripsi if s and s.strip()]
