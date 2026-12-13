"""Login Admin BPBD: satu akun per pegawai, satu dashboard per instansi.

- Kata sandi disimpan sebagai hash scrypt di database, tidak pernah teks asli.
- Token sesi acak; server hanya menyimpan SHA-256 dari token, jadi isi database
  tidak bisa dipakai untuk masuk. Sesi berakhir setelah ADMIN_SESSION_HOURS dan bisa dicabut (keluar).
- Setiap permintaan memeriksa ulang akun dan instansinya masih aktif, jadi akun yang
  dinonaktifkan langsung kehilangan akses.
- Percobaan gagal dibatasi per alamat IP.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
from collections import deque

from .. import config, db

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1

BATAS_GAGAL = 5
JENDELA_GAGAL_DETIK = 15 * 60

_gagal: dict[str, deque[float]] = {}
_gagal_lock = threading.Lock()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def buat_hash(password: str, *, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=32)
    # Pemisah ":" (bukan "$") supaya aman di .env Docker Compose, yang membaca "$" sebagai variabel.
    return f"scrypt:{SCRYPT_N}:{SCRYPT_R}:{SCRYPT_P}:{_b64(salt)}:{_b64(digest)}"


def cocok(password: str, tersimpan: str) -> bool:
    try:
        pemisah = ":" if tersimpan.startswith("scrypt:") else "$"
        skema, n, r, p, salt_b64, hash_b64 = tersimpan.strip().strip('"').split(pemisah)
        if skema != "scrypt":
            return False
        salt = base64.b64decode(salt_b64)
        harapan = base64.b64decode(hash_b64)
        hitung = hashlib.scrypt(
            password.encode(), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(harapan)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(hitung, harapan)


def aktif() -> bool:
    """Admin menyala kalau ada minimal satu akun petugas aktif."""
    return db.hitung_akun_aktif() > 0


def terkunci(ip: str) -> int:
    """Detik tersisa sebelum IP boleh mencoba lagi (0 = boleh)."""
    sekarang = time.time()
    with _gagal_lock:
        antrian = _gagal.get(ip)
        if not antrian:
            return 0
        while antrian and sekarang - antrian[0] > JENDELA_GAGAL_DETIK:
            antrian.popleft()
        if len(antrian) < BATAS_GAGAL:
            return 0
        return int(JENDELA_GAGAL_DETIK - (sekarang - antrian[0])) + 1


def catat_gagal(ip: str) -> None:
    with _gagal_lock:
        _gagal.setdefault(ip, deque()).append(time.time())


def reset_gagal(ip: str) -> None:
    with _gagal_lock:
        _gagal.pop(ip, None)


# Hash tiruan: dihitung juga saat nama pengguna tidak ada, supaya lama respons
# tidak membocorkan nama pengguna mana yang terdaftar.
_HASH_TIRUAN = buat_hash("tiruan-" + secrets.token_hex(8))

PERAN = ("koordinator", "petugas")
MIN_PANJANG_SANDI = 10
_HURUF_SEMENTARA = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"


def periksa_login(username: str, password: str) -> dict | None:
    """Kembalikan akun (dengan data instansinya) bila nama pengguna dan kata sandi cocok dan akunnya aktif."""
    akun = db.get_akun_by_username(username.strip())
    sandi_ok = cocok(password, akun["password_hash"] if akun else _HASH_TIRUAN)
    if not (akun and sandi_ok and akun["aktif"] and akun["instansi_aktif"]):
        return None
    return akun


def buat_sandi_sementara() -> str:
    return "".join(secrets.choice(_HURUF_SEMENTARA) for _ in range(12))


def sandi_baru_sah(sandi: str) -> str | None:
    """Pesan kesalahan, atau None kalau kata sandi baru memenuhi syarat."""
    if len(sandi) < MIN_PANJANG_SANDI:
        return f"Kata sandi baru minimal {MIN_PANJANG_SANDI} karakter."
    if sandi.isdigit() or len(set(sandi)) < 4:
        return "Kata sandi baru terlalu mudah ditebak. Campurkan huruf dan angka."
    return None


def label_petugas(akun: dict) -> str:
    return f"{akun['nama']} ({akun['instansi']})"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def buka_sesi(akun: dict) -> tuple[str, float]:
    token = secrets.token_urlsafe(32)
    kedaluwarsa = time.time() + config.ADMIN_SESSION_HOURS * 3600
    db.simpan_sesi(hash_token(token), akun["id"], label_petugas(akun), kedaluwarsa)
    db.catat_masuk_terakhir(akun["id"])
    return token, kedaluwarsa


def sesi_dari_token(token: str) -> dict | None:
    if not token:
        return None
    sesi = db.ambil_sesi(hash_token(token))
    if not sesi or sesi.get("dicabut") or sesi["kedaluwarsa_at"] < time.time():
        return None
    if not (sesi["akun_aktif"] and sesi["instansi_aktif"]):
        return None
    sesi["petugas"] = label_petugas(sesi)
    sesi["wajib_ganti"] = bool(sesi["wajib_ganti"])
    return sesi


def tutup_sesi(token: str) -> None:
    db.cabut_sesi(hash_token(token))
