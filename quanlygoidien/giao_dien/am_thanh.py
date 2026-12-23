"""Âm thanh hiệu ứng: ``phat("thanh_cong")``. Phát không chặn giao diện.

Windows dùng ``winsound`` (thư viện chuẩn, không cần cài thêm). Máy khác: im lặng.
Bật / tắt lưu ở ``thong_tin.am_thanh`` (nút loa cuối thanh điều hướng). Biến môi trường ``QLGD_TAT_AM_THANH=1``
tắt hẳn (kiểm thử, chụp giao diện).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from quanlygoidien.cau_hinh import thu_muc_tai_nguyen

DANH_SACH = ("chao", "thanh_cong", "thong_tin", "canh_bao", "loi", "xoa", "mo", "sap_het", "het_gio")
_bat = True


def dat_bat(bat: bool) -> None:
    global _bat
    _bat = bat


def dang_bat() -> bool:
    return _bat and not os.environ.get("QLGD_TAT_AM_THANH")


def tep_het_gio(may: int) -> Path:
    """File báo hết giờ của máy: ``het_gio_may_3.wav`` nếu có (giọng đọc riêng từng máy), không thì ``het_gio.wav``."""
    rieng = thu_muc_tai_nguyen() / "am_thanh" / f"het_gio_may_{may}.wav"
    return rieng if rieng.exists() else rieng.with_name("het_gio.wav")


def bao_het_gio(may: int) -> None:
    _phat_tep(tep_het_gio(may))


def phat(ten: str) -> None:
    if ten in DANH_SACH:
        _phat_tep(thu_muc_tai_nguyen() / "am_thanh" / f"{ten}.wav")


def _phat_tep(tep: Path) -> None:
    if not dang_bat() or sys.platform != "win32":
        return
    try:
        import winsound
        winsound.PlaySound(str(tep),
                           winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except (ImportError, RuntimeError, OSError):
        pass
