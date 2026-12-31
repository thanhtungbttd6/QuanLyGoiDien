"""Mở sổ thật hoặc sổ mẫu. Hai sổ là hai file riêng nên không bao giờ lẫn dữ liệu.

Sổ mẫu tự dời ngày: mỗi lần mở, mọi buổi gọi và cuộc gọi được dời theo số ngày đã trôi qua, nên buổi gần nhất luôn là
tối qua. Những gì người xem đã nhập thử vẫn giữ, muốn như ban đầu thì tạo lại (``moi=True``).
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from quanlygoidien.cau_hinh import duong_dan_csdl, thu_muc_du_lieu
from quanlygoidien.du_lieu import du_lieu_mau, sao_luu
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


# Số của mẹ bốn chiến sĩ đầu trong các bộ dữ liệu mẫu trước bản 1.0.0, khi dữ liệu mẫu còn nạp thẳng vào sổ thật
_SO_MAU_CU = ("0902801122", "0901217668", "0902619869", "0904659647",
              "0901815908", "0906030824", "0900937865", "0901862527")


def don_so_that() -> Path | None:
    """Sổ thật từng nạp dữ liệu mẫu (bản cũ) thì cất vào ``sao-luu`` để bắt đầu sổ trống. Trả nơi cất.
    Chỉ xét một lần trên mỗi máy, nên khôi phục lại bản đã cất thì không bị cất lần nữa."""
    dau, duong_dan = thu_muc_du_lieu() / "da-don-so-that.txt", duong_dan_csdl()
    if dau.exists():
        return None
    cu = None
    if duong_dan.exists():
        kho = Kho(duong_dan)
        try:
            tu_mau = kho._kn.execute("SELECT COUNT(DISTINCT so_dien_thoai) FROM nguoi_than WHERE so_dien_thoai IN"
                                     f" ({','.join('?' * len(_SO_MAU_CU))})", _SO_MAU_CU).fetchone()[0] >= 2
            goc = kho.dai_doi()
            if goc["ten"] == "Đại đội 1" and kho.trong() and not kho._kn.execute("SELECT 1 FROM nhat_ky").fetchone():
                kho.sua_don_vi(goc["id"], kho.TEN_DAI_DOI_MAC_DINH, "c")    # tên bản cũ tự đặt, chưa ai dùng
        finally:
            kho.dong()
        if tu_mau:
            cu = sao_luu.cat_so_cu(duong_dan)
    dau.write_text(str(cu or ""), encoding="utf-8")
    return cu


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
