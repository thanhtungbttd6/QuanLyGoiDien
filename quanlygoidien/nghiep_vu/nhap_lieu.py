"""Nhập danh sách quân nhân từ bảng tính – phần "thông minh", thuần Python (đọc file nằm ở ``du_lieu/excel.py``).

So với phần mềm thăm thân (bắt đúng biểu mẫu 5 cột, đúng dòng 4):
  * Tự tìm dòng tiêu đề trong 15 dòng đầu của mọi trang tính; tên cột nhận nhiều cách viết, có / không dấu
    (``Họ và tên`` / ``Họ tên`` / ``HO TEN``, ``CB`` / ``Cấp bậc``…). Cột thứ tự tuỳ ý, cột thừa bỏ qua.
  * Cột ``Đơn vị`` khớp theo ký hiệu hoặc tên (``b1``, ``a2 b1``, ``Trung đội 1``); không có cột thì dùng đơn vị chọn sẵn.
  * Cấp bậc nhận cả tên đầy đủ lẫn ký hiệu (``B2``, ``Binh nhì``); họ tên tự viết hoa chữ đầu.
  * Số người thân: cột ``SĐT người thân`` + ``Quan hệ``, hoặc cột ghép quan hệ vào tên (``SĐT mẹ``, ``Số ĐT bố``).
  * Giữ quy tắc an toàn cũ: không nhận công thức, tối đa ``SO_DONG_TOI_DA`` dòng, trùng họ tên trong file là lỗi,
    trùng với hồ sơ đã có cùng đơn vị thì bỏ qua; ghi tất cả trong một giao dịch.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from quanlygoidien.nghiep_vu import so_dien_thoai
from quanlygoidien.nghiep_vu.danh_muc import NHAN_CAP_BAC, QUAN_HE
from quanlygoidien.nghiep_vu.quan_nhan import chuan_hoa_thang_nam, nhan_dien_cap_bac, nhan_dien_quan_he
from quanlygoidien.nghiep_vu.van_ban import gop_khoang_trang, khoa_so_khop, viet_hoa_ho_ten

SO_DONG_TOI_DA = 1000
SO_DONG_TIM_TIEU_DE = 15

# Tên cột chuẩn → các cách viết (đã qua khoa_so_khop).
TEN_COT = {
    "stt": ("stt", "tt", "so tt", "so thu tu"),
    "ho_ten": ("ho va ten", "ho ten", "ho ten chien si", "ho va ten chien si", "ho ten quan nhan", "ten"),
    "cap_bac": ("cap bac", "cb", "quan ham"),
    "chuc_vu": ("chuc vu", "cv"),
    "don_vi": ("don vi", "dv", "trung doi", "tieu doi", "phan doi", "b", "a"),
    "que_quan": ("que quan", "que", "dia chi", "noi o"),
    "ngay_nhap_ngu": ("nhap ngu", "ngay nhap ngu", "thang nhap ngu", "nn", "thoi gian nhap ngu"),
    "quan_he": ("quan he", "moi quan he", "quan he nguoi than"),
    "ten_nguoi_than": ("nguoi than", "ten nguoi than", "ho ten nguoi than", "ho va ten nguoi than"),
    "so_dien_thoai": ("sdt", "so dien thoai", "dien thoai", "dt", "sdt nguoi than", "so dien thoai nguoi than",
                      "so dt", "sdt gia dinh", "dien thoai gia dinh", "so dt nguoi than"),
}
NHAN_COT = {"stt": "STT", "ho_ten": "Họ và tên", "cap_bac": "Cấp bậc", "chuc_vu": "Chức vụ", "don_vi": "Đơn vị",
            "que_quan": "Quê quán", "ngay_nhap_ngu": "Nhập ngũ", "quan_he": "Quan hệ người thân",
            "ten_nguoi_than": "Họ tên người thân", "so_dien_thoai": "SĐT người thân"}
_TRA_COT = {bien_the: ten for ten, bien in TEN_COT.items() for bien_the in bien}
_COT_SDT_GHEP = re.compile(r"^(?:sdt|so dien thoai|dien thoai|so dt|dt)\s+(?:cua\s+)?(.+)$")

HOP_LE, CANH_BAO, BO_QUA, LOI = "hop_le", "canh_bao", "bo_qua", "loi"
NHAN_TRANG_THAI = {HOP_LE: "Hợp lệ", CANH_BAO: "Có lưu ý", BO_QUA: "Bỏ qua", LOI: "Lỗi"}


@dataclass
class CotNhanDien:
    chi_so: int            # cột thứ mấy (0 = cột A)
    loai: str              # khoá trong TEN_COT, hoặc "sdt_ghep"
    quan_he: str | None = None  # với cột SĐT ghép quan hệ


@dataclass
class DongNhap:
    dong_excel: int
    ho_ten: str = ""
    cap_bac: str = ""
    chuc_vu: str = ""
    don_vi_id: int | None = None
    don_vi_chu: str = ""
    que_quan: str = ""
    ngay_nhap_ngu: str = ""
    nguoi_than: list[dict] = field(default_factory=list)
    loi: list[str] = field(default_factory=list)
    luu_y: list[str] = field(default_factory=list)
    trung: bool = False

    @property
    def trang_thai(self) -> str:
        if self.loi:
            return LOI
        if self.trung:
            return BO_QUA
        return CANH_BAO if self.luu_y else HOP_LE

    @property
    def ghi_chu(self) -> str:
        return " ".join(self.loi + self.luu_y)


@dataclass
class KetQuaDoc:
    ten_trang: str = ""
    dong_tieu_de: int = 0                  # số dòng Excel (đếm từ 1)
    cot: list[CotNhanDien] = field(default_factory=list)
    dong: list[DongNhap] = field(default_factory=list)
    loi_chung: list[str] = field(default_factory=list)

    def dem(self) -> dict[str, int]:
        so = {HOP_LE: 0, CANH_BAO: 0, BO_QUA: 0, LOI: 0}
        for d in self.dong:
            so[d.trang_thai] += 1
        return so

    @property
    def dong_se_nhap(self) -> list[DongNhap]:
        return [d for d in self.dong if d.trang_thai in (HOP_LE, CANH_BAO)]

    def mo_ta_cot(self) -> str:
        phan = []
        for c in self.cot:
            if c.loai == "sdt_ghep":
                phan.append(f"SĐT {QUAN_HE[c.quan_he].lower()}")
            elif c.loai != "stt":
                phan.append(NHAN_COT[c.loai])
        return ", ".join(phan)


def nhan_dien_cot(tieu_de: list[object]) -> list[CotNhanDien]:
    """Nhận diện các cột từ một dòng tiêu đề; mỗi loại cột lấy cột đầu tiên khớp."""
    ket_qua: list[CotNhanDien] = []
    da_co: set[str] = set()
    for i, o in enumerate(tieu_de):
        khoa = khoa_so_khop(o)
        if not khoa:
            continue
        loai = _TRA_COT.get(khoa)
        if loai and loai not in da_co:
            ket_qua.append(CotNhanDien(i, loai))
            da_co.add(loai)
            continue
        khop = _COT_SDT_GHEP.match(khoa)
        if khop:
            quan_he = nhan_dien_quan_he(khop.group(1))
            if quan_he:
                ket_qua.append(CotNhanDien(i, "sdt_ghep", quan_he))
    return ket_qua


def tim_tieu_de(cac_trang: dict[str, list[list[object]]]) -> tuple[str, int, list[CotNhanDien]] | None:
    """Chọn (trang, chỉ số dòng, cột) có dòng tiêu đề khớp nhiều cột nhất; bắt buộc có cột họ tên."""
    tot_nhat = None
    for ten_trang, dong in cac_trang.items():
        for i, hang in enumerate(dong[:SO_DONG_TIM_TIEU_DE]):
            cot = nhan_dien_cot(hang)
            loai = {c.loai for c in cot}
            if "ho_ten" not in loai:
                continue
            diem = len(cot)
            if diem >= 2 and (tot_nhat is None or diem > tot_nhat[0]):
                tot_nhat = (diem, ten_trang, i, cot)
    return None if tot_nhat is None else tot_nhat[1:]


def phan_tich(cac_trang: dict[str, list[list[object]]], tra_don_vi, don_vi_mac_dinh: int | None,
              ho_ten_da_co: set[tuple[str, int]]) -> KetQuaDoc:
    """Đọc và kiểm tra toàn bộ dữ liệu.

    ``cac_trang``: tên trang → các dòng (danh sách ô). ``tra_don_vi(chu) -> (id | None, lời nhắn)`` khớp chữ trong
    cột đơn vị. ``ho_ten_da_co``: tập (khoá họ tên, đơn vị id) của hồ sơ đang có để phát hiện trùng.
    """
    kq = KetQuaDoc()
    tim = tim_tieu_de(cac_trang)
    if tim is None:
        kq.loi_chung.append("Không tìm thấy dòng tiêu đề có cột \"Họ và tên\" trong 15 dòng đầu. "
                            "Hãy dùng biểu mẫu của phần mềm hoặc đặt tên cột rõ ràng.")
        return kq
    kq.ten_trang, chi_so_tieu_de, kq.cot = tim
    kq.dong_tieu_de = chi_so_tieu_de + 1
    loai_cot = {c.loai for c in kq.cot}
    if "don_vi" not in loai_cot and not don_vi_mac_dinh:
        kq.loi_chung.append("File không có cột \"Đơn vị\". Hãy chọn đơn vị nhận danh sách.")
        return kq

    da_thay: set[tuple[str, int | None]] = set()
    cac_dong = cac_trang[kq.ten_trang]
    for i in range(chi_so_tieu_de + 1, len(cac_dong)):
        hang = cac_dong[i]
        if all(o is None or str(o).strip() == "" for o in hang):
            continue
        if len(kq.dong) >= SO_DONG_TOI_DA:
            kq.loi_chung.append(f"File vượt quá {SO_DONG_TOI_DA} dòng; chỉ đọc {SO_DONG_TOI_DA} dòng đầu.")
            break
        d = _doc_dong(i + 1, hang, kq.cot, tra_don_vi, don_vi_mac_dinh)
        if not d.ho_ten and not d.loi:
            continue  # dòng ghi chú, dòng cộng… không có họ tên
        if d.ho_ten and d.don_vi_id is not None:
            khoa = (khoa_so_khop(d.ho_ten), d.don_vi_id)
            if khoa in da_thay:
                d.loi.append("Trùng họ tên và đơn vị với một dòng phía trên.")
            elif khoa in ho_ten_da_co:
                d.trung = True
                d.luu_y.append("Đã có hồ sơ cùng họ tên trong đơn vị này.")
            da_thay.add(khoa)
        kq.dong.append(d)
    if not kq.dong:
        kq.loi_chung.append("Không có dòng dữ liệu nào dưới dòng tiêu đề.")
    return kq


def _gia_tri(hang: list[object], chi_so: int) -> object:
    return hang[chi_so] if chi_so < len(hang) else None


def _doc_dong(dong_excel: int, hang: list[object], cot: list[CotNhanDien], tra_don_vi,
              don_vi_mac_dinh: int | None) -> DongNhap:
    d = DongNhap(dong_excel)
    gia_tri: dict[str, object] = {}
    sdt_ghep: list[tuple[str, object]] = []
    for c in cot:
        o = _gia_tri(hang, c.chi_so)
        if isinstance(o, str) and o.strip().startswith("="):
            d.loi.append(f"Cột {NHAN_COT.get(c.loai, 'SĐT')} chứa công thức.")
            continue
        if c.loai == "sdt_ghep":
            sdt_ghep.append((c.quan_he, o))
        else:
            gia_tri[c.loai] = o

    d.ho_ten = viet_hoa_ho_ten(gia_tri.get("ho_ten"))
    if not d.ho_ten:
        if any(gop_khoang_trang(v) for k, v in gia_tri.items() if k != "stt"):
            d.loi.append("Thiếu họ tên.")
        return d

    cb = gop_khoang_trang(gia_tri.get("cap_bac"))
    if cb:
        ma = nhan_dien_cap_bac(cb)
        if ma:
            d.cap_bac = ma
        else:
            d.cap_bac = cb
            d.luu_y.append(f"Cấp bậc \"{cb}\" lạ, giữ nguyên.")
    d.chuc_vu = gop_khoang_trang(gia_tri.get("chuc_vu"))
    d.que_quan = gop_khoang_trang(gia_tri.get("que_quan"))
    try:
        d.ngay_nhap_ngu = chuan_hoa_thang_nam(gia_tri.get("ngay_nhap_ngu"))
    except ValueError:
        d.luu_y.append("Nhập ngũ sai định dạng, bỏ trống.")

    d.don_vi_chu = gop_khoang_trang(gia_tri.get("don_vi"))
    if d.don_vi_chu:
        d.don_vi_id, nhan = tra_don_vi(d.don_vi_chu)
        if d.don_vi_id is None:
            d.loi.append(nhan or f"Không tìm thấy đơn vị \"{d.don_vi_chu}\".")
    elif don_vi_mac_dinh:
        d.don_vi_id = don_vi_mac_dinh
    else:
        d.loi.append("Thiếu đơn vị.")

    # người thân: cột SĐT chung + quan hệ + tên
    if gop_khoang_trang(gia_tri.get("so_dien_thoai")):
        qh_chu = gia_tri.get("quan_he")
        qh = nhan_dien_quan_he(qh_chu) or "khac"
        if gop_khoang_trang(qh_chu) and qh == "khac" and khoa_so_khop(qh_chu) != "khac":
            d.luu_y.append(f"Quan hệ \"{gop_khoang_trang(qh_chu)}\" lạ, ghi là người thân khác.")
        _them_nguoi_than(d, qh, gia_tri.get("so_dien_thoai"), gia_tri.get("ten_nguoi_than"))
    for qh, so in sdt_ghep:
        if gop_khoang_trang(so):
            _them_nguoi_than(d, qh, so, None)
    if d.nguoi_than:
        d.nguoi_than[0]["lien_he_chinh"] = 1
    return d


def _them_nguoi_than(d: DongNhap, quan_he: str, so: object, ten: object) -> None:
    # một ô có thể ghi nhiều số: "0912345678 - 0987654321"
    chu = gop_khoang_trang(so if not isinstance(so, float) else f"{so:.0f}")
    if re.fullmatch(r"\d{9}", chu):  # Excel làm mất số 0 đầu
        chu = "0" + chu
    for phan in re.split(r"[;,/]| - |\s{2,}", chu):
        so_chuan = so_dien_thoai.chuan_hoa(phan)
        if not so_chuan:
            continue
        if re.fullmatch(r"\d{9}", so_chuan):
            so_chuan = "0" + so_chuan
        if not so_dien_thoai.hop_le(so_chuan):
            d.luu_y.append(f"Số \"{phan.strip()}\" không hợp lệ, bỏ qua.")
            continue
        if any(nt["so_dien_thoai"] == so_chuan for nt in d.nguoi_than):
            continue
        d.nguoi_than.append({"quan_he": quan_he, "ho_ten": viet_hoa_ho_ten(ten), "so_dien_thoai": so_chuan,
                             "lien_he_chinh": 0})


def nhan_cap_bac(ma: str) -> str:
    return NHAN_CAP_BAC.get(ma, ma)
