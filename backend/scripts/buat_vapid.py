"""Buat pasangan kunci VAPID untuk Web Push.

    python scripts/buat_vapid.py

Salin dua baris keluaran ke .env (jangan di-commit). Kunci publik juga dikirim ke browser
lewat /api/push/kunci, jadi frontend tidak perlu dikonfigurasi terpisah.
"""
from __future__ import annotations

import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def main() -> None:
    kunci = ec.generate_private_key(ec.SECP256R1())
    privat = kunci.private_numbers().private_value.to_bytes(32, "big")
    publik = kunci.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    print(f"VAPID_PUBLIC_KEY={_b64url(publik)}")
    print(f"VAPID_PRIVATE_KEY={_b64url(privat)}")


if __name__ == "__main__":
    main()
