"""``Kho`` – phần buổi gọi: buổi, máy, cuộc gọi đang chạy, theo dõi ai đã / chưa được gọi."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from quanlygoidien.du_lieu.kho_co_so import LA_CHIEN_SI, KhoCoSo
from quanlygoidien.nghiep_vu import buoi_goi as quy_tac
from quanlygoidien.nghiep_vu.danh_muc import CHE_DO_DEM
from quanlygoidien.nghiep_vu.quan_nhan import kiem_tra_nguoi_than, la_chien_si
from quanlygoidien.nghiep_vu.thoi_gian import tuan_chua

_SQL_BUOI = (
    "SELECT b.*, COUNT(c.id) AS so_cuoc, COUNT(DISTINCT c.quan_nhan_id) AS so_nguoi,"
    " COALESCE(SUM(c.thoi_luong), 0) AS tong_giay"
    " FROM buoi_goi b LEFT JOIN cuoc_goi c ON c.buoi_goi_id = b.id AND c.ket_qua = 'da_goi'"
    f" AND c.quan_nhan_id IN {LA_CHIEN_SI}"
)
GHI_CHU_TREO = "Phần mềm tắt giữa cuộc gọi, thời lượng ước tính"


def _iso(luc: datetime | None) -> str:
    return (luc or datetime.now()).isoformat(timespec="seconds")


class KhoBuoiGoi(KhoCoSo):
    # ---------- buổi ----------
    def buoi_goi_gan_day(self, so: int = 5) -> list[dict]:
        """Các buổi gọi mới nhất kèm số cuộc, số người, tổng thời lượng."""
        return [dict(d) for d in self._kn.execute(
            _SQL_BUOI + " GROUP BY b.id ORDER BY b.ngay DESC, b.gio_bat_dau DESC, b.id DESC LIMIT ?", (so,))]

    def lay_buoi_goi(self, buoi_id: int) -> dict | None:
        d = self._kn.execute(_SQL_BUOI + " WHERE b.id = ? GROUP BY b.id", (buoi_id,)).fetchone()
        return dict(d) if d else None

    def buoi_dang_dien_ra(self) -> dict | None:
        d = self._kn.execute(
            "SELECT id FROM buoi_goi WHERE trang_thai = 'dang_dien_ra' ORDER BY id DESC LIMIT 1").fetchone()
        return self.lay_buoi_goi(d["id"]) if d else None

    def buoi_truoc(self, buoi: dict | None = None) -> dict | None:
        """Buổi đã kết thúc gần nhất (trước ``buoi`` nếu có). Bỏ qua buổi không có cuộc gọi nào."""
        sql, ts = _SQL_BUOI + " WHERE b.trang_thai = 'da_ket_thuc'", ()
        if buoi:
            sql += " AND (b.ngay, b.gio_bat_dau, b.id) < (?, ?, ?)"
            ts = (buoi["ngay"], buoi["gio_bat_dau"], buoi["id"])
        d = self._kn.execute(sql + " GROUP BY b.id HAVING so_cuoc > 0"
                                   " ORDER BY b.ngay DESC, b.gio_bat_dau DESC, b.id DESC LIMIT 1", ts).fetchone()
        return dict(d) if d else None

    def chua_goi_buoi_truoc(self) -> dict | None:
        """Số chiến sĩ đang công tác không được gọi ở buổi đã kết thúc gần nhất; None nếu chưa có buổi nào."""
        buoi = self.buoi_truoc()
        if not buoi:
            return None
        chua = self._kn.execute(
            "SELECT COUNT(*) FROM quan_nhan q WHERE q.trang_thai = 'dang_cong_tac'"
            " AND la_chien_si(q.cap_bac, q.chuc_vu) AND NOT EXISTS (SELECT 1"
            " FROM cuoc_goi c WHERE c.quan_nhan_id = q.id AND c.buoi_goi_id = ? AND c.ket_qua = 'da_goi')",
            (buoi["id"],)).fetchone()[0]
        return {"buoi": buoi, "so_chua": chua}

    def tao_buoi_goi(self, du_lieu: dict) -> int:
        """Tạo và mở buổi gọi ngay, sẵn số máy như buổi gần nhất. Mỗi lúc chỉ một buổi đang diễn ra."""
        b = quy_tac.kiem_tra_buoi_goi(du_lieu)
        dang = self.buoi_dang_dien_ra()
        if dang:
            raise ValueError(f"Buổi \"{dang['ten']}\" đang diễn ra. Hãy kết thúc buổi đó trước khi tạo buổi mới.")
        gan = self.buoi_goi_gan_day(1)
        with self.giao_dich() as kn:
            buoi_id = kn.execute(
                "INSERT INTO buoi_goi(ten, ngay, gio_bat_dau, gio_ket_thuc, thoi_luong_cho_phep, trang_thai,"
                " bat_dau_luc, so_may) VALUES (?, ?, ?, ?, ?, 'dang_dien_ra', ?, ?)",
                (*b.values(), _iso(None), gan[0]["so_may"] if gan else 0)).lastrowid
            self._ghi_nhat_ky(kn, "them", "buoi_goi", buoi_id, b["ten"])
        return buoi_id

    def sua_buoi_goi(self, buoi_id: int, du_lieu: dict) -> None:
        b = quy_tac.kiem_tra_buoi_goi(du_lieu)
        with self.giao_dich() as kn:
            kn.execute(f"UPDATE buoi_goi SET {', '.join(c + ' = ?' for c in b)} WHERE id = ?", (*b.values(), buoi_id))
            self._ghi_nhat_ky(kn, "sua", "buoi_goi", buoi_id, b["ten"])

    def ket_thuc_buoi(self, buoi_id: int) -> None:
        dang = len(self.cuoc_dang_goi(buoi_id))
        if dang:
            raise ValueError(f"Còn {dang} máy đang gọi. Hãy kết thúc các cuộc gọi trước.")
        with self.giao_dich() as kn:
            kn.execute("UPDATE buoi_goi SET trang_thai = 'da_ket_thuc', ket_thuc_luc = ? WHERE id = ?",
                       (_iso(None), buoi_id))
            self._ghi_nhat_ky(kn, "ket_thuc", "buoi_goi", buoi_id)

    def luu_va_dong_buoi(self, buoi_id: int, luc: datetime | None = None) -> None:
        """Ghi mọi cuộc đang chạy tính đến lúc này rồi kết thúc buổi (khi tắt phần mềm)."""
        for c in self.cuoc_dang_goi(buoi_id).values():
            self.ket_thuc_goi(c["id"], "da_goi", luc)
        self.ket_thuc_buoi(buoi_id)

    def huy_buoi(self, buoi_id: int) -> int:
        """Bỏ hẳn buổi và mọi cuộc gọi trong buổi (có nhật ký). Trả số cuộc đã bỏ."""
        buoi = self.lay_buoi_goi(buoi_id)
        if not buoi:
            return 0
        with self.giao_dich() as kn:
            so = kn.execute("DELETE FROM cuoc_goi WHERE buoi_goi_id = ?", (buoi_id,)).rowcount
            kn.execute("DELETE FROM buoi_goi WHERE id = ?", (buoi_id,))
            self._ghi_nhat_ky(kn, "huy", "buoi_goi", buoi_id, f"{buoi['ten']}, {so} cuộc")
        return so

    def don_buoi_bo_quen(self, luc: datetime | None = None) -> int:
        """Buổi còn mở từ lần tắt máy đột ngột trước đó: đóng lại để không lẫn cuộc gọi mới vào buổi cũ."""
        luc, so = luc or datetime.now(), 0
        for d in self._kn.execute("SELECT * FROM buoi_goi WHERE trang_thai = 'dang_dien_ra'").fetchall():
            if luc - quy_tac.khung_gio(dict(d))[1] > timedelta(hours=quy_tac.GIO_BUOI_BO_QUEN) \
                    and not self.cuoc_dang_goi(d["id"]):
                self.ket_thuc_buoi(d["id"])
                so += 1
        return so

    def mo_lai_buoi(self, buoi_id: int, hom_nay: date | None = None) -> None:
        if not quy_tac.mo_lai_duoc(self.lay_buoi_goi(buoi_id), hom_nay or date.today()):
            raise ValueError("Chỉ mở lại được buổi của hôm nay hoặc hôm qua. Hãy tạo buổi gọi mới.")
        dang = self.buoi_dang_dien_ra()
        if dang and dang["id"] != buoi_id:
            raise ValueError(f"Buổi \"{dang['ten']}\" đang diễn ra. Hãy kết thúc buổi đó trước.")
        with self.giao_dich() as kn:
            kn.execute("UPDATE buoi_goi SET trang_thai = 'dang_dien_ra', ket_thuc_luc = NULL WHERE id = ?", (buoi_id,))
            self._ghi_nhat_ky(kn, "mo_lai", "buoi_goi", buoi_id)

    def xoa_buoi_goi(self, buoi_id: int) -> None:
        if self._kn.execute("SELECT 1 FROM cuoc_goi WHERE buoi_goi_id = ? LIMIT 1", (buoi_id,)).fetchone():
            raise ValueError("Buổi này đã có cuộc gọi trong sổ nên không xoá được.")
        with self.giao_dich() as kn:
            kn.execute("DELETE FROM buoi_goi WHERE id = ?", (buoi_id,))
            self._ghi_nhat_ky(kn, "xoa", "buoi_goi", buoi_id)

    # ---------- máy ----------
    def dat_so_may(self, buoi_id: int, so_may: int) -> None:
        if not 0 <= so_may <= quy_tac.SO_MAY_TOI_DA:
            raise ValueError(f"Mỗi buổi tối đa {quy_tac.SO_MAY_TOI_DA} máy.")
        if any(may > so_may for may in self.cuoc_dang_goi(buoi_id)):
            raise ValueError("Máy đang có cuộc gọi, chưa bỏ được.")
        with self.giao_dich() as kn:
            kn.execute("UPDATE buoi_goi SET so_may = ? WHERE id = ?", (so_may, buoi_id))

    # ---------- cuộc gọi ----------
    _SQL_CUOC = ("SELECT c.*, q.ho_ten, q.cap_bac, q.chuc_vu, q.don_vi_id FROM cuoc_goi c"
                 " JOIN quan_nhan q ON q.id = c.quan_nhan_id")

    def cuoc_dang_goi(self, buoi_id: int) -> dict[int, dict]:
        """Máy số → cuộc đang chạy."""
        return {d["may"]: dict(d) for d in self._kn.execute(
            self._SQL_CUOC + " WHERE c.buoi_goi_id = ? AND c.ket_qua = 'dang_goi'", (buoi_id,))}

    def cuoc_goi_cua_buoi(self, buoi_id: int) -> list[dict]:
        """Các cuộc đã ghi (trừ cuộc đang chạy), mới nhất trước."""
        return [dict(d) for d in self._kn.execute(
            self._SQL_CUOC + " WHERE c.buoi_goi_id = ? AND c.ket_qua <> 'dang_goi'"
                             f" AND c.quan_nhan_id IN {LA_CHIEN_SI}"
                             " ORDER BY c.bat_dau_luc DESC, c.id DESC", (buoi_id,))]

    def bat_dau_goi(self, buoi_id: int, may: int, quan_nhan_id: int, nguoi_than_id: int, che_do: str = "dem_nguoc",
                    thoi_luong_cho_phep: int | None = 300, luc: datetime | None = None) -> int:
        """Ghi ngay một dòng "đang gọi": tắt phần mềm giữa chừng cũng không mất cuộc gọi."""
        buoi = self.lay_buoi_goi(buoi_id)
        if not buoi or buoi["trang_thai"] != "dang_dien_ra":
            raise ValueError("Buổi gọi đã kết thúc.")
        if not 1 <= may <= buoi["so_may"]:
            raise ValueError("Máy này không có trong buổi gọi.")
        if may in self.cuoc_dang_goi(buoi_id):
            raise ValueError(f"Máy {may} đang có cuộc gọi.")
        dang = self._kn.execute("SELECT may FROM cuoc_goi WHERE quan_nhan_id = ? AND ket_qua = 'dang_goi'",
                                (quan_nhan_id,)).fetchone()
        if dang:
            raise ValueError(f"Chiến sĩ này đang gọi ở máy {dang['may']}.")
        qn = self._kn.execute("SELECT cap_bac, chuc_vu FROM quan_nhan WHERE id = ?", (quan_nhan_id,)).fetchone()
        if not qn or not la_chien_si(qn["cap_bac"], qn["chuc_vu"]):
            raise ValueError("Buổi gọi chỉ tổ chức cho chiến sĩ.")
        nt = self._kn.execute("SELECT * FROM nguoi_than WHERE id = ? AND quan_nhan_id = ?",
                              (nguoi_than_id, quan_nhan_id)).fetchone()
        if not nt:
            raise ValueError("Vui lòng chọn người thân để gọi.")
        if che_do not in CHE_DO_DEM:
            raise ValueError("Chế độ đếm không hợp lệ.")
        if che_do == "dem_nguoc" and not thoi_luong_cho_phep:
            raise ValueError("Vui lòng đặt thời gian đếm ngược.")
        with self.giao_dich() as kn:
            return kn.execute(
                "INSERT INTO cuoc_goi(buoi_goi_id, may, quan_nhan_id, nguoi_than_id, so_dien_thoai, ten_nguoi_nghe,"
                " quan_he, bat_dau_luc, che_do_dem, thoi_luong_cho_phep, ket_qua, nguoi_ghi)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'dang_goi', ?)",
                (buoi_id, may, quan_nhan_id, nt["id"], nt["so_dien_thoai"], nt["ho_ten"], nt["quan_he"], _iso(luc),
                 che_do, thoi_luong_cho_phep if che_do == "dem_nguoc" else None, self.nguoi_dang_dung)).lastrowid

    def cong_thoi_gian(self, cuoc_id: int, giay: int) -> None:
        with self.giao_dich() as kn:
            kn.execute("UPDATE cuoc_goi SET thoi_luong_cho_phep = thoi_luong_cho_phep + ?"
                       " WHERE id = ? AND ket_qua = 'dang_goi' AND che_do_dem = 'dem_nguoc'", (giay, cuoc_id))

    def dat_ghi_chu_cuoc(self, cuoc_id: int, ghi_chu: str) -> None:
        with self.giao_dich() as kn:
            kn.execute("UPDATE cuoc_goi SET ghi_chu = ? WHERE id = ?", (ghi_chu.strip(), cuoc_id))

    def ket_thuc_goi(self, cuoc_id: int, ket_qua: str = "da_goi", luc: datetime | None = None) -> int:
        """Đóng cuộc đang chạy, trả số giây đã gọi (0 nếu không nghe máy)."""
        cuoc = self._kn.execute("SELECT * FROM cuoc_goi WHERE id = ? AND ket_qua = 'dang_goi'", (cuoc_id,)).fetchone()
        if not cuoc:
            raise ValueError("Cuộc gọi này đã kết thúc.")
        if ket_qua not in ("da_goi", "khong_nghe_may", "khong_lien_lac_duoc"):
            raise ValueError("Kết quả cuộc gọi không hợp lệ.")
        luc = luc or datetime.now()
        giay = quy_tac.dong_ho(dict(cuoc), luc).troi if ket_qua == "da_goi" else 0
        with self.giao_dich() as kn:
            kn.execute("UPDATE cuoc_goi SET ket_qua = ?, ket_thuc_luc = ?, thoi_luong = ? WHERE id = ?",
                       (ket_qua, _iso(luc), giay, cuoc_id))
        return giay

    def xoa_cuoc_goi(self, cuoc_id: int) -> None:
        """Bỏ cuộc chọn nhầm người hoặc ghi nhầm (có nhật ký)."""
        d = self._kn.execute(self._SQL_CUOC + " WHERE c.id = ?", (cuoc_id,)).fetchone()
        if not d:
            return
        with self.giao_dich() as kn:
            kn.execute("DELETE FROM cuoc_goi WHERE id = ?", (cuoc_id,))
            self._ghi_nhat_ky(kn, "xoa", "cuoc_goi", cuoc_id, f"{d['ho_ten']} {d['bat_dau_luc']}")

    def don_cuoc_treo(self, luc: datetime | None = None) -> int:
        """Cuộc "đang gọi" từ nhiều giờ trước (phần mềm tắt giữa chừng): đóng lại, thời lượng lấy theo mức cho phép."""
        moc = _iso((luc or datetime.now()) - timedelta(hours=quy_tac.GIO_COI_LA_TREO))
        with self.giao_dich() as kn:
            return kn.execute(
                "UPDATE cuoc_goi SET ket_qua = 'da_goi', thoi_luong = COALESCE(thoi_luong_cho_phep, 0),"
                " ghi_chu = CASE ghi_chu WHEN '' THEN ? ELSE ghi_chu END"
                " WHERE ket_qua = 'dang_goi' AND bat_dau_luc < ?", (GHI_CHU_TREO, moc)).rowcount

    # ---------- người thân ----------
    def them_nguoi_than(self, quan_nhan_id: int, nguoi_than: dict) -> int:
        """Thêm một người thân vào danh bạ của chiến sĩ ngay lúc gọi."""
        ds = kiem_tra_nguoi_than([nguoi_than])
        if not ds:
            raise ValueError("Vui lòng nhập số điện thoại người thân.")
        nt = ds[0]
        co = self._kn.execute("SELECT COUNT(*), SUM(so_dien_thoai = ?) FROM nguoi_than WHERE quan_nhan_id = ?",
                              (nt["so_dien_thoai"], quan_nhan_id)).fetchone()
        if co[1]:
            raise ValueError("Số này đã có trong danh bạ của chiến sĩ.")
        with self.giao_dich() as kn:
            nt_id = kn.execute(
                "INSERT INTO nguoi_than(quan_nhan_id, ho_ten, quan_he, so_dien_thoai, lien_he_chinh)"
                " VALUES (?, ?, ?, ?, ?)",
                (quan_nhan_id, nt["ho_ten"], nt["quan_he"], nt["so_dien_thoai"], 0 if co[0] else 1)).lastrowid
            self._ghi_nhat_ky(kn, "them", "nguoi_than", nt_id, nt["ho_ten"])
        return nt_id

    def so_lan_goi_theo_so(self, quan_nhan_id: int) -> dict[str, int]:
        return {d[0]: d[1] for d in self._kn.execute(
            "SELECT so_dien_thoai, COUNT(*) FROM cuoc_goi WHERE quan_nhan_id = ? AND ket_qua = 'da_goi'"
            " GROUP BY so_dien_thoai", (quan_nhan_id,))}

    # ---------- theo dõi ----------
    def theo_doi_buoi(self, buoi_id: int, hom_nay: date | None = None) -> list[dict]:
        """Mỗi chiến sĩ đang công tác, người cần ưu tiên trước (lâu chưa gọi nhất). Thêm vào dòng của
        ``danh_sach_quan_nhan``: ``buoi_nay`` / ``buoi_truoc`` / ``tuan`` = (số cuộc, tổng giây), ``may`` (đang gọi ở
        máy nào), ``khong_nghe_luc`` (lần gần nhất trong buổi gia đình không nghe máy), ``goi_nhieu``, ``nhom``
        (``quy_tac.xep_nhom``)."""
        buoi = self.lay_buoi_goi(buoi_id)
        truoc = self.buoi_truoc(buoi)
        dau, cuoi = tuan_chua(date.fromisoformat(buoi["ngay"]))

        def gop(dieu_kien: str, *ts) -> dict[int, tuple[int, int]]:
            return {d[0]: (d[1], d[2]) for d in self._kn.execute(
                "SELECT quan_nhan_id, COUNT(*), COALESCE(SUM(thoi_luong), 0) FROM cuoc_goi"
                f" WHERE ket_qua = 'da_goi' AND {dieu_kien} GROUP BY quan_nhan_id", ts)}

        nay = gop("buoi_goi_id = ?", buoi_id)
        cu = gop("buoi_goi_id = ?", truoc["id"]) if truoc else {}
        tuan = gop("bat_dau_luc BETWEEN ? AND ?", dau.isoformat(), cuoi.isoformat() + "T23:59:59")
        khong_nghe = dict(self._kn.execute(
            "SELECT quan_nhan_id, MAX(bat_dau_luc) FROM cuoc_goi WHERE buoi_goi_id = ?"
            " AND ket_qua IN ('khong_nghe_may', 'khong_lien_lac_duoc') GROUP BY quan_nhan_id", (buoi_id,)).fetchall())
        may = {c["quan_nhan_id"]: m for m, c in self.cuoc_dang_goi(buoi_id).items()}
        ds = self.danh_sach_quan_nhan(hom_nay=hom_nay, chi_chien_si=True)
        tb = sum(tuan.get(q["id"], (0, 0))[0] for q in ds) / len(ds) if ds else 0
        for q in ds:
            q["buoi_nay"], q["buoi_truoc"] = nay.get(q["id"], (0, 0)), cu.get(q["id"], (0, 0))
            q["tuan"], q["may"] = tuan.get(q["id"], (0, 0)), may.get(q["id"])
            q["goi_nhieu"] = quy_tac.goi_nhieu(q["tuan"][0], tb)
            q["khong_nghe_luc"] = khong_nghe.get(q["id"])
            q["nhom"] = quy_tac.xep_nhom(q, truoc is not None)
        thu_tu = {n: i for i, n in enumerate(quy_tac.NHOM_CHO)}
        ds.sort(key=lambda q: (thu_tu.get(q["nhom"], len(thu_tu)), q["lan_goi_cuoi"] or ""))
        return ds
