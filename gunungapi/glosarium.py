"""Penjelasan istilah gempa untuk orang awam.

PENTING: halaman glosarium MAGMA (magma.esdm.go.id/glossary, /glosarium) mengembalikan
404 saat dicek 11 Des 2026, sehingga teks di bawah BUKAN kutipan resmi. Semua entri
berstatus `perlu_verifikasi=True` dan ditampilkan dengan label
"Penjelasan Lensa, bukan glosarium resmi PVMBG". Ganti dengan kutipan resmi + tautan
bila glosarium PVMBG ditemukan.

Aturan penulisan: hanya menjelaskan apa yang dicatat alat, tanpa menilai
(tanpa "tinggi", "meningkat", "berbahaya", "aman", "normal").
"""

SUMBER_LABEL = "Penjelasan Lensa, bukan glosarium resmi PVMBG (perlu verifikasi)"

PENJELASAN = {
    "Letusan/Erupsi": "Getaran yang tercatat saat gunung melontarkan material (abu, batu, gas) dari kawah.",
    "Awan Panas Letusan": "Getaran yang tercatat bersamaan dengan awan panas yang terbentuk saat letusan.",
    "Awan Panas Guguran": "Getaran yang tercatat saat runtuhan material panas meluncur menuruni lereng.",
    "Guguran": "Getaran yang tercatat saat batuan atau material lava runtuh dan menggelinding di lereng.",
    "Hembusan": "Getaran yang tercatat saat gas atau uap keluar dari kawah.",
    "Harmonik": "Getaran dengan pola gelombang teratur yang tercatat seismograf.",
    "Tremor Harmonik": "Getaran menerus dengan pola gelombang teratur yang tercatat seismograf.",
    "Tremor Non-Harmonik": "Getaran menerus dengan pola gelombang tidak teratur yang tercatat seismograf.",
    "Tremor Menerus": "Getaran kecil yang tercatat terus-menerus selama periode pengamatan.",
    "Tremor": "Getaran yang tercatat terus-menerus dalam rentang waktu tertentu.",
    "Low Frequency": "Gempa dengan frekuensi gelombang rendah yang tercatat di bawah gunung api.",
    "Hybrid/Fase Banyak": "Gempa dengan campuran beberapa pola gelombang yang tercatat di bawah gunung api.",
    "Vulkanik Dangkal": "Gempa yang sumbernya diperkirakan dekat permukaan di bawah gunung api.",
    "Vulkanik Dalam": "Gempa yang sumbernya diperkirakan lebih dalam di bawah gunung api.",
    "Tektonik Lokal": "Gempa akibat pergeseran batuan di sekitar wilayah gunung, bukan dari dalam gunung api.",
    "Tektonik Jauh": "Gempa dari sumber yang jauh dari gunung api, yang ikut terekam seismograf gunung.",
    "Tektonik Terasa": "Gempa tektonik yang getarannya dirasakan orang di sekitar pos pengamatan.",
    "Terasa": "Gempa yang getarannya dirasakan orang di sekitar pos pengamatan.",
    "Getaran Banjir": "Getaran yang tercatat saat aliran air atau lahar melewati sungai di sekitar gunung.",
    "Tornillo": "Gempa dengan bentuk gelombang meruncing panjang seperti sekrup pada rekaman seismograf.",
    "Very Long Period": "Gempa dengan periode gelombang sangat panjang yang tercatat seismograf.",
}

ISTILAH_UKUR = {
    "amplitudo": "Besar simpangan gelombang pada rekaman seismograf, dalam milimeter (mm).",
    "lama gempa": "Berapa lama getaran tercatat, dalam detik.",
    "S-P": "Selisih waktu tiba gelombang S dan gelombang P (detik); dipakai untuk memperkirakan jarak sumber gempa.",
    "dominan": "Nilai amplitudo yang paling sering tercatat selama periode pengamatan.",
}


def penjelasan(jenis: str | None) -> dict:
    teks = PENJELASAN.get(jenis or "")
    return {"teks": teks, "sumber": SUMBER_LABEL if teks else None, "perlu_verifikasi": True}
