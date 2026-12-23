"""``Kho``: điểm truy cập dữ liệu duy nhất. Mọi câu SQL nằm ở đây, giao diện không viết SQL.

Bước 1 (nền tảng) mới có các truy vấn cơ bản; các bước sau bổ sung theo ``docs/03-ke-hoach.md``.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from quanlygoidien.du_lieu import csdl
from quanlygoidien.nghiep_vu.thoi_gian import tuan_chua


class Kho:
    def __init__(self, duong_dan: Path | str):
        self.duong_dan = Path(duong_dan)
        self._kn: sqlite3.Connection = csdl.mo(self.duong_dan)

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

    # ---------- thông tin chung ----------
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

    def ten_don_vi(self) -> str:
        """Tên đại đội hiển thị trên giao diện (đặt ở phân hệ Cài đặt)."""
        return self.lay_thong_tin("ten_don_vi", "Chưa đặt tên đơn vị")

    # ---------- đơn vị ----------
    def them_don_vi(self, ten: str, ky_hieu: str, cap: str, cha_id: int | None = None, thu_tu: int = 0) -> int:
        with self.giao_dich() as kn:
            con_tro = kn.execute(
                "INSERT INTO don_vi(ten, ky_hieu, cap, cha_id, thu_tu) VALUES (?, ?, ?, ?, ?)",
                (ten, ky_hieu, cap, cha_id, thu_tu),
            )
            return con_tro.lastrowid

    def danh_sach_don_vi(self) -> list[dict]:
        dong = self._kn.execute(
            "SELECT * FROM don_vi WHERE dang_dung = 1 ORDER BY COALESCE(cha_id, 0), thu_tu, id"
        ).fetchall()
        return [dict(d) for d in dong]

    # ---------- số liệu tổng quan ----------
    def so_lieu_tong_quan(self, hom_nay: date | None = None) -> dict:
        """Các con số trên màn Tổng quan. Tuần tính từ Thứ Hai."""
        hom_nay = hom_nay or date.today()
        dau_tuan, cuoi_tuan = tuan_chua(hom_nay)
        tu, den = dau_tuan.isoformat(), cuoi_tuan.isoformat() + "T23:59:59"
        mot = lambda sql, *ts: self._kn.execute(sql, ts).fetchone()[0] or 0  # noqa: E731
        quan_so = mot("SELECT COUNT(*) FROM quan_nhan WHERE trang_thai = 'dang_cong_tac'")
        da_goi_tuan = mot(
            "SELECT COUNT(DISTINCT c.quan_nhan_id) FROM cuoc_goi c JOIN quan_nhan q ON q.id = c.quan_nhan_id "
            "WHERE q.trang_thai = 'dang_cong_tac' AND c.ket_qua = 'da_goi' AND c.bat_dau_luc BETWEEN ? AND ?",
            tu, den,
        )
        return {
            "quan_so": quan_so,
            "nguoi_than": mot("SELECT COUNT(*) FROM nguoi_than WHERE dang_dung = 1"),
            "cuoc_goi_tuan": mot(
                "SELECT COUNT(*) FROM cuoc_goi WHERE ket_qua = 'da_goi' AND bat_dau_luc BETWEEN ? AND ?", tu, den
            ),
            "thoi_luong_tuan": mot(
                "SELECT SUM(thoi_luong) FROM cuoc_goi WHERE ket_qua = 'da_goi' AND bat_dau_luc BETWEEN ? AND ?",
                tu, den,
            ),
            "da_goi_tuan": da_goi_tuan,
            "chua_goi_tuan": max(0, quan_so - da_goi_tuan),
            "buoi_goi_tuan": mot("SELECT COUNT(*) FROM buoi_goi WHERE ngay BETWEEN ? AND ?", tu, cuoi_tuan.isoformat()),
        }
