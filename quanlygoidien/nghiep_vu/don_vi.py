"""Quy tắc tổ chức đơn vị (theo phần mềm thăm thân, bỏ tài khoản trung đội).

Cây: một **đại đội** gốc → **trung đội**, **tiểu đội trực thuộc** (hoả lực), **bộ phận** (Ban chỉ huy, C bộ…)
→ trung đội có các **tiểu đội**. Quân nhân thuộc bất kỳ nút nào.
"""

from __future__ import annotations

import re

from quanlygoidien.nghiep_vu.danh_muc import CAP_DON_VI
from quanlygoidien.nghiep_vu.van_ban import gop_khoang_trang

DO_DAI_TEN_TOI_DA = 100
DO_DAI_KY_HIEU_TOI_DA = 20

# Cấp con được phép dưới mỗi cấp cha.
CAP_CON_HOP_LE = {
    "dai_doi": ("trung_doi", "tieu_doi", "bo_phan"),
    "trung_doi": ("tieu_doi",),
    "tieu_doi": (),
    "bo_phan": (),
}

# Tiền tố gợi ý: trung đội b1, b2…; tiểu đội a1, a2…
_TIEN_TO = {"trung_doi": ("Trung đội", "b"), "tieu_doi": ("Tiểu đội", "a"), "bo_phan": ("Bộ phận", "")}


def kiem_tra_ten(ten: str) -> str:
    ten = gop_khoang_trang(ten)
    if not ten:
        raise ValueError("Tên đơn vị không được để trống.")
    if len(ten) > DO_DAI_TEN_TOI_DA:
        raise ValueError(f"Tên đơn vị không được quá {DO_DAI_TEN_TOI_DA} ký tự.")
    return ten


def kiem_tra_ky_hieu(ky_hieu: str) -> str:
    ky_hieu = gop_khoang_trang(ky_hieu)
    if not ky_hieu:
        raise ValueError("Ký hiệu đơn vị không được để trống (ví dụ: b1, a2, a.ĐL).")
    if len(ky_hieu) > DO_DAI_KY_HIEU_TOI_DA:
        raise ValueError(f"Ký hiệu không được quá {DO_DAI_KY_HIEU_TOI_DA} ký tự.")
    return ky_hieu


def kiem_tra_cap_con(cap_cha: str, cap: str) -> None:
    if cap not in CAP_DON_VI:
        raise ValueError("Loại đơn vị không hợp lệ.")
    if cap not in CAP_CON_HOP_LE.get(cap_cha, ()):
        raise ValueError(f"Không thể thêm {CAP_DON_VI[cap].lower()} vào {CAP_DON_VI[cap_cha].lower()}.")


def goi_y_moi(cap: str, ky_hieu_anh_em: list[str]) -> tuple[str, str]:
    """Gợi ý (tên, ký hiệu) cho đơn vị mới: số nhỏ nhất chưa dùng trong cùng cấp cha (như mã tự sinh của thăm thân)."""
    ten_goc, tien_to = _TIEN_TO.get(cap, ("Đơn vị", ""))
    if not tien_to:
        return ten_goc, ""
    da_dung = set()
    for kh in ky_hieu_anh_em:
        khop = re.fullmatch(re.escape(tien_to) + r"(\d+)", (kh or "").strip().lower())
        if khop:
            da_dung.add(int(khop.group(1)))
    so = 1
    while so in da_dung:
        so += 1
    return f"{ten_goc} {so}", f"{tien_to}{so}"


def ky_hieu_day_du(chuoi_ky_hieu: list[str]) -> str:
    """Ký hiệu đơn vị viết nhỏ trước lớn sau, bỏ cấp đại đội: [c1, b1, a2] → ``a2 b1``; [c1] → ``c1``."""
    if len(chuoi_ky_hieu) <= 1:
        return chuoi_ky_hieu[0] if chuoi_ky_hieu else ""
    return " ".join(reversed(chuoi_ky_hieu[1:]))
