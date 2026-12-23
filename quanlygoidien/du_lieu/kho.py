"""``Kho``: điểm truy cập dữ liệu duy nhất. Mọi câu SQL nằm trong ``du_lieu/``, giao diện không viết SQL.

Ghép từ các phần: ``kho_co_so`` (kết nối, giao dịch, thông tin, nhật ký), ``kho_don_vi``, ``kho_quan_nhan``.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from quanlygoidien.du_lieu.kho_don_vi import KhoDonVi
from quanlygoidien.du_lieu.kho_quan_nhan import KhoQuanNhan
from quanlygoidien.nghiep_vu.thoi_gian import tuan_chua


class Kho(KhoQuanNhan, KhoDonVi):
    def __init__(self, duong_dan: Path | str):
        super().__init__(duong_dan)
        self.dai_doi()  # lần chạy đầu: tạo đại đội gốc

    def trong(self) -> bool:
        """CSDL chưa có quân nhân và chưa có đơn vị con (dùng để quyết định nạp dữ liệu mẫu)."""
        return not self._kn.execute(
            "SELECT 1 FROM quan_nhan UNION ALL SELECT 1 FROM don_vi WHERE cha_id IS NOT NULL LIMIT 1").fetchone()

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

    def buoi_goi_gan_day(self, so: int = 5) -> list[dict]:
        """Các buổi gọi mới nhất kèm số cuộc, số người, tổng thời lượng."""
        return [dict(d) for d in self._kn.execute(
            "SELECT b.*, COUNT(c.id) AS so_cuoc, COUNT(DISTINCT c.quan_nhan_id) AS so_nguoi,"
            " COALESCE(SUM(c.thoi_luong), 0) AS tong_giay"
            " FROM buoi_goi b LEFT JOIN cuoc_goi c ON c.buoi_goi_id = b.id AND c.ket_qua = 'da_goi'"
            " GROUP BY b.id ORDER BY b.ngay DESC, b.gio_bat_dau DESC LIMIT ?", (so,))]

    def can_chu_y(self, so: int = 6, hom_nay: date | None = None) -> list[dict]:
        """Chiến sĩ lâu ngày chưa gọi (mức cảnh báo / chú ý), lâu nhất trước."""
        hom_nay = hom_nay or date.today()
        ds = [q for q in self.danh_sach_quan_nhan(hom_nay=hom_nay) if q["danh_gia"].muc in ("canh_bao", "chu_y")]
        ds.sort(key=lambda q: q["lan_goi_cuoi"] or "")
        return ds[:so]
