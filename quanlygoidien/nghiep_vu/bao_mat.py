"""Băm mật khẩu cục bộ bằng PBKDF2-SHA256 (thư viện chuẩn, không cần mạng)."""

from __future__ import annotations

import hashlib
import hmac
import os

_VONG_LAP = 200_000


def bam_mat_khau(mat_khau: str, muoi: bytes | None = None) -> tuple[str, str]:
    muoi = muoi or os.urandom(16)
    bam = hashlib.pbkdf2_hmac("sha256", mat_khau.encode("utf-8"), muoi, _VONG_LAP)
    return bam.hex(), muoi.hex()


def kiem_tra_mat_khau(mat_khau: str, bam_hex: str, muoi_hex: str) -> bool:
    bam, _ = bam_mat_khau(mat_khau, bytes.fromhex(muoi_hex))
    return hmac.compare_digest(bam, bam_hex)
