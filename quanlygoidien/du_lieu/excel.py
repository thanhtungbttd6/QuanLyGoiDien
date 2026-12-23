"""Đọc bảng tính để nhập danh sách và tạo biểu mẫu nhập (openpyxl, không cần Excel trên máy)."""

from __future__ import annotations

from pathlib import Path

from quanlygoidien.cau_hinh import TEN_DAY_DU
from quanlygoidien.nghiep_vu.danh_muc import CAP_BAC, QUAN_HE

KICH_THUOC_TOI_DA = 10 * 1024 * 1024  # 10 MB


def doc_bang_tinh(duong_dan: Path | str) -> dict[str, list[list[object]]]:
    """Mọi trang tính → các dòng giá trị (bỏ công thức thì giữ nguyên chuỗi ``=...`` để báo lỗi).
    Nhận .xlsx / .xlsm; .xls (Excel 97–2003) và .csv báo rõ cần lưu lại dạng .xlsx."""
    from openpyxl import load_workbook

    duong_dan = Path(duong_dan)
    duoi = duong_dan.suffix.lower()
    if duoi in (".xls", ".csv", ".ods"):
        raise ValueError(f"Phần mềm đọc file .xlsx. Hãy mở file {duong_dan.name} bằng Excel và "
                         "Lưu thành (Save As) dạng \"Excel Workbook (*.xlsx)\".")
    if duong_dan.stat().st_size > KICH_THUOC_TOI_DA:
        raise ValueError("File quá lớn (trên 10 MB).")
    try:
        so = load_workbook(duong_dan, read_only=True, data_only=False)
    except Exception as loi:  # noqa: BLE001 – openpyxl ném nhiều loại lỗi
        raise ValueError(f"Không đọc được file {duong_dan.name}. File có đang mở bằng mật khẩu hoặc bị hỏng?") from loi
    try:
        ket_qua = {}
        for trang in so.worksheets:
            ket_qua[trang.title] = [list(hang) for hang in trang.iter_rows(values_only=True)]
        return ket_qua
    finally:
        so.close()


COT_BIEU_MAU = [
    ("STT", 6), ("Họ và tên", 26), ("Cấp bậc", 11), ("Chức vụ", 10), ("Đơn vị", 10), ("Quê quán", 22),
    ("Nhập ngũ", 11), ("Quan hệ người thân", 16), ("Họ tên người thân", 22), ("SĐT người thân", 16),
]


def tao_bieu_mau(duong_dan: Path | str, ky_hieu_don_vi: list[str] | None = None) -> None:
    """Biểu mẫu nhập danh sách: tiêu đề ở dòng 4 như biểu mẫu thăm thân, thêm cột Đơn vị và người thân,
    ô chọn sẵn cho Cấp bậc / Quan hệ / Đơn vị, một dòng ví dụ in nghiêng."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    so = Workbook()
    trang = so.active
    trang.title = "Danh sach"
    vien = Side(style="thin", color="D6D0C3")
    trang["A1"] = TEN_DAY_DU.upper()
    trang["A1"].font = Font(name="Times New Roman", size=11, bold=True, color="3B6A52")
    trang["A2"] = "BIỂU MẪU NHẬP DANH SÁCH QUÂN NHÂN"
    trang["A2"].font = Font(name="Times New Roman", size=14, bold=True)
    trang["A3"] = ("Ghi từ dòng 5, ví dụ: 1 | Nguyễn Văn An | B2 | cs | a1 b1 | Yên Sở, Hà Nội | 02/2026 | Mẹ | "
                   "Trần Thị Bình | 0912 345 678. Thêm số người thân khác bằng cột \"SĐT bố\", \"SĐT vợ\"…")
    trang["A3"].font = Font(name="Times New Roman", size=10, italic=True, color="6B675F")
    for i, (ten, rong) in enumerate(COT_BIEU_MAU, start=1):
        o = trang.cell(4, i, ten)
        o.font = Font(name="Times New Roman", size=12, bold=True, color="3B6A52")
        o.fill = PatternFill("solid", fgColor="E7F0EA")
        o.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        o.border = Border(top=vien, bottom=vien, left=vien, right=vien)
        trang.column_dimensions[o.column_letter].width = rong
    trang.row_dimensions[4].height = 32
    for hang in range(5, 205):
        for cot in (7, 10):  # Nhập ngũ, SĐT: định dạng chữ để giữ số 0 đầu
            trang.cell(hang, cot).number_format = "@"
    ds_cb = DataValidation(type="list", formula1='"' + ",".join(kh for _, _, kh in CAP_BAC) + '"', allow_blank=True)
    ds_qh = DataValidation(type="list", formula1='"' + ",".join(QUAN_HE.values()) + '"', allow_blank=True)
    for dv, cot in ((ds_cb, "C"), (ds_qh, "H")):
        dv.error = "Chọn trong danh sách hoặc để trống."
        dv.showErrorMessage = False  # vẫn cho ghi giá trị khác, phần mềm sẽ báo khi nhập
        trang.add_data_validation(dv)
        dv.add(f"{cot}5:{cot}1000")
    if ky_hieu_don_vi:
        trang_dv = so.create_sheet("Don vi")
        for i, kh in enumerate(ky_hieu_don_vi, start=1):
            trang_dv.cell(i, 1, kh)
        ds_dv = DataValidation(type="list", formula1=f"='Don vi'!$A$1:$A${len(ky_hieu_don_vi)}", allow_blank=True)
        ds_dv.showErrorMessage = False
        trang.add_data_validation(ds_dv)
        ds_dv.add("E5:E1000")
    trang.freeze_panes = "C5"
    so.save(duong_dan)
