"""Lập nội dung báo cáo một kỳ (buổi, tuần, tháng, toàn bộ) của đại đội hoặc một đơn vị. Số liệu gộp bằng
``nghiep_vu/thong_ke_ky.py`` nên luôn khớp với màn Thống kê."""

from __future__ import annotations

import re
from datetime import datetime

from quanlygoidien.bao_cao.mo_hinh import Bang, BaoCao, Cot, Muc, ThoiLuong
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.nghiep_vu import thong_ke_ky as tk
from quanlygoidien.nghiep_vu.danh_muc import KET_QUA_CUOC_GOI, NHAN_CAP_BAC, QUAN_HE
from quanlygoidien.nghiep_vu.so_dien_thoai import dinh_dang
from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong_chu
from quanlygoidien.nghiep_vu.van_ban import khoa_so_khop

NHOM = {"chua": "Chưa được gọi", "it": "Gọi ít", "vua": "Bình thường", "nhieu": "Gọi nhiều"}


def _luc(chu: str | None) -> datetime | str:
    return datetime.fromisoformat(chu) if chu else "Chưa gọi lần nào"


def _binh_quan(s: tk.TomTat) -> ThoiLuong | str:
    return ThoiLuong(round(s.binh_quan_giay)) if s.so_cuoc else "–"


def lap(kho: Kho, ky: tk.Ky, don_vi_id: int | None = None, kem_so: bool = True, luc: datetime | None = None) -> BaoCao:
    luc = luc or datetime.now()
    cay = kho.cay_don_vi()
    theo_id = {d["id"]: d for d in cay}
    goc = next(d for d in cay if d["cha_id"] is None)
    chon = theo_id.get(don_vi_id) or goc
    trong_dv = tk.nhanh_don_vi(cay)[chon["id"]]
    quan_nhan = [q for q in kho.danh_sach_quan_nhan(chi_chien_si=True) if q["don_vi_id"] in trong_dv]
    cuoc = [c for c in kho.cuoc_goi_thong_ke() if c.don_vi_id in trong_dv and ky.chua(c)]
    s = tk.tom_tat(cuoc, len(quan_nhan))
    nguoi = tk.theo_nguoi(quan_nhan, cuoc)
    so = [c for c in kho.so_goi_dien(ky.tu, ky.den, ky.buoi_id) if c["don_vi_id"] in trong_dv]

    co_con = any(d["cha_id"] == chon["id"] for d in cay)
    hang_dv, thieu = _theo_don_vi(cay, chon["id"], quan_nhan, cuoc) if co_con else ([], [])
    ten_ky = " ".join(ky.nhan.split())
    muc = [_ket_qua_chung(ky, s, thieu, cuoc, luc)]
    if hang_dv:
        muc.append(Muc("Kết quả từng đơn vị", bang=Bang(
            [Cot("STT", 7), Cot("Đơn vị", 27, giua=False), Cot("Quân số", 12), Cot("Đã gọi", 12), Cot("Chưa gọi", 12),
             Cot("Số cuộc", 12), Cot("Bình quân mỗi cuộc", 18)], hang_dv,
            ["", "Cộng", s.quan_so, s.duoc_goi, s.chua_goi, s.so_cuoc, _binh_quan(s)])))
    if s.chua_goi:
        muc.append(_chua_goi(quan_nhan, nguoi, cuoc))
    pham_vi = goc["ten"] if chon is goc else f"{_ten_day_du(chon, theo_id)}, {goc['ten']}"
    return BaoCao(
        ky=ten_ky, pham_vi=pham_vi, don_vi=goc["ten"], lap_luc=luc, ten_file=_ten_file(ky, chon if chon is not goc else None),
        tom_tat=f"{s.duoc_goi}/{s.quan_so} đồng chí đã gọi về nhà, {s.so_cuoc} cuộc gọi.",
        muc=muc, tung_nguoi=_tung_nguoi(quan_nhan, nguoi),
        so_goi=_so_goi(so, {d["id"]: d["ky_hieu_day_du"] for d in cay}) if kem_so and so else None)


def _ten_day_du(d: dict, theo_id: dict) -> str:
    """``Tiểu đội 1, Trung đội 2`` (không kèm đại đội)."""
    ten = [d["ten"]]
    while (d := theo_id.get(d["cha_id"])) and d["cha_id"] is not None:
        ten.append(d["ten"])
    return ", ".join(ten)


def _ten_file(ky: tk.Ky, don_vi: dict | None) -> str:
    moc = {"thang": f"{ky.tu:%Y-%m}", "tat_ca": f"den-{ky.den:%Y-%m-%d}"}.get(ky.loai, f"{ky.tu:%Y-%m-%d}")
    loai = {"buoi": "buoi-", "tuan": "tuan-", "thang": "thang-"}.get(ky.loai, "")
    dv = "-" + re.sub(r"[^a-z0-9]+", "-", khoa_so_khop(don_vi["ky_hieu_day_du"])).strip("-") if don_vi else ""
    return f"bao-cao-goi-dien-{loai}{moc}{dv}"


def _ket_qua_chung(ky: tk.Ky, s: tk.TomTat, thieu: list, cuoc: list[tk.Cuoc], luc: datetime) -> Muc:
    doan = [tk.nhan_dinh(ky, s, thieu, luc.date())]
    if s.quan_so:
        doan.append(f"Đã gọi về nhà: {s.duoc_goi}/{s.quan_so} đồng chí, đạt {s.ti_le:.0%} quân số chiến sĩ.")
    so_buoi = len({c.buoi_id for c in cuoc if c.da_goi and c.buoi_id is not None})
    dau = f"Tổ chức {so_buoi} buổi gọi, " if ky.loai != "buoi" and so_buoi else ""
    cau = f"{dau}tổng số {s.so_cuoc} cuộc gọi"
    if s.so_cuoc:
        cau += f", bình quân {dinh_dang_thoi_luong_chu(s.binh_quan_giay)} mỗi cuộc"
    if s.khong_nghe:
        cau += f"; {s.khong_nghe} cuộc gọi nhưng gia đình không nghe máy hoặc không liên lạc được"
    doan.append(cau[0].upper() + cau[1:] + ".")
    if s.so_nguoi > s.duoc_goi:
        doan.append(f"Số cuộc gọi tính cả {s.so_nguoi - s.duoc_goi} đồng chí nay đã chuyển đơn vị hoặc ra quân.")
    if ky.loai != "buoi" and ky.den >= luc.date():
        doan.append(f"Số liệu tính đến {luc:%H:%M} ngày {luc:%d/%m/%Y}.")
    return Muc("Kết quả chung", doan)


def _theo_don_vi(cay, chon: int, quan_nhan, cuoc) -> tuple[list[list], list[tuple[str, int]]]:
    hang, thieu = [], []
    for d in tk.dong_don_vi(cay, chon):
        qs = sum(1 for q in quan_nhan if q["don_vi_id"] in d.don_vi)
        cua_dv = [c for c in cuoc if c.don_vi_id in d.don_vi]
        if not qs and not cua_dv:
            continue
        s = tk.tom_tat(cua_dv, qs)
        hang.append([len(hang) + 1, d.ten, qs, s.duoc_goi, s.chua_goi, s.so_cuoc, _binh_quan(s)])
        thieu.append((d.ten, s.chua_goi))
    return hang, thieu


def _chua_goi(quan_nhan, nguoi: list[tk.Nguoi], cuoc: list[tk.Cuoc]) -> Muc:
    """Người lâu chưa gọi nhất ở trên."""
    cap_bac = {q["id"]: NHAN_CAP_BAC.get(q["cap_bac"], "") for q in quan_nhan}
    khong_nghe = {c.quan_nhan_id for c in cuoc if not c.da_goi}
    chua = sorted((n for n in nguoi if not n.so_cuoc), key=lambda n: n.lan_cuoi or "")
    return Muc(f"Đồng chí chưa được gọi ({len(chua)})", bang=Bang(
        [Cot("STT", 7), Cot("Họ và tên", 26, giua=False), Cot("Cấp bậc", 15), Cot("Đơn vị", 12),
         Cot("Lần gọi gần nhất", 22), Cot("Ghi chú", 19)],
        [[i, n.ho_ten, cap_bac[n.id], n.don_vi, _luc(n.lan_cuoi), "Không nghe máy" if n.id in khong_nghe else ""]
         for i, n in enumerate(chua, 1)]))


def _tung_nguoi(quan_nhan, nguoi: list[tk.Nguoi]) -> Bang:
    """Theo thứ tự đơn vị như danh sách quân nhân."""
    cap_bac = {q["id"]: NHAN_CAP_BAC.get(q["cap_bac"], "") for q in quan_nhan}
    return Bang(
        [Cot("STT", 6), Cot("Họ và tên", 28, giua=False), Cot("Cấp bậc", 12), Cot("Đơn vị", 12), Cot("Số cuộc", 10),
         Cot("Tổng thời gian", 15), Cot("Bình quân mỗi cuộc", 15), Cot("Hay gọi cho", 16), Cot("Lần gọi gần nhất", 20),
         Cot("Mức độ gọi", 16)],
        [[i, n.ho_ten, cap_bac[n.id], n.don_vi, n.so_cuoc, ThoiLuong(n.tong_giay),
          ThoiLuong(round(n.tong_giay / n.so_cuoc)) if n.so_cuoc else None,
          QUAN_HE.get(n.quan_he.most_common(1)[0][0], "") if n.quan_he else "", _luc(n.lan_cuoi), NHOM[n.nhom]]
         for i, n in enumerate(nguoi, 1)])


def _so_goi(so: list[dict], ky_hieu: dict[int, str]) -> Bang:
    return Bang(
        [Cot("STT", 7), Cot("Thời gian", 21), Cot("Họ và tên", 26, giua=False), Cot("Đơn vị", 10), Cot("Gọi cho", 12),
         Cot("Họ tên người nghe", 24, giua=False), Cot("Số điện thoại", 17), Cot("Thời lượng", 12), Cot("Kết quả", 22),
         Cot("Ghi chú", 28, giua=False)],
        [[i, datetime.fromisoformat(c["bat_dau_luc"]), c["ho_ten"], ky_hieu.get(c["don_vi_id"], ""),
          QUAN_HE.get(c["quan_he"], ""), c["ten_nguoi_nghe"], dinh_dang(c["so_dien_thoai"]),
          ThoiLuong(c["thoi_luong"] or 0) if c["ket_qua"] == "da_goi" else None, KET_QUA_CUOC_GOI[c["ket_qua"]],
          c["ghi_chu"]] for i, c in enumerate(so, 1)])
