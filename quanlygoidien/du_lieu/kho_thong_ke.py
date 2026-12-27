"""``Kho`` – phần thống kê: lấy cuộc gọi dạng gọn; việc gộp số liệu ở ``nghiep_vu/thong_ke_ky.py``."""

from __future__ import annotations

from datetime import date

from quanlygoidien.du_lieu.kho_co_so import LA_CHIEN_SI, KhoCoSo
from quanlygoidien.nghiep_vu.thong_ke_ky import Cuoc


class KhoThongKe(KhoCoSo):
    def cuoc_goi_thong_ke(self) -> list[Cuoc]:
        """Mọi cuộc đã ghi của chiến sĩ (trừ cuộc đang chạy), cũ trước."""
        return [Cuoc(d[0], d[1], d[2], date.fromisoformat(d[3]), d[4], d[5], d[6], bool(d[7]))
                for d in self._kn.execute(
                    "SELECT c.quan_nhan_id, q.don_vi_id, c.buoi_goi_id, substr(c.bat_dau_luc, 1, 10),"
                    " COALESCE(c.thoi_luong, 0), c.quan_he, c.ket_qua, q.trang_thai = 'dang_cong_tac'"
                    " FROM cuoc_goi c JOIN quan_nhan q ON q.id = c.quan_nhan_id"
                    f" WHERE c.ket_qua NOT IN ('dang_goi', 'huy') AND q.id IN {LA_CHIEN_SI} ORDER BY c.bat_dau_luc")]

    def cac_buoi_goi(self) -> list[dict]:
        """Mọi buổi (id, tên, ngày), cũ trước."""
        return [dict(d) for d in self._kn.execute(
            "SELECT id, ten, ngay FROM buoi_goi ORDER BY ngay, gio_bat_dau, id")]

    def so_goi_dien(self, tu: date, den: date, buoi_id: int | None = None) -> list[dict]:
        """Sổ ghi từng cuộc của chiến sĩ trong khoảng ngày (hoặc của một buổi), gọi trước ở trên."""
        dk, ts = (("c.buoi_goi_id = ?", (buoi_id,)) if buoi_id is not None else
                  ("substr(c.bat_dau_luc, 1, 10) BETWEEN ? AND ?", (tu.isoformat(), den.isoformat())))
        return [dict(d) for d in self._kn.execute(
            "SELECT c.bat_dau_luc, c.thoi_luong, c.ket_qua, c.quan_he, c.ten_nguoi_nghe, c.so_dien_thoai, c.ghi_chu,"
            " c.quan_nhan_id, q.ho_ten, q.don_vi_id FROM cuoc_goi c JOIN quan_nhan q ON q.id = c.quan_nhan_id"
            f" WHERE {dk} AND c.ket_qua NOT IN ('dang_goi', 'huy') AND q.id IN {LA_CHIEN_SI}"
            " ORDER BY c.bat_dau_luc, c.id", ts)]
