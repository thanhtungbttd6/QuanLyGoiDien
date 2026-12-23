"""Chuẩn hoá và kiểm tra số điện thoại Việt Nam (lưu dạng chỉ chữ số, bắt đầu bằng 0)."""

from __future__ import annotations

import re


def chuan_hoa(so: str | None) -> str:
    """``+84 912.345.678`` / ``84912345678`` / ``0912 345 678`` → ``0912345678``."""
    if not so:
        return ""
    chu_so = re.sub(r"\D", "", so)
    if chu_so.startswith("84") and len(chu_so) in (11, 12):
        chu_so = "0" + chu_so[2:]
    return chu_so


def hop_le(so: str | None) -> bool:
    """Di động 10 số (0 + 9 số) hoặc cố định 10–11 số, đều bắt đầu bằng 0."""
    chu_so = chuan_hoa(so)
    return bool(re.fullmatch(r"0\d{9,10}", chu_so))


def dinh_dang(so: str | None) -> str:
    """Hiển thị dễ đọc: ``0912345678`` → ``0912 345 678``."""
    chu_so = chuan_hoa(so)
    if len(chu_so) == 10:
        return f"{chu_so[:4]} {chu_so[4:7]} {chu_so[7:]}"
    if len(chu_so) == 11:
        return f"{chu_so[:3]} {chu_so[3:7]} {chu_so[7:]}"
    return so or ""
