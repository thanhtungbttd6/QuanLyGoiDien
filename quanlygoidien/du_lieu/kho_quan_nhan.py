"""Truy vấn quân nhân và danh bạ người thân."""

from __future__ import annotations

from datetime import date, timedelta

from quanlygoidien.du_lieu.kho_co_so import KhoCoSo
from quanlygoidien.nghiep_vu import quan_nhan as quy_tac
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_TINH_LA_DA_GOI
from quanlygoidien.nghiep_vu.thong_ke import CAN_BO, SO_NGAY_XET, danh_gia_goi
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop

_DA_GOI = "(" + ",".join(f"'{k}'" for k in sorted(KET_QUA_TINH_LA_DA_GOI)) + ")"


class KhoQuanNhan(KhoCoSo):
    # ---------- đọc ----------
    def danh_sach_quan_nhan(self, don_vi_id: int | None = None, tu_khoa: str = "",
                            trang_thai: str | None = "dang_cong_tac", hom_nay: date | None = None,
                            chi_chien_si: bool = False) -> list[dict]:
        """Danh sách theo thứ tự cây đơn vị rồi theo thứ tự nhập. ``don_vi_id`` lấy cả đơn vị con.
        Mỗi dòng kèm số liệu gọi ``SO_NGAY_XET`` ngày gần nhất và ``danh_gia`` (dòng nhắc dưới họ tên).
        ``chi_chien_si``: bỏ cán bộ (mọi danh sách gọi và thống kê)."""
        chu_y, canh_bao = self.nguong_ngay()
        hom_nay = hom_nay or date.today()
        tu_ngay = (hom_nay - timedelta(days=SO_NGAY_XET - 1)).isoformat()
        cay = self.cay_don_vi()
        thu_tu_cay = {d["id"]: i for i, d in enumerate(cay)}
        ky_hieu = {d["id"]: d["ky_hieu_day_du"] for d in cay}
        dieu_kien, tham_so = [], [tu_ngay, tu_ngay]
        if trang_thai:
            dieu_kien.append("q.trang_thai = ?")
            tham_so.append(trang_thai)
        if chi_chien_si:
            dieu_kien.append("la_chien_si(q.cap_bac, q.chuc_vu)")
        if don_vi_id:
            nhanh = self.id_nhanh(don_vi_id)
            dieu_kien.append(f"q.don_vi_id IN ({','.join('?' * len(nhanh))})")
            tham_so.extend(nhanh)
        sql = (
            "SELECT q.*, COALESCE(g.so_cuoc_ky, 0) AS so_cuoc_ky, COALESCE(g.tong_giay_ky, 0) AS tong_giay_ky,"
            " g.lan_goi_cuoi, COALESCE(g.so_cuoc, 0) AS so_cuoc,"
            " (SELECT COUNT(*) FROM nguoi_than n WHERE n.quan_nhan_id = q.id AND n.dang_dung = 1) AS so_nguoi_than"
            " FROM quan_nhan q LEFT JOIN ("
            "  SELECT quan_nhan_id, COUNT(*) AS so_cuoc, MAX(bat_dau_luc) AS lan_goi_cuoi,"
            "   SUM(CASE WHEN bat_dau_luc >= ? THEN 1 ELSE 0 END) AS so_cuoc_ky,"
            "   SUM(CASE WHEN bat_dau_luc >= ? THEN COALESCE(thoi_luong, 0) ELSE 0 END) AS tong_giay_ky"
            f"  FROM cuoc_goi WHERE ket_qua IN {_DA_GOI} GROUP BY quan_nhan_id"
            " ) g ON g.quan_nhan_id = q.id"
        )
        if dieu_kien:
            sql += " WHERE " + " AND ".join(dieu_kien)
        ket_qua = []
        khoa_tim = khoa_so_khop(tu_khoa)
        for d in self._kn.execute(sql, tham_so):
            d = dict(d)
            d["ky_hieu_don_vi"] = ky_hieu.get(d["don_vi_id"], "")
            if khoa_tim and khoa_tim not in khoa_so_khop(f"{d['ho_ten']} {d['ky_hieu_don_vi']} {d['chuc_vu']}"):
                continue
            d["la_chien_si"] = quy_tac.la_chien_si(d["cap_bac"], d["chuc_vu"])
            d["danh_gia"] = CAN_BO if not d["la_chien_si"] else danh_gia_goi(
                d["so_cuoc_ky"], d["tong_giay_ky"], d["lan_goi_cuoi"], hom_nay, chu_y=chu_y, canh_bao=canh_bao)
            ket_qua.append(d)
        ket_qua.sort(key=lambda d: (thu_tu_cay.get(d["don_vi_id"], 10**6), d["id"]))
        return ket_qua

    def dem_quan_nhan(self) -> int:
        """Số hồ sơ (mọi trạng thái)."""
        return self._kn.execute("SELECT COUNT(*) FROM quan_nhan").fetchone()[0]

    def lay_quan_nhan(self, quan_nhan_id: int) -> dict | None:
        dong = self._kn.execute("SELECT * FROM quan_nhan WHERE id = ?", (quan_nhan_id,)).fetchone()
        if not dong:
            return None
        qn = dict(dong)
        qn["nguoi_than"] = self.danh_ba(quan_nhan_id)
        return qn

    def danh_ba(self, quan_nhan_id: int) -> list[dict]:
        return [dict(d) for d in self._kn.execute(
            "SELECT * FROM nguoi_than WHERE quan_nhan_id = ? AND dang_dung = 1 ORDER BY lien_he_chinh DESC, id",
            (quan_nhan_id,))]

    def khoa_ho_ten_da_co(self) -> set[tuple[str, int]]:
        """(khoá họ tên, đơn vị) của mọi hồ sơ – để nhập Excel phát hiện trùng."""
        return {(khoa_so_khop(d["ho_ten"]), d["don_vi_id"])
                for d in self._kn.execute("SELECT ho_ten, don_vi_id FROM quan_nhan")}

    # ---------- ghi ----------
    def luu_quan_nhan(self, du_lieu: dict, nguoi_than: list[dict] | None = None, quan_nhan_id: int | None = None) -> int:
        """Thêm (``quan_nhan_id`` None) hoặc sửa hồ sơ; ``nguoi_than`` (nếu có) thay toàn bộ danh bạ."""
        qn = quy_tac.kiem_tra_quan_nhan(du_lieu)
        ds_nt = quy_tac.kiem_tra_nguoi_than(nguoi_than) if nguoi_than is not None else None
        if not self.lay_don_vi(qn["don_vi_id"]):
            raise ValueError("Đơn vị không tồn tại.")
        cot = list(qn)
        with self.giao_dich() as kn:
            if quan_nhan_id is None:
                quan_nhan_id = kn.execute(
                    f"INSERT INTO quan_nhan({', '.join(cot)}) VALUES ({', '.join('?' * len(cot))})",
                    [qn[c] for c in cot]).lastrowid
                self._ghi_nhat_ky(kn, "them", "quan_nhan", quan_nhan_id, qn["ho_ten"])
            else:
                if not kn.execute("SELECT 1 FROM quan_nhan WHERE id = ?", (quan_nhan_id,)).fetchone():
                    raise ValueError("Không tìm thấy hồ sơ quân nhân.")
                kn.execute(
                    f"UPDATE quan_nhan SET {', '.join(c + ' = ?' for c in cot)}, "
                    "cap_nhat_luc = datetime('now', 'localtime') WHERE id = ?",
                    [qn[c] for c in cot] + [quan_nhan_id])
                self._ghi_nhat_ky(kn, "sua", "quan_nhan", quan_nhan_id, qn["ho_ten"])
            if ds_nt is not None:
                self._ghi_danh_ba(kn, quan_nhan_id, ds_nt)
        return quan_nhan_id

    def _ghi_danh_ba(self, kn, quan_nhan_id: int, ds_nt: list[dict]) -> None:
        """Cập nhật danh bạ: giữ id dòng cũ (cuộc gọi đã ghi vẫn trỏ đúng), xoá dòng bị bỏ."""
        cu = {d["so_dien_thoai"]: d["id"] for d in kn.execute(
            "SELECT id, so_dien_thoai FROM nguoi_than WHERE quan_nhan_id = ?", (quan_nhan_id,))}
        giu: set[int] = set()
        for nt in ds_nt:
            id_cu = nt.get("id") or cu.get(nt["so_dien_thoai"])
            gia_tri = (nt["ho_ten"], nt["quan_he"], nt["so_dien_thoai"], nt["lien_he_chinh"], nt["ghi_chu"])
            if id_cu and id_cu in cu.values():
                kn.execute("UPDATE nguoi_than SET ho_ten = ?, quan_he = ?, so_dien_thoai = ?, lien_he_chinh = ?, "
                           "ghi_chu = ?, dang_dung = 1 WHERE id = ?", (*gia_tri, id_cu))
                giu.add(id_cu)
            else:
                giu.add(kn.execute(
                    "INSERT INTO nguoi_than(ho_ten, quan_he, so_dien_thoai, lien_he_chinh, ghi_chu, quan_nhan_id) "
                    "VALUES (?, ?, ?, ?, ?, ?)", (*gia_tri, quan_nhan_id)).lastrowid)
        for id_cu in set(cu.values()) - giu:
            kn.execute("DELETE FROM nguoi_than WHERE id = ?", (id_cu,))  # cuộc gọi cũ giữ bản chụp số

    def xoa_quan_nhan(self, quan_nhan_id: int) -> None:
        """Như phần mềm thăm thân: hồ sơ đã có dữ liệu liên quan (cuộc gọi) thì không xoá, để giữ lịch sử."""
        qn = self._kn.execute("SELECT ho_ten FROM quan_nhan WHERE id = ?", (quan_nhan_id,)).fetchone()
        if not qn:
            raise ValueError("Không tìm thấy hồ sơ quân nhân để xoá.")
        so_cuoc = self._kn.execute("SELECT COUNT(*) FROM cuoc_goi WHERE quan_nhan_id = ?", (quan_nhan_id,)).fetchone()[0]
        if so_cuoc:
            raise ValueError(f"{qn['ho_ten']} đã có {so_cuoc} cuộc gọi trong sổ nên không xoá được hồ sơ. "
                             "Hãy sửa trạng thái thành \"Đã chuyển đơn vị\" hoặc \"Đã ra quân\" để giữ lịch sử.")
        with self.giao_dich() as kn:
            kn.execute("DELETE FROM quan_nhan WHERE id = ?", (quan_nhan_id,))
            self._ghi_nhat_ky(kn, "xoa", "quan_nhan", quan_nhan_id, qn["ho_ten"])

    def nhap_quan_nhan_lo(self, ds: list[dict]) -> int:
        """Ghi cả lô trong một giao dịch: một dòng lỗi thì không ghi dòng nào (như phần mềm thăm thân)."""
        if not ds:
            raise ValueError("Không có quân nhân hợp lệ để nhập.")
        da_kiem = [(quy_tac.kiem_tra_quan_nhan(d), quy_tac.kiem_tra_nguoi_than(d.get("nguoi_than", []))) for d in ds]
        with self.giao_dich() as kn:
            for qn, nt in da_kiem:
                cot = list(qn)
                id_ = kn.execute(f"INSERT INTO quan_nhan({', '.join(cot)}) VALUES ({', '.join('?' * len(cot))})",
                                 [qn[c] for c in cot]).lastrowid
                self._ghi_danh_ba(kn, id_, nt)
            self._ghi_nhat_ky(kn, "nhap_excel", "quan_nhan", None, f"{len(da_kiem)} quân nhân")
        return len(da_kiem)
