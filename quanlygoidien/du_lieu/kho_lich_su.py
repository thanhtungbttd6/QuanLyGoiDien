"""``Kho`` – phần lịch sử: ai cần quan tâm, mọi cuộc gọi của một chiến sĩ."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from quanlygoidien.du_lieu.kho_buoi_goi import GHI_CHU_TREO
from quanlygoidien.du_lieu.kho_quan_nhan import KhoQuanNhan
from quanlygoidien.nghiep_vu.quan_tam import SO_NGAY_CAN, THU_TU_MUC, LanGoi, dau_hieu, muc_chung
from quanlygoidien.nghiep_vu.thoi_gian import so_ngay_tu


class KhoLichSu(KhoQuanNhan):
    def danh_sach_quan_tam(self, hom_nay: date | None = None) -> list[dict]:
        """Mọi chiến sĩ đang công tác, người cần quan tâm trước. Thêm vào dòng của ``danh_sach_quan_nhan``:
        ``dau_hieu``, ``muc_quan_tam`` (canh_bao | chu_y | on), ``so_ngay`` chưa gọi."""
        hom_nay = hom_nay or date.today()
        chu_y, canh_bao = self.nguong_ngay()
        lan: dict[int, list[LanGoi]] = defaultdict(list)
        for d in self._kn.execute(
                "SELECT quan_nhan_id, bat_dau_luc, ket_qua, ghi_chu FROM cuoc_goi"
                " WHERE ket_qua NOT IN ('dang_goi', 'huy') AND bat_dau_luc >= ? ORDER BY bat_dau_luc DESC, id DESC",
                ((hom_nay - timedelta(days=SO_NGAY_CAN - 1)).isoformat(),)):
            ghi_chu = "" if d["ghi_chu"] == GHI_CHU_TREO else d["ghi_chu"]
            lan[d["quan_nhan_id"]].append(
                LanGoi(date.fromisoformat(d["bat_dau_luc"][:10]), d["ket_qua"] == "da_goi", ghi_chu))
        ngay_co_buoi = {x.ngay for ds in lan.values() for x in ds}
        dau_so = self._kn.execute("SELECT MIN(bat_dau_luc) FROM cuoc_goi WHERE ket_qua <> 'dang_goi'").fetchone()[0]
        tuoi_so = so_ngay_tu(dau_so, hom_nay) or 0
        ds = self.danh_sach_quan_nhan(hom_nay=hom_nay, chi_chien_si=True)
        for q in ds:
            q["so_ngay"] = so_ngay_tu(q["lan_goi_cuoi"], hom_nay)
            q["dau_hieu"] = dau_hieu(lan[q["id"]], q["so_ngay"], ngay_co_buoi, tuoi_so, hom_nay, chu_y, canh_bao)
            q["muc_quan_tam"] = muc_chung(q["dau_hieu"])
        ds.sort(key=lambda q: (THU_TU_MUC[q["muc_quan_tam"]], q["lan_goi_cuoi"] or ""))
        return ds

    def cuoc_goi_cua_nguoi(self, quan_nhan_id: int) -> list[dict]:
        """Mọi cuộc đã ghi của một người, mới nhất trước."""
        return [dict(d) for d in self._kn.execute(
            "SELECT c.*, q.ho_ten FROM cuoc_goi c JOIN quan_nhan q ON q.id = c.quan_nhan_id"
            " WHERE c.quan_nhan_id = ? AND c.ket_qua NOT IN ('dang_goi', 'huy')"
            " ORDER BY c.bat_dau_luc DESC, c.id DESC", (quan_nhan_id,))]

    def chu_tim_kiem(self) -> dict[int, str]:
        """Mỗi chiến sĩ: các số điện thoại trong danh bạ và đã từng gọi, để tìm "số này là của gia đình ai"."""
        so: dict[int, set[str]] = defaultdict(set)
        for d in self._kn.execute(
                "SELECT quan_nhan_id, so_dien_thoai FROM nguoi_than "
                " UNION SELECT quan_nhan_id, so_dien_thoai FROM cuoc_goi"):
            so[d[0]].add(d[1])
        return {ma: " ".join(ds) for ma, ds in so.items()}

    def dat_ghi_chu_quan_nhan(self, quan_nhan_id: int, ghi_chu: str) -> None:
        with self.giao_dich() as kn:
            kn.execute("UPDATE quan_nhan SET ghi_chu = ?, cap_nhat_luc = datetime('now', 'localtime') WHERE id = ?",
                       (ghi_chu.strip(), quan_nhan_id))
            self._ghi_nhat_ky(kn, "sua", "quan_nhan", quan_nhan_id, "ghi chú")
