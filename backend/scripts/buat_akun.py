"""Buat instansi dan akun petugas Admin BPBD.

    python scripts/buat_akun.py --instansi "BPBD Garut" --kabupaten "Kabupaten Garut" \\
        --username dani --nama "Dani" --peran koordinator

Dipakai sekali untuk koordinator pertama sebuah instansi. Setelah itu koordinator menambah
pegawai lain dari dashboard (/app/bpbd). Tidak ada pendaftaran mandiri: siapa pun bisa
mengaku "BPBD Garut", jadi akun hanya dibuat oleh pengelola server atau koordinator.

Kata sandi diminta tanpa tampil di layar (atau dari variabel LENSA_AKUN_SANDI untuk skrip).
Akun baru wajib mengganti kata sandi saat masuk pertama kali.
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402
from app.services import admin_auth  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--instansi", required=True, help='Nama instansi, mis. "BPBD Garut"')
    ap.add_argument("--kabupaten", required=True, help='Wilayah, persis seperti di gazetir desa, mis. "Kabupaten Garut"')
    ap.add_argument("--username", required=True, help="Huruf kecil, angka, titik, garis bawah (3-32 karakter)")
    ap.add_argument("--nama", required=True, help="Nama lengkap pegawai")
    ap.add_argument("--peran", choices=admin_auth.PERAN, default="koordinator")
    ap.add_argument("--tanpa-ganti", action="store_true", help="Jangan wajibkan ganti kata sandi saat masuk pertama")
    a = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9._]{3,32}", a.username):
        sys.exit("Nama pengguna harus 3-32 karakter: huruf kecil, angka, titik, atau garis bawah.")
    sandi = os.environ.get("LENSA_AKUN_SANDI") or getpass.getpass("Kata sandi (minimal 10 karakter): ")
    if not os.environ.get("LENSA_AKUN_SANDI") and getpass.getpass("Ulangi kata sandi: ") != sandi:
        sys.exit("Kata sandi tidak sama.")
    masalah = admin_auth.sandi_baru_sah(sandi)
    if masalah:
        sys.exit(masalah)

    instansi_id = db.buat_instansi(a.instansi.strip(), a.kabupaten.strip())
    try:
        db.buat_akun(
            instansi_id, a.username, a.nama.strip(), a.peran, admin_auth.buat_hash(sandi),
            wajib_ganti=not a.tanpa_ganti,
        )
    except sqlite3.IntegrityError:
        sys.exit(f"Nama pengguna '{a.username}' sudah dipakai.")
    print(f"Akun '{a.username}' ({a.peran}) dibuat untuk {a.instansi} ({a.kabupaten}).")
    if not a.tanpa_ganti:
        print("Akun ini wajib mengganti kata sandi saat masuk pertama kali.")


if __name__ == "__main__":
    main()
