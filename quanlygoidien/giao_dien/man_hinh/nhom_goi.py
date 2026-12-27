"""Dòng danh sách theo nhóm trong buổi gọi: chờ gọi (chia nhóm ưu tiên), đang gọi, đã gọi. Mỗi nhóm một màu.
Dùng chung cho màn điều hành và hộp thoại chọn người."""

from __future__ import annotations

from datetime import date

from quanlygoidien.giao_dien.danh_sach_nguoi import Dong, dau_nhom
from quanlygoidien.nghiep_vu.buoi_goi import NHOM_CHO
from quanlygoidien.nghiep_vu.thoi_gian import cach_day, dinh_dang_thoi_luong, so_ngay_tu

TONG_CHO = {"goi_lai": "ho_phach", "uu_tien": "cam", "lan_luot": "xam", "nhuong": "xam"}


def dong_cho(ds: list[dict], ngay: date) -> list[Dong]:
    """Người chưa được gọi, xếp sẵn theo nhóm (``Kho.theo_doi_buoi``). Bên phải: lần gọi gần nhất."""
    ket_qua = []
    for nhom, (ten, vi_sao) in NHOM_CHO.items():
        cua = [q for q in ds if q["nhom"] == nhom]
        if not cua:
            continue
        ket_qua.append(dau_nhom(ten, len(cua), vi_sao, TONG_CHO[nhom]))
        for q in cua:
            phu, tong = q["ky_hieu_don_vi"], "xam"
            if not q["so_nguoi_than"]:
                phu, tong = f"{phu} · chưa có số người thân", "do"
            elif q["khong_nghe_luc"]:
                phu, tong = f"{phu} · không nghe máy lúc {q['khong_nghe_luc'][11:16]}", "ho_phach"
            so_ngay = so_ngay_tu(q["lan_goi_cuoi"], ngay)
            ket_qua.append(Dong(q["id"], q["ho_ten"], phu, tong, [(
                "Chưa gọi" if so_ngay is None else cach_day(so_ngay), f"tuần này {q['tuan'][0]} cuộc",
                "cam" if nhom == "uu_tien" else "xam")]))
    return ket_qua


def dong_dang(ds: list[dict]) -> list[Dong]:
    """Người đang gọi ở máy khác (trong hộp thoại chọn người: chỉ để biết, không chọn được)."""
    cua = [q for q in ds if q["nhom"] == "dang"]
    return [dau_nhom("Đang gọi", len(cua), "", "cam")] * bool(cua) + [
        Dong(q["id"], q["ho_ten"], q["ky_hieu_don_vi"], cot=[(f"Máy {q['may']}", "", "cam")], mo=True) for q in cua]


def dong_da(ds: list[dict]) -> list[Dong]:
    """Người đã gọi trong buổi (chọn được, nếu cần gọi thêm)."""
    cua = [q for q in ds if q["nhom"] == "da"]
    return [dau_nhom("Đã gọi buổi này", len(cua), "", "xanh")] * bool(cua) + [
        Dong(q["id"], q["ho_ten"], q["ky_hieu_don_vi"], tong_chinh="xanh",
             cot=[(dinh_dang_thoi_luong(q["buoi_nay"][1]), f"{q['buoi_nay'][0]} cuộc", "xanh")]) for q in cua]
