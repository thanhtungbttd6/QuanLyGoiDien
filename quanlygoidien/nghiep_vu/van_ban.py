"""Chuẩn hoá chữ tiếng Việt: bỏ dấu để so khớp, viết hoa họ tên, gộp khoảng trắng."""

from __future__ import annotations

import re
import unicodedata


def gop_khoang_trang(chu: object) -> str:
    """``"  Nguyễn   Văn  A "`` → ``"Nguyễn Văn A"``; None → ``""``."""
    return " ".join(str(chu if chu is not None else "").split())


def bo_dau(chu: str) -> str:
    """``"Đại đội 1"`` → ``"Dai doi 1"`` (giữ nguyên hoa / thường)."""
    chu = chu.replace("đ", "d").replace("Đ", "D")
    tach = unicodedata.normalize("NFD", chu)
    return "".join(k for k in tach if unicodedata.category(k) != "Mn")


def khoa_so_khop(chu: object) -> str:
    """Khoá so khớp lỏng: bỏ dấu, chữ thường, chỉ giữ chữ / số / dấu ``/``, gộp khoảng trắng.
    ``"Họ và tên"`` → ``"ho va ten"``; ``"SĐT (bố)"`` → ``"sdt bo"``."""
    chu = bo_dau(unicodedata.normalize("NFC", gop_khoang_trang(chu))).lower()
    chu = re.sub(r"[^a-z0-9/]+", " ", chu)
    return " ".join(chu.split())


def viet_hoa_ho_ten(chu: object) -> str:
    """``"nguyễn  văn an"`` → ``"Nguyễn Văn An"``. Giữ chữ hoa giữa từ nếu người nhập cố ý (``"McA"`` hiếm gặp)."""
    tu = unicodedata.normalize("NFC", gop_khoang_trang(chu)).split(" ")
    return " ".join(t[:1].upper() + t[1:].lower() if t else t for t in tu)
