"""Truy vấn đơn vị: cây đại đội → trung đội / tiểu đội / bộ phận."""

from __future__ import annotations

from quanlygoidien.du_lieu.kho_co_so import KhoCoSo
from quanlygoidien.nghiep_vu import don_vi as quy_tac
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop


class KhoDonVi(KhoCoSo):
    TEN_DAI_DOI_MAC_DINH = "Đại đội"        # sổ mới chưa có tên đơn vị: cán bộ tự đặt trong Cài đặt

    # ---------- đại đội gốc ----------
    def dai_doi(self) -> dict:
        """Đại đội gốc; tạo mặc định ở lần chạy đầu."""
        dong = self._kn.execute("SELECT * FROM don_vi WHERE cha_id IS NULL ORDER BY id LIMIT 1").fetchone()
        if dong:
            return dict(dong)
        ten = self.lay_thong_tin("ten_don_vi", self.TEN_DAI_DOI_MAC_DINH)
        with self.giao_dich() as kn:
            kn.execute("INSERT INTO don_vi(ten, ky_hieu, cap) VALUES (?, 'c', 'dai_doi')", (ten,))
        return self.dai_doi()

    def ten_don_vi(self) -> str:
        return self.dai_doi()["ten"]

    # ---------- đọc ----------
    def cay_don_vi(self) -> list[dict]:
        """Danh sách phẳng theo thứ tự cây (cha trước con). Mỗi nút thêm: ``muc`` (độ sâu), ``quan_so`` (đang công
        tác, tính riêng nút), ``quan_so_tong`` (cả nhánh), ``so_chien_si`` / ``so_chien_si_tong``
        (không tính cán bộ), ``so_con``, ``ky_hieu_day_du`` (``a2 b1``)."""
        self.dai_doi()
        dong = [dict(d) for d in self._kn.execute(
            "SELECT d.*, (SELECT COUNT(*) FROM quan_nhan q WHERE q.don_vi_id = d.id AND q.trang_thai = 'dang_cong_tac')"
            " AS quan_so,"
            " (SELECT COUNT(*) FROM quan_nhan q WHERE q.don_vi_id = d.id AND q.trang_thai = 'dang_cong_tac'"
            " AND la_chien_si(q.cap_bac, q.chuc_vu)) AS so_chien_si"
            " FROM don_vi d WHERE d.dang_dung = 1 ORDER BY d.thu_tu, d.id")]
        con: dict[int | None, list[dict]] = {}
        for d in dong:
            con.setdefault(d["cha_id"], []).append(d)
        ket_qua: list[dict] = []

        def duyet(nut: dict, muc: int, chuoi: list[str]) -> tuple[int, int]:
            nut["muc"] = muc
            nut["so_con"] = len(con.get(nut["id"], []))
            nut["ky_hieu_day_du"] = quy_tac.ky_hieu_day_du(chuoi + [nut["ky_hieu"]])
            ket_qua.append(nut)
            tong, tong_cs = nut["quan_so"], nut["so_chien_si"]
            for c in con.get(nut["id"], []):
                them, them_cs = duyet(c, muc + 1, chuoi + [nut["ky_hieu"]])
                tong, tong_cs = tong + them, tong_cs + them_cs
            nut["quan_so_tong"], nut["so_chien_si_tong"] = tong, tong_cs
            return tong, tong_cs

        for goc in con.get(None, []):
            duyet(goc, 0, [])
        return ket_qua

    def lay_don_vi(self, don_vi_id: int) -> dict | None:
        dong = self._kn.execute("SELECT * FROM don_vi WHERE id = ?", (don_vi_id,)).fetchone()
        return dict(dong) if dong else None

    def id_nhanh(self, don_vi_id: int) -> list[int]:
        """``don_vi_id`` và mọi đơn vị con cháu."""
        dong = self._kn.execute(
            "WITH RECURSIVE nhanh(id) AS (SELECT ? UNION ALL SELECT d.id FROM don_vi d JOIN nhanh n ON d.cha_id = n.id)"
            " SELECT id FROM nhanh", (don_vi_id,)).fetchall()
        return [d[0] for d in dong]

    def goi_y_don_vi_moi(self, cap: str, cha_id: int) -> tuple[str, str]:
        anh_em = [d[0] for d in self._kn.execute("SELECT ky_hieu FROM don_vi WHERE cha_id = ?", (cha_id,))]
        return quy_tac.goi_y_moi(cap, anh_em)

    def tra_don_vi(self, chu: str) -> tuple[int | None, str]:
        """Khớp chữ người dùng ghi (``b1``, ``a2 b1``, ``a2/b1``, ``Trung đội 1``) với một đơn vị.
        Trả (id, "") hoặc (None, lời nhắn)."""
        khoa = khoa_so_khop(chu).replace("/", " ")
        if not khoa:
            return None, "Thiếu đơn vị."
        cay = self.cay_don_vi()
        khop = [d for d in cay if khoa in (khoa_so_khop(d["ky_hieu_day_du"]), khoa_so_khop(d["ten"]))]
        if not khop:
            khop = [d for d in cay if khoa == khoa_so_khop(d["ky_hieu"])]
        if not khop:
            # "Tiểu đội 2 Trung đội 1" / "a2 b1" ghi đảo "b1 a2"
            tu = set(khoa.split())
            khop = [d for d in cay if d["muc"] > 0 and set(khoa_so_khop(d["ky_hieu_day_du"]).split()) == tu]
        if len(khop) == 1:
            return khop[0]["id"], ""
        if len(khop) > 1:
            goi_y = ", ".join(d["ky_hieu_day_du"] for d in khop[:4])
            return None, f"Đơn vị \"{chu}\" chưa rõ, có thể là: {goi_y}. Ghi đủ, ví dụ \"{khop[0]['ky_hieu_day_du']}\"."
        return None, f"Không tìm thấy đơn vị \"{chu}\". Hãy tạo đơn vị trước hoặc sửa lại file."

    # ---------- ghi ----------
    def them_don_vi(self, ten: str, ky_hieu: str, cap: str, cha_id: int | None = None, thu_tu: int | None = None) -> int:
        ten, ky_hieu = quy_tac.kiem_tra_ten(ten), quy_tac.kiem_tra_ky_hieu(ky_hieu)
        if cha_id is None:
            if cap != "dai_doi":
                raise ValueError("Đơn vị phải thuộc đại đội hoặc trung đội.")
        else:
            cha = self.lay_don_vi(cha_id)
            if not cha:
                raise ValueError("Không tìm thấy đơn vị cấp trên.")
            quy_tac.kiem_tra_cap_con(cha["cap"], cap)
            self._kiem_tra_trung(cha_id, ten, ky_hieu)
        with self.giao_dich() as kn:
            if thu_tu is None:
                thu_tu = (kn.execute("SELECT MAX(thu_tu) FROM don_vi WHERE cha_id IS ?", (cha_id,)).fetchone()[0] or 0) + 1
            con_tro = kn.execute("INSERT INTO don_vi(ten, ky_hieu, cap, cha_id, thu_tu) VALUES (?, ?, ?, ?, ?)",
                                 (ten, ky_hieu, cap, cha_id, thu_tu))
            self._ghi_nhat_ky(kn, "them", "don_vi", con_tro.lastrowid, f"{ten} ({ky_hieu})")
            return con_tro.lastrowid

    def sua_don_vi(self, don_vi_id: int, ten: str, ky_hieu: str) -> None:
        ten, ky_hieu = quy_tac.kiem_tra_ten(ten), quy_tac.kiem_tra_ky_hieu(ky_hieu)
        dv = self.lay_don_vi(don_vi_id)
        if not dv:
            raise ValueError("Không tìm thấy đơn vị.")
        if dv["cha_id"] is not None:
            self._kiem_tra_trung(dv["cha_id"], ten, ky_hieu, bo_qua_id=don_vi_id)
        with self.giao_dich() as kn:
            kn.execute("UPDATE don_vi SET ten = ?, ky_hieu = ? WHERE id = ?", (ten, ky_hieu, don_vi_id))
            self._ghi_nhat_ky(kn, "sua", "don_vi", don_vi_id, f"{dv['ten']} → {ten} ({ky_hieu})")

    def xoa_don_vi(self, don_vi_id: int) -> None:
        """Chỉ xoá khi không còn đơn vị con và không còn hồ sơ quân nhân (kể cả đã chuyển / ra quân)."""
        dv = self.lay_don_vi(don_vi_id)
        if not dv:
            raise ValueError("Không tìm thấy đơn vị cần xoá.")
        if dv["cha_id"] is None:
            raise ValueError("Không thể xoá đại đội.")
        so_con = self._kn.execute("SELECT COUNT(*) FROM don_vi WHERE cha_id = ?", (don_vi_id,)).fetchone()[0]
        if so_con:
            raise ValueError(f"Không thể xoá {dv['ten']} vì còn {so_con} đơn vị trực thuộc. Hãy xoá các đơn vị đó trước.")
        so_qn = self._kn.execute("SELECT COUNT(*) FROM quan_nhan WHERE don_vi_id = ?", (don_vi_id,)).fetchone()[0]
        if so_qn:
            raise ValueError(f"Không thể xoá {dv['ten']} vì còn {so_qn} hồ sơ quân nhân. "
                             "Hãy chuyển quân nhân sang đơn vị khác trước.")
        with self.giao_dich() as kn:
            kn.execute("DELETE FROM don_vi WHERE id = ?", (don_vi_id,))
            self._ghi_nhat_ky(kn, "xoa", "don_vi", don_vi_id, f"{dv['ten']} ({dv['ky_hieu']})")

    def doi_thu_tu_don_vi(self, don_vi_id: int, buoc: int) -> None:
        """Đưa đơn vị lên (``buoc=-1``) hoặc xuống (``+1``) trong cùng cấp cha."""
        dv = self.lay_don_vi(don_vi_id)
        if not dv or dv["cha_id"] is None:
            return
        anh_em = [d[0] for d in self._kn.execute(
            "SELECT id FROM don_vi WHERE cha_id = ? ORDER BY thu_tu, id", (dv["cha_id"],))]
        i = anh_em.index(don_vi_id)
        j = i + buoc
        if not 0 <= j < len(anh_em):
            return
        anh_em[i], anh_em[j] = anh_em[j], anh_em[i]
        with self.giao_dich() as kn:
            kn.executemany("UPDATE don_vi SET thu_tu = ? WHERE id = ?", [(k + 1, id_) for k, id_ in enumerate(anh_em)])

    def _kiem_tra_trung(self, cha_id: int, ten: str, ky_hieu: str, bo_qua_id: int | None = None) -> None:
        for d in self._kn.execute("SELECT id, ten, ky_hieu FROM don_vi WHERE cha_id = ?", (cha_id,)):
            if d["id"] == bo_qua_id:
                continue
            if khoa_so_khop(d["ten"]) == khoa_so_khop(ten):
                raise ValueError(f"Đã có đơn vị tên \"{d['ten']}\" trong cùng cấp.")
            if khoa_so_khop(d["ky_hieu"]) == khoa_so_khop(ky_hieu):
                raise ValueError(f"Ký hiệu \"{ky_hieu}\" đã dùng cho {d['ten']}.")
