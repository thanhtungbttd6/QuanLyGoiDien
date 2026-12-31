"""Mở sổ thật hoặc sổ mẫu. Hai sổ là hai file riêng nên không bao giờ lẫn dữ liệu.

Sổ mẫu tự dời ngày: mỗi lần mở, mọi buổi gọi và cuộc gọi được dời theo số ngày đã trôi qua, nên buổi gần nhất luôn là
tối qua. Những gì người xem đã nhập thử vẫn giữ, muốn như ban đầu thì tạo lại (``moi=True``).
"""

from __future__ import annotations

from datetime import date, datetime

from quanlygoidien.cau_hinh import duong_dan_csdl
from quanlygoidien.du_lieu import du_lieu_mau
from quanlygoidien.du_lieu.kho import Kho
from quanlygoidien.nghiep_vu.buoi_goi import goi_y_ten


def mo_so(loai: str, moi: bool = False, hom_nay: date | None = None) -> Kho:
    """``loai``: ``that`` | ``mau``. ``moi``: tạo lại sổ mẫu từ đầu (không áp dụng cho sổ thật)."""
    duong_dan = duong_dan_csdl(loai)
    if loai == "that":
        return Kho(duong_dan)
    hom_nay = hom_nay or date.today()
    if not moi and duong_dan.exists():
        kho = Kho(duong_dan)
        if kho.la_mau:
            doi_ngay(kho, hom_nay)
            return kho
        kho.dong()                      # lần tạo trước bị tắt máy giữa chừng: tạo lại
    for duoi in ("", "-wal", "-shm"):
        duong_dan.with_name(duong_dan.name + duoi).unlink(missing_ok=True)
    kho = Kho(duong_dan)
    du_lieu_mau.nap(kho, hom_nay)
    kho.dat_thong_tin("so_mau_ngay", hom_nay.isoformat())
    return kho


def doi_ngay(kho: Kho, hom_nay: date) -> int:
    """Dời mọi ngày giờ cho sát ``hom_nay``. Trả số ngày đã dời (0: vừa tạo hôm nay, hoặc đang có buổi gọi dở)."""
    kho.don_cuoc_treo()
    kho.don_buoi_bo_quen()
    so_ngay = (hom_nay - date.fromisoformat(kho.lay_thong_tin("so_mau_ngay"))).days
    if not so_ngay or kho.buoi_dang_dien_ra():
        return 0
    lui = f"{so_ngay:+d} days"
    with kho.giao_dich() as kn:
        for b in kn.execute("SELECT id, ten, ngay, gio_bat_dau FROM buoi_goi").fetchall():
            dau = datetime.fromisoformat(f"{b['ngay']}T{b['gio_bat_dau']}:00")
            if b["ten"] == goi_y_ten(dau):          # tên có thứ, ngày: đặt lại theo ngày mới
                moi = datetime.fromordinal(dau.toordinal() + so_ngay).replace(hour=dau.hour, minute=dau.minute)
                kn.execute("UPDATE buoi_goi SET ten = ? WHERE id = ?", (goi_y_ten(moi), b["id"]))
        kn.execute("UPDATE buoi_goi SET ngay = date(ngay, ?)", (lui,))
        for bang in ("buoi_goi", "cuoc_goi"):
            kn.execute(f"UPDATE {bang} SET bat_dau_luc = strftime('%Y-%m-%dT%H:%M:%S', bat_dau_luc, ?),"
                       " ket_thuc_luc = strftime('%Y-%m-%dT%H:%M:%S', ket_thuc_luc, ?)", (lui, lui))
        kn.execute("UPDATE thong_tin SET gia_tri = ? WHERE khoa = 'so_mau_ngay'", (hom_nay.isoformat(),))
    return so_ngay
