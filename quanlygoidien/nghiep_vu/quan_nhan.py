"""Quy tắc hồ sơ quân nhân và danh bạ người thân."""

from __future__ import annotations

import re
from datetime import date, datetime

from quanlygoidien.nghiep_vu import so_dien_thoai
from quanlygoidien.nghiep_vu.danh_muc import (
    CAP_BAC, CAP_BAC_CHIEN_SI, CHUC_VU_CAN_BO, NHAN_CAP_BAC, QUAN_HE, TRANG_THAI_QUAN_NHAN,
)
from quanlygoidien.nghiep_vu.van_ban import gop_khoang_trang, khoa_so_khop, viet_hoa_ho_ten

DO_DAI_HO_TEN_TOI_DA = 80

# Khoá so khớp (không dấu, thường) → mã cấp bậc. Nhận cả tên đầy đủ lẫn ký hiệu viết tắt.
_NHAN_DIEN_CAP_BAC: dict[str, str] = {}
for _ma, _nhan, _kh in CAP_BAC:
    _NHAN_DIEN_CAP_BAC[khoa_so_khop(_nhan)] = _ma
    _NHAN_DIEN_CAP_BAC[khoa_so_khop(_kh)] = _ma
_NHAN_DIEN_CAP_BAC.update({"binh 2": "binh_nhi", "binh 1": "binh_nhat", "b 2": "binh_nhi", "b 1": "binh_nhat",
                           "h 1": "ha_si", "h 2": "trung_si", "h 3": "thuong_si"})

_NHAN_DIEN_QUAN_HE = {khoa_so_khop(nhan): ma for ma, nhan in QUAN_HE.items()}
_NHAN_DIEN_QUAN_HE.update({"cha": "bo", "ma": "me", "bo me": "bo", "ny": "nguoi_yeu",
                           "anh trai": "anh", "chi gai": "chi", "em trai": "em", "em gai": "em",
                           "ong noi": "ong", "ong ngoai": "ong", "ba noi": "ba", "ba ngoai": "ba"})


def nhan_dien_cap_bac(chu: object) -> str | None:
    """``"B2"``, ``"binh nhì"``, ``"Binh Nhi"`` → ``"binh_nhi"``; không nhận ra → None."""
    khoa = khoa_so_khop(chu)
    if not khoa:
        return None
    return _NHAN_DIEN_CAP_BAC.get(khoa) or _NHAN_DIEN_CAP_BAC.get(khoa.replace(" ", ""))


def la_chien_si(cap_bac: str | None, chuc_vu: str | None = "") -> bool:
    """Chỉ hạ sĩ quan, binh sĩ được tính vào gọi điện và thống kê. Theo cấp bậc; hồ sơ không ghi cấp bậc thì xét chức
    vụ, chưa rõ thì coi là chiến sĩ (để không bỏ sót người)."""
    cap_bac = cap_bac or ""
    if cap_bac in NHAN_CAP_BAC:
        return cap_bac in CAP_BAC_CHIEN_SI
    if "/" in cap_bac or set(khoa_so_khop(cap_bac).split()) & {"uy", "ta", "tuong", "qncn"}:   # "Thiếu tá", "1//"
        return False
    return gop_khoang_trang(chuc_vu).lower() not in CHUC_VU_CAN_BO


def nhan_dien_quan_he(chu: object) -> str | None:
    """``"Mẹ"``, ``"me"``, ``"Người yêu"`` → mã trong ``QUAN_HE``; không nhận ra → None."""
    khoa = khoa_so_khop(chu)
    if not khoa:
        return None
    if khoa in QUAN_HE:
        return khoa
    return _NHAN_DIEN_QUAN_HE.get(khoa)


def chuan_hoa_thang_nam(gia_tri: object) -> str:
    """Ngày / tháng nhập ngũ: ``datetime``, ``"02/2025"``, ``"2025-02"``, ``"15/02/2025"`` → ``"2025-02"``;
    trống → ``""``. Sai định dạng → ValueError."""
    if gia_tri in (None, ""):
        return ""
    if isinstance(gia_tri, (datetime, date)):
        return f"{gia_tri.year:04d}-{gia_tri.month:02d}"
    chu = gop_khoang_trang(gia_tri)
    for mau, nhom in ((r"(\d{1,2})[/.-](\d{4})", (2, 1)), (r"(\d{4})[/.-](\d{1,2})(?:[/.-]\d{1,2})?", (1, 2)),
                      (r"\d{1,2}[/.-](\d{1,2})[/.-](\d{4})", (2, 1))):
        khop = re.fullmatch(mau, chu)
        if khop:
            nam, thang = int(khop.group(nhom[0])), int(khop.group(nhom[1]))
            if 1 <= thang <= 12 and 1950 <= nam <= 2100:
                return f"{nam:04d}-{thang:02d}"
    raise ValueError(f"Tháng nhập ngũ không hợp lệ: \"{chu}\" (ghi dạng 02/2025).")


def hien_thi_thang_nam(gia_tri: str | None) -> str:
    """``"2025-02"`` → ``"02/2025"``."""
    if not gia_tri or len(gia_tri) < 7:
        return gia_tri or ""
    return f"{gia_tri[5:7]}/{gia_tri[:4]}"


def kiem_tra_quan_nhan(du_lieu: dict) -> dict:
    """Chuẩn hoá và kiểm tra hồ sơ trước khi lưu. Trả bản đã chuẩn hoá; sai → ValueError (lời cho cán bộ)."""
    ho_ten = viet_hoa_ho_ten(du_lieu.get("ho_ten"))
    if not ho_ten:
        raise ValueError("Vui lòng nhập họ tên.")
    if len(ho_ten) > DO_DAI_HO_TEN_TOI_DA:
        raise ValueError(f"Họ tên không được quá {DO_DAI_HO_TEN_TOI_DA} ký tự.")
    if not du_lieu.get("don_vi_id"):
        raise ValueError("Vui lòng chọn đơn vị.")
    trang_thai = du_lieu.get("trang_thai") or "dang_cong_tac"
    if trang_thai not in TRANG_THAI_QUAN_NHAN:
        raise ValueError("Trạng thái không hợp lệ.")
    return {
        "ho_ten": ho_ten,
        "cap_bac": gop_khoang_trang(du_lieu.get("cap_bac")),
        "chuc_vu": gop_khoang_trang(du_lieu.get("chuc_vu")),
        "don_vi_id": int(du_lieu["don_vi_id"]),
        "ngay_nhap_ngu": chuan_hoa_thang_nam(du_lieu.get("ngay_nhap_ngu")),
        "que_quan": gop_khoang_trang(du_lieu.get("que_quan")),
        "trang_thai": trang_thai,
        "ghi_chu": (du_lieu.get("ghi_chu") or "").strip(),
    }


def kiem_tra_nguoi_than(danh_sach: list[dict]) -> list[dict]:
    """Chuẩn hoá danh bạ: số hợp lệ, không trùng; liên hệ chính tối đa một (mặc định người đầu tiên)."""
    ket_qua: list[dict] = []
    da_co: set[str] = set()
    for i, nt in enumerate(danh_sach, start=1):
        so = so_dien_thoai.chuan_hoa(nt.get("so_dien_thoai"))
        ten = viet_hoa_ho_ten(nt.get("ho_ten"))
        if not so and not ten:
            continue  # dòng trống
        if not so_dien_thoai.hop_le(so):
            raise ValueError(f"Người thân thứ {i}: số điện thoại \"{nt.get('so_dien_thoai') or ''}\" không hợp lệ.")
        if so in da_co:
            raise ValueError(f"Số {so_dien_thoai.dinh_dang(so)} bị nhập trùng.")
        quan_he = nt.get("quan_he") or "khac"
        if quan_he not in QUAN_HE:
            raise ValueError(f"Người thân thứ {i}: quan hệ không hợp lệ.")
        da_co.add(so)
        ket_qua.append({"id": nt.get("id"), "ho_ten": ten, "quan_he": quan_he, "so_dien_thoai": so,
                        "lien_he_chinh": 1 if nt.get("lien_he_chinh") else 0, "ghi_chu": (nt.get("ghi_chu") or "").strip()})
    if ket_qua and sum(nt["lien_he_chinh"] for nt in ket_qua) != 1:
        for j, nt in enumerate(ket_qua):
            nt["lien_he_chinh"] = 1 if j == 0 else 0
    return ket_qua
