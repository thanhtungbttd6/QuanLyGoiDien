"""Phần lõi của ``Kho``: kết nối, giao dịch, thông tin chung, nhật ký."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from quanlygoidien.du_lieu import csdl
from quanlygoidien.nghiep_vu.thong_ke import NGUONG_CANH_BAO_NGAY, NGUONG_CHU_Y_NGAY

# id các chiến sĩ (không tính cán bộ): dùng trong mọi câu đếm cuộc gọi
LA_CHIEN_SI = "(SELECT id FROM quan_nhan WHERE la_chien_si(cap_bac, chuc_vu))"


class KhoCoSo:
    def __init__(self, duong_dan: Path | str):
        self.duong_dan = Path(duong_dan)
        self._kn: sqlite3.Connection = csdl.mo(self.duong_dan)
        self.nap_cai_dat()

    def nap_cai_dat(self) -> None:
        self.nguoi_dang_dung = self.lay_thong_tin("can_bo_ghi_so")  # ghi vào nhật ký và từng cuộc gọi

    def nguong_ngay(self) -> tuple[int, int]:
        """(chú ý, cần gặp ngay): số ngày chưa gọi, đặt trong Cài đặt."""
        return (int(self.lay_thong_tin("nguong_chu_y", str(NGUONG_CHU_Y_NGAY))),
                int(self.lay_thong_tin("nguong_canh_bao", str(NGUONG_CANH_BAO_NGAY))))

    @property
    def la_mau(self) -> bool:
        """Sổ mẫu để trưng bày (xem ``du_lieu/so_mau.py``)."""
        return bool(self.lay_thong_tin("so_mau_ngay"))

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
