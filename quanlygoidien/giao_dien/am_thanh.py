"""Âm thanh hiệu ứng: ``phat("thanh_cong")``. Phát không chặn giao diện.

Windows dùng ``winsound`` (thư viện chuẩn, không cần cài thêm). Máy khác: im lặng.
Bật / tắt lưu ở ``thong_tin.am_thanh`` (nút loa cuối thanh điều hướng). Biến môi trường ``QLGD_TAT_AM_THANH=1``
tắt hẳn (kiểm thử, chụp giao diện).
"""

from __future__ import annotations

import os
import sys

from quanlygoidien.cau_hinh import thu_muc_tai_nguyen

DANH_SACH = ("chao", "thanh_cong", "thong_tin", "canh_bao", "loi", "xoa", "mo")
_bat = True


def dat_bat(bat: bool) -> None:
    global _bat
    _bat = bat


def dang_bat() -> bool:
    return _bat and not os.environ.get("QLGD_TAT_AM_THANH")


def phat(ten: str) -> None:
    if not dang_bat() or ten not in DANH_SACH or sys.platform != "win32":
        return
    try:
        import winsound
        winsound.PlaySound(str(thu_muc_tai_nguyen() / "am_thanh" / f"{ten}.wav"),
                           winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except (ImportError, RuntimeError, OSError):
        pass
