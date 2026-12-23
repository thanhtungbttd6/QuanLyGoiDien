"""Phần lõi của ``Kho``: kết nối, giao dịch, thông tin chung, nhật ký."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from quanlygoidien.du_lieu import csdl


class KhoCoSo:
    def __init__(self, duong_dan: Path | str):
        self.duong_dan = Path(duong_dan)
        self._kn: sqlite3.Connection = csdl.mo(self.duong_dan)
        self.nguoi_dang_dung = ""  # tên cán bộ ghi vào nhật ký (bước 5: lấy từ đăng nhập)

    def dong(self) -> None:
        self._kn.close()

    @contextmanager
    def giao_dich(self):
        """Gom nhiều lệnh ghi thành một giao dịch: lỗi giữa chừng thì không ghi gì."""
        try:
            yield self._kn
            self._kn.commit()
        except Exception:
            self._kn.rollback()
            raise

    def lay_thong_tin(self, khoa: str, mac_dinh: str = "") -> str:
        dong = self._kn.execute("SELECT gia_tri FROM thong_tin WHERE khoa = ?", (khoa,)).fetchone()
        return dong["gia_tri"] if dong else mac_dinh

    def dat_thong_tin(self, khoa: str, gia_tri: str) -> None:
        with self.giao_dich() as kn:
            kn.execute(
                "INSERT INTO thong_tin(khoa, gia_tri) VALUES (?, ?) "
                "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
                (khoa, gia_tri),
            )

    def _ghi_nhat_ky(self, kn: sqlite3.Connection, hanh_dong: str, doi_tuong: str, doi_tuong_id: int | None,
                     chi_tiet: str = "") -> None:
        kn.execute(
            "INSERT INTO nhat_ky(nguoi, hanh_dong, doi_tuong, doi_tuong_id, chi_tiet) VALUES (?, ?, ?, ?, ?)",
            (self.nguoi_dang_dung, hanh_dong, doi_tuong, doi_tuong_id, chi_tiet),
        )
