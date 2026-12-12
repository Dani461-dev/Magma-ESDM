"""Butir rekomendasi kajian dan kategori tindakan bantu (panduan v3.5, P4).

Memecah teks rekomendasi PVMBG per butir, memberi kategori berbasis aturan (multi-label), dan menghitung
"jenis tindakan terbanyak" sebagai HITUNGAN (x dari N), bukan persen dan bukan penilaian. Kategori adalah
"kategori bantu Lensa, bukan klasifikasi resmi PVMBG"; teks butir selalu ditampilkan apa adanya.

    python -m gerakantanah.butir bangun            # isi tabel rekomendasi_butir di snapshot.sqlite
    python -m gerakantanah.butir ringkas "GARUT"   # hitungan per kategori
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import Counter

from lensa.gateway import DB_PATH

SUMBER = "MAGMA Indonesia, PVMBG"
LABEL = "Kategori bantu Lensa, bukan klasifikasi resmi PVMBG"
CATATAN = ("Satu butir dapat masuk lebih dari satu kategori. Butir yang tidak cocok aturan mana pun dihitung "
           "sebagai 'tidak_terkategori' dan tetap ditampilkan. Kategori diberikan otomatis oleh aturan dan dapat keliru "
           "(lihat halaman Metode & Evaluasi untuk tingkat kesalahannya). Hitungan menunjukkan seberapa sering suatu jenis "
           "tindakan disebut dalam kajian, bukan seberapa penting tindakan itu. Aplikasi ini bukan kanal "
           "peringatan resmi PVMBG.")

KATEGORI = {
    "relokasi": "Relokasi atau pengungsian warga",
    "larangan_membangun": "Larangan atau pembatasan membangun dan beraktivitas",
    "drainase_air": "Drainase dan pengendalian air",
    "perkuatan_lereng": "Penataan atau perkuatan lereng",
    "vegetasi": "Vegetasi dan tata guna lahan",
    "pemantauan_hujan": "Kewaspadaan dan pemantauan saat hujan",
    "sosialisasi_rambu": "Sosialisasi, rambu, dan arahan BPBD",
    "kajian_lanjutan": "Kajian atau penyelidikan lanjutan",
    "penanganan_darurat": "Penanganan darurat dan infrastruktur",
    "kelayakan_lahan": "Kelayakan lahan relokasi",
}
LAINNYA = "tidak_terkategori"
PENGANTAR = "pengantar"

_PREFIX = re.compile(r"^\s*(?:\(?\d{1,2}[.)]|\(?[a-z][.)]|[-•*–])\s+", re.I)
_RE_PENGANTAR = re.compile(
    r"(?:disarankan|direkomendasikan|rekomendasi(?:kan)?|sebagai berikut|berikut)\s*:?\s*$", re.I)
_RE_AWAL_PENGANTAR = re.compile(r"^(?:Berdasarkan|Mengingat|Untuk (?:menghindari|mengurangi|meminimalisir))\b", re.I)


def _bersih(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = _PREFIX.sub("", s)
    return s.rstrip(" ;,").strip()


def pecah_butir(teks: str | None) -> list[dict]:
    """Satu butir per baris; baris lanjutan (huruf kecil) digabung. Mengembalikan [{teks, pengantar}]."""
    if not teks:
        return []
    baris: list[str] = []
    for raw in re.split(r"[\r\n]+", teks):
        r = raw.strip()
        if not r:
            continue
        if baris and r[:1].islower() and not baris[-1].rstrip().endswith((".", ":", ";")):
            baris[-1] += " " + r
        else:
            baris.append(r)
    out = []
    for b in baris:
        b = _bersih(b)
        if len(b.split()) < 4:        # judul bagian ("Rekomendasi", "Kesimpulan") bukan butir
            continue
        pengantar = b.rstrip().endswith(":") or (
            bool(_RE_AWAL_PENGANTAR.match(b)) and bool(_RE_PENGANTAR.search(b)))
        out.append({"teks": b, "pengantar": pengantar})
    return out


# ---------------------------------------------------------------------------------------- aturan
_R = lambda p: re.compile(p, re.I)  # noqa: E731
# Butir yang bukan tindakan: keterangan gambar/foto, dan pernyataan wewenang PVMBG (bukan rekomendasi tindakan)
_RE_BUKAN_TINDAKAN = _R(r"^(?:gambar|foto|tabel|peta|lampiran)\s*\d|"
                        r"\b(?:PVMBG|Pusat Vulkanologi|Badan Geologi)\b[^.]{0,120}\b(?:hanya menyampaikan|tidak (?:berhak|memiliki kewenangan))\b|"
                        r"\bdapat (?:diunduh|didownload)\b|\bterima kasih\b")
_NOMINA_RELOKASI = r"(?<!lahan )(?<!lokasi )(?<!kawasan )(?<!calon )(?<!huntap )(?<!rencana )(?<!area )"

ATURAN: dict[str, list[re.Pattern]] = {
    "kelayakan_lahan": [
        # lahan/lokasi/kawasan relokasi + kata penilaian kondisi lahan (bukan sekadar menyebut kata relokasi)
        _R(r"\b(?:lahan|lokasi|kawasan|calon lahan)\b[^.;]{0,25}\brelokasi\b[^.;]{0,160}\b(?:layak|dapat (?:digunakan|dijadikan|dimanfaatkan)|daya dukung|kelerengan|terjal|landai|litologi|karakteristik|syarat|direkomendasikan|tidak dijumpai|aman)\b"),
        _R(r"\b(?:layak|dapat (?:digunakan|dijadikan|dimanfaatkan)|syarat)\b[^.;]{0,80}\b(?:lahan|lokasi|kawasan)\b[^.;]{0,25}\brelokasi\b"),
        _R(r"\bcalon lahan\b[^.;]{0,160}\b(?:layak|dapat|direkomendasikan|syarat|daya dukung)\b"),
        _R(r"\blahan alternatif\b|\bluas lahan yang direkomendasikan\b"),
    ],
    "relokasi": [
        _R(_NOMINA_RELOKASI + r"\brelokasi\b"), _R(r"\bdirelokasi\b"), _R(r"\bmengungsi\b"), _R(r"\bpengungsian\b"),
        _R(r"\bdipindahkan\b(?![^.;]{0,15}\b(?:jalan|jalur)\b)"), _R(r"\bpindah(?:kan)?\b[^.;]{0,30}\b(?:rumah|warga|permukiman|pemukiman)\b"),
        _R(r"\bmengosongkan\b"), _R(r"\bevakuasi (?:warga|masyarakat)\b|\btempat evakuasi\b"), _R(r"\bbergeser ke\b"),
    ],
    "larangan_membangun": [
        _R(r"\btidak\s+(?:boleh\s+|diperbolehkan\s+|dibenarkan\s+|disarankan\s+|menambah\s+)?(?:mengembangkan|membangun|mendirikan|melakukan|beraktivitas|beraktifitas|dijadikan|menjadikan|memotong|menebang|membuat|bangunan|menambah)\b"),
        _R(r"\bdilarang\b|\bmelarang\b|\bpembatasan\b|\bmembatasi\b"),
        _R(r"\b(?:hindari|dihindari|menghindari|menghindarkan)\b[^.;]{0,30}\b(?:membangun|pembangunan|bangunan|permukiman|pemukiman|mendirikan|pemotongan)\b"),
        _R(r"\bagar tidak\b[^.;]{0,40}\b(?:dijadikan|dibangun|dikembangkan|beraktivitas|beraktifitas)\b"),
        _R(r"\btidak\s+(?:di)?(?:jadikan|bangun|kembangkan)\b"), _R(r"\btidak boleh\b"),
        _R(r"\b(?:jalan|jalur|akses|kawasan|area|lokasi)\b[^.;]{0,20}\b(?:ditutup|dialihkan)\b|\bpenutupan (?:jalan|jalur|akses|kawasan|area)\b|\bpengalihan (?:jalan|jalur)\b"),
        _R(r"\bjarak aman\b|\bsepadan\b|\bbuffer\b"), _R(r"\bjumlah unit bangunan\b|\bkonstruksi ringan\b|\btipe bangunan\b|\bpondasi\b[^.;]{0,30}\bbatuan dasar\b"),
        _R(r"\b(?:pemotongan|memotong|penyayatan|menyayat|pengupasan)\b[^.;]{0,30}\blereng\b"), _R(r"\bmendirikan bangunan\b[^.;]{0,40}\b(?:tanah asli|harus)\b"),
        _R(r"\blahan basah\b|\bpemanfaatan air tanah\b"),
    ],
    "drainase_air": [
        _R(r"\bdrainase\b"), _R(r"\bsaluran\b"), _R(r"\bair (?:permukaan|rembesan|hujan|limbah|tanah)\b"),
        _R(r"\bkedap air\b"), _R(r"\bparit\b|\bselokan\b"), _R(r"\bperesapan\b|\binfiltrasi\b"), _R(r"\baliran air\b"),
        _R(r"\bmengalirkan\b|\bpengaliran\b|\bmengarahkan aliran\b"), _R(r"\bkolam\b"),
        _R(r"\bpemipaan\b|\bsumur resapan\b|\bnormalisasi\b[^.;]{0,20}\b(?:sungai|alur|saluran|aliran)\b|\bdigenangi\b|\bgenangan\b|\blimpasan\b"),
        _R(r"\bsawah\b|\bpesawahan\b|\btalud\b[^.;]{0,30}\bsungai\b"),
    ],
    "perkuatan_lereng": [
        _R(r"\btembok penahan\b|\bdinding penahan\b|\bpenahan (?:longsor|tebing|tanah|lereng)\b|\btalud\b"), _R(r"\bterasering\b|\bberjenjang\b|\bundakan\b|\bsengkedan\b"),
        _R(r"\bperkuatan\b|\bpenguatan\b|\bdiperkuat\b"), _R(r"\bpenataan lereng\b|\bpelandaian\b|\bmelandaikan\b"),
        _R(r"\bpemadatan\b|\bdipadatkan\b"), _R(r"\b(?:menutup|ditutup|diisi|diisi dan ditutup)\b[^.;]{0,30}\bretakan\b|\bretakan\b[^.;]{0,60}\b(?:ditutup|diisi|ditimbun|menutup)\b"),
        _R(r"\bbronjong\b|\bgabion\b|\bsoil nailing\b|\bterpal\b|\bplastik\b"), _R(r"\bmenggeser jalan\b"),
        _R(r"\brekayasa (?:geologi )?teknik\b|\bpengurangan beban\b"),
    ],
    "vegetasi": [
        _R(r"\bvegetasi\b|\brevegetasi\b"), _R(r"\btanaman\b"), _R(r"\bpenghijauan\b|\breboisasi\b|\bpenanaman\b|\bmenanam\b|\bmenanami\b|\bditanami\b|\bpenanami\b"),
        _R(r"\bberakar (?:dalam|kuat)\b"), _R(r"\btata ?guna lahan\b|\btataguna\b|\bpenggunaan lahan\b"), _R(r"\bpohon\b|\bpepohonan\b|\brerumputan\b|\bhutan\b|\bbambu\b"),
    ],
    "pemantauan_hujan": [
        # kewaspadaan dihitung hanya bila dikaitkan dengan hujan, retakan, atau perkembangan gerakan tanah
        _R(r"\b(?:waspada|kewaspadaan|kesiapsiagaan|siaga)\b[^.;]{0,100}\b(?:hujan|retakan|berkembang|perkembangan|perluasan|meluas|longsor)\b"),
        _R(r"\b(?:hujan|retakan|berkembang|perkembangan|perluasan|meluas)\b[^.;]{0,100}\b(?:waspada|kewaspadaan|kesiapsiagaan|siaga)\b"),
        _R(r"\bpemantauan\b|\bmemantau\b|\bmonitoring\b|\bmengamati\b|\bpengamatan\b"),
        _R(r"\bmelaporkan\b|\blaporkan\b|\bmelapor\b"),
    ],
    "sosialisasi_rambu": [
        _R(r"\bsosialisasi\b"), _R(r"\brambu\b"), _R(r"\bpapan (?:peringatan|informasi)\b"),
        _R(r"\bBPBD\b|\bpemerintah daerah\b|\baparat pemerintah\b|\bpemda\b|\barahan\b|\bdihimbau\b"), _R(r"\bedukasi\b|\bpelatihan\b|\bpenyuluhan\b"),
        _R(r"\bsistem peringatan dini\b|\bperingatan dini\b|\bEWS\b"),
    ],
    "kajian_lanjutan": [
        _R(r"\bpenyelidikan\b"), _R(r"\b(?:kajian|studi|survei|survey|investigasi|analisis)\b[^.;]{0,40}\b(?:lanjut|lebih lanjut|rinci|detail|detil|geologi teknik|geoteknik|mendalam|teknis|terlebih dahulu)\b"),
        _R(r"\bsetelah dilakukan (?:kajian|penyelidikan)\b|\bberdasarkan (?:hasil )?(?:kajian|penyelidikan) (?:lanjut|rinci)\b"),
        _R(r"\bpemetaan (?:detail|rinci)\b|\bpengeboran\b|\buji (?:laboratorium|tanah|geoteknik)\b|\bpemeriksaan teknis\b"),
        _R(r"\bperlu(?:nya)? (?:dilakukan )?(?:kajian|penyelidikan|studi)\b"),
    ],
    "penanganan_darurat": [
        _R(r"\bpenanganan (?:darurat|longsoran|pasca|bencana)\b|\bdarurat\b"), _R(r"\bevakuasi (?:korban)\b|\bpencarian\b|\btertimbun\b|\bkorban\b"),
        _R(r"\bpembersihan\b|\bmembersihkan\b|\bpembukaan jalan\b"), _R(r"\bnormalisasi\b"),
        _R(r"\b(?:perbaikan|memperbaiki|diperbaiki|diperkuat)\b[^.;]{0,25}\b(?:rumah|jalan|jembatan|bangunan|infrastruktur|fasilitas)\b|\bpembangunan kembali\b|\brehabilitasi\b|\brekonstruksi\b"),
        _R(r"\bjalur alternatif\b|\bpengendali sedimen\b|\bpengendalian sedimen\b|\bsabo\b|\bcheck dam\b|\bmitigasi struktural\b|\bjembatan\b|\binfrastruktur\b|\bjalan baru\b|\bpembuatan jalan\b"),
    ],
}


def kategori_butir(teks: str) -> list[str]:
    """Kategori (multi-label) menurut aturan. Daftar kosong -> pemanggil menulis `tidak_terkategori`."""
    if _RE_BUKAN_TINDAKAN.search(teks.strip()):
        return []
    return [k for k, pola in ATURAN.items() if any(p.search(teks) for p in pola)]


# ---------------------------------------------------------------------------------------- tabel
def siapkan(con: sqlite3.Connection) -> None:
    con.executescript("""
        CREATE TABLE IF NOT EXISTS rekomendasi_butir (
            id TEXT PRIMARY KEY, kajian_id TEXT NOT NULL, no INTEGER NOT NULL, teks TEXT NOT NULL,
            pengantar INTEGER NOT NULL, kategori_json TEXT NOT NULL, kabupaten_kota TEXT, provinsi TEXT,
            turunan INTEGER NOT NULL DEFAULT 1);
        CREATE INDEX IF NOT EXISTS ix_butir_kab ON rekomendasi_butir(kabupaten_kota);
    """)


def id_butir(kajian_id: str, no: int) -> str:
    return f"{kajian_id[:8]}-{no:02d}"


def semua_butir(con: sqlite3.Connection) -> list[dict]:
    out = []
    for kid, kab, prov, teks in con.execute(
            "SELECT id, kabupaten_kota, provinsi, rekomendasi_teks FROM kajian "
            "WHERE rekomendasi_teks IS NOT NULL ORDER BY id"):
        for n, b in enumerate(pecah_butir(teks), 1):
            out.append({"id": id_butir(kid, n), "kajian_id": kid, "no": n, "teks": b["teks"],
                        "pengantar": b["pengantar"], "kabupaten_kota": kab, "provinsi": prov})
    return out


def bangun(con: sqlite3.Connection) -> dict:
    siapkan(con)
    bs = semua_butir(con)
    con.execute("DELETE FROM rekomendasi_butir")
    con.executemany(
        "INSERT INTO rekomendasi_butir VALUES (?,?,?,?,?,?,?,?,1)",
        [(b["id"], b["kajian_id"], b["no"], b["teks"], int(b["pengantar"]),
          json.dumps([] if b["pengantar"] else kategori_butir(b["teks"]), ensure_ascii=False),
          b["kabupaten_kota"], b["provinsi"]) for b in bs])
    con.commit()
    return {"butir": len(bs), "pengantar": sum(b["pengantar"] for b in bs)}


def _nama_wilayah(kabupaten: str) -> list[str]:
    """Nama dicocokkan PERSIS (huruf besar semua), dengan atau tanpa awalan Kabupaten/Kota. Tidak ada LIKE,
    supaya 'Bandung' tidak ikut menangkap 'Bandung Barat'."""
    k = re.sub(r"\s+", " ", kabupaten.strip().upper())
    k = re.sub(r"^(?:KABUPATEN|KAB\.?|KOTA)\s+", "", k)
    return [k, f"KABUPATEN {k}", f"KOTA {k}"]


def _hitung(rows: list[tuple]) -> dict:
    n_butir, kajian = len(rows), {r[0] for r in rows}
    per_butir, per_kajian = Counter(), {k: set() for k in kajian}
    for kid, kj in rows:
        ks = json.loads(kj) or [LAINNYA]
        per_butir.update(ks)
        per_kajian[kid].update(ks)
    daftar = [{"kategori": k, "nama": KATEGORI.get(k, "Tidak masuk kategori mana pun"),
               "butir": n, "dari_butir": n_butir,
               "kajian": sum(1 for s in per_kajian.values() if k in s), "dari_kajian": len(kajian)}
              for k, n in per_butir.most_common()]
    return {"jumlah_butir": n_butir, "jumlah_kajian": len(kajian), "kategori": daftar}


def jenis_terbanyak(con: sqlite3.Connection, kabupaten: str, bandingkan_lainnya: bool = False) -> dict:
    """Hitungan per kategori (x dari N butir, y dari M kajian) untuk satu kabupaten/kota; bukan persen dan bukan
    peringkat kepentingan. `bandingkan_lainnya` menambahkan blok `pembanding` = semua kabupaten/kota LAIN digabung.
    Gagal-tertutup: tabel belum dibangun atau tidak ada butir -> status, bukan hitungan nol."""
    dasar = {"sumber": SUMBER, "turunan": True, "label": LABEL, "catatan": CATATAN}
    nama = _nama_wilayah(kabupaten)
    ph = ",".join("?" * len(nama))
    try:
        rows = con.execute(
            f"SELECT kajian_id, kategori_json FROM rekomendasi_butir WHERE pengantar=0 AND upper(kabupaten_kota) IN ({ph})",
            nama).fetchall()
    except sqlite3.OperationalError:
        return {**dasar, "status": "tidak_tersedia", "alasan": "tabel butir belum dibangun"}
    if not rows:
        return {**dasar, "status": "tidak_ada_butir", "wilayah": kabupaten,
                "alasan": "tidak ada butir rekomendasi tersedia untuk wilayah ini; bukan berarti tidak ada kajian"}
    out = {**dasar, "status": "ada", "wilayah": kabupaten, **_hitung(rows)}
    if bandingkan_lainnya:
        lain = con.execute(
            f"SELECT kajian_id, kategori_json FROM rekomendasi_butir WHERE pengantar=0 AND "
            f"upper(coalesce(kabupaten_kota,'')) NOT IN ({ph}) AND kabupaten_kota IS NOT NULL", nama).fetchall()
        out["pembanding"] = {"keterangan": "semua kabupaten/kota lain yang ada di data, digabung", **_hitung(lain)}
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    con = sqlite3.connect(DB_PATH)
    if cmd == "bangun":
        print(bangun(con))
    elif cmd == "ringkas" and len(sys.argv) > 2:
        r = jenis_terbanyak(con, sys.argv[2], bandingkan_lainnya=True)
        print(r["status"], r.get("jumlah_butir"), "butir,", r.get("jumlah_kajian"), "kajian")
        for k in r.get("kategori", []):
            print(f"  {k['butir']:3d}/{k['dari_butir']} butir, {k['kajian']}/{k['dari_kajian']} kajian  {k['kategori']}")
        if "pembanding" in r:
            print("pembanding:", r["pembanding"]["jumlah_butir"], "butir,", r["pembanding"]["jumlah_kajian"], "kajian")
            for k in r["pembanding"]["kategori"][:6]:
                print(f"  {k['butir']:4d}/{k['dari_butir']} butir, {k['kajian']}/{k['dari_kajian']} kajian  {k['kategori']}")
    else:
        print(__doc__)
