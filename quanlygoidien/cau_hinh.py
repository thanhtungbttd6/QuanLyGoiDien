"""Đường dẫn dữ liệu và tài nguyên.

Dữ liệu mặc định lưu ở thư mục ``du-lieu`` tại gốc dự án (đã có trong .gitignore).
Bản đóng gói (.exe) lưu dữ liệu ở ``%LOCALAPPDATA%\\SoGoiDien`` nên cài bản mới đè lên, gỡ phần mềm đều không mất dữ liệu.
Đặt biến môi trường ``QLGD_THU_MUC_DU_LIEU`` để dùng thư mục khác (dùng khi kiểm thử).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

TEN_PHAN_MEM = "Sổ gọi điện"
MA_PHAN_MEM = "SoGoiDien"         # tên file .exe, tên thư mục dữ liệu trên máy khách
TEN_DAY_DU = "Phần mềm quản lý gọi điện thoại chiến sĩ"

_GOI = Path(__file__).resolve().parent          # quanlygoidien/
_GOC_DU_AN = _GOI.parent                        # thư mục dự án
DA_DONG_GOI = bool(getattr(sys, "frozen", False))  # đang chạy từ bản đóng gói (PyInstaller)


def thu_muc_tai_nguyen() -> Path:
    if DA_DONG_GOI:
        return Path(getattr(sys, "_MEIPASS", _GOI)) / "quanlygoidien" / "tai_nguyen"
    return _GOI / "tai_nguyen"


def thu_muc_ung_dung(ten: str) -> Path:
    """``%LOCALAPPDATA%\\<ten>`` trên Windows."""
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / ten


def thu_muc_du_lieu() -> Path:
    tu_bien = os.environ.get("QLGD_THU_MUC_DU_LIEU")
    if tu_bien:
        thu_muc = Path(tu_bien)
    elif DA_DONG_GOI:
        thu_muc = thu_muc_ung_dung(MA_PHAN_MEM)
    else:
        thu_muc = _GOC_DU_AN / "du-lieu"
    thu_muc.mkdir(parents=True, exist_ok=True)
    return thu_muc


# Hai sổ tách riêng: sổ thật của đơn vị và sổ mẫu (tên, số giả) để trưng bày
FILE_SO = {"that": "so-goi-dien.db", "mau": "so-mau.db"}


def duong_dan_csdl(loai: str = "that") -> Path:
    return thu_muc_du_lieu() / FILE_SO[loai]


def so_dang_dung() -> str:
    """Sổ mở lần trước: ``that`` | ``mau``. Chưa chọn lần nào thì là sổ thật."""
    try:
        loai = (thu_muc_du_lieu() / "so-dang-dung.txt").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        loai = ""
    return loai if loai in FILE_SO else "that"


def ghi_so_dang_dung(loai: str) -> None:
    (thu_muc_du_lieu() / "so-dang-dung.txt").write_text(loai, encoding="utf-8")


def thu_muc_bao_cao() -> Path:
    thu_muc = thu_muc_du_lieu() / "bao-cao"
    thu_muc.mkdir(parents=True, exist_ok=True)
    return thu_muc


def thu_muc_sao_luu() -> Path:
    thu_muc = thu_muc_du_lieu() / "sao-luu"
    thu_muc.mkdir(parents=True, exist_ok=True)
    return thu_muc
