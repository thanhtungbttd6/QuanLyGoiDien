"""Danh mục mã ↔ nhãn hiển thị.

Mã (khoá dict) là chuỗi không dấu lưu trong CSDL – KHÔNG đổi mã đã dùng.
Nhãn (giá trị) là chữ hiển thị trên giao diện, sửa thoải mái.
"""

from __future__ import annotations

# Cấp đơn vị. Tiểu đội có thể thuộc trung đội, hoặc trực thuộc đại đội (tiểu đội hoả lực).
CAP_DON_VI = {
    "dai_doi": "Đại đội",
    "trung_doi": "Trung đội",
    "tieu_doi": "Tiểu đội",
    "bo_phan": "Bộ phận",         # C bộ, tổ anh nuôi…
}

TRANG_THAI_QUAN_NHAN = {
    "dang_cong_tac": "Đang công tác",
    "da_chuyen": "Đã chuyển đơn vị",
    "da_ra_quan": "Đã ra quân",
}

# Cấp bậc: (mã, nhãn đầy đủ, ký hiệu viết tắt)
CAP_BAC = [
    ("binh_nhi", "Binh nhì", "B2"),
    ("binh_nhat", "Binh nhất", "B1"),
    ("ha_si", "Hạ sĩ", "H1"),
    ("trung_si", "Trung sĩ", "H2"),
    ("thuong_si", "Thượng sĩ", "H3"),
    ("thieu_uy", "Thiếu úy", "1/"),
    ("trung_uy", "Trung úy", "2/"),
    ("thuong_uy", "Thượng úy", "3/"),
    ("dai_uy", "Đại úy", "4/"),
    ("qncn", "Quân nhân chuyên nghiệp", "QNCN"),
]
NHAN_CAP_BAC = {ma: nhan for ma, nhan, _ in CAP_BAC}
KY_HIEU_CAP_BAC = {ma: kh for ma, _, kh in CAP_BAC}

# Chức vụ viết tắt theo thói quen đơn vị (giữ nguyên chữ thường).
CHUC_VU = ["ct", "pct", "ctv", "ctv/p", "bt", "bp", "at", "ap", "kđt", "y tá", "cs"]

QUAN_HE = {
    "bo": "Bố",
    "me": "Mẹ",
    "vo": "Vợ",
    "con": "Con",
    "anh": "Anh",
    "chi": "Chị",
    "em": "Em",
    "ong": "Ông",
    "ba": "Bà",
    "nguoi_yeu": "Người yêu",
    "ban": "Bạn",
    "khac": "Người thân khác",
}

TRANG_THAI_BUOI_GOI = {
    "ke_hoach": "Kế hoạch",
    "dang_dien_ra": "Đang diễn ra",
    "da_ket_thuc": "Đã kết thúc",
}

KET_QUA_CUOC_GOI = {
    "dang_goi": "Đang gọi",       # đồng hồ đang chạy, chưa tính vào thống kê
    "da_goi": "Đã gọi",
    "khong_nghe_may": "Không nghe máy",
    "khong_lien_lac_duoc": "Không liên lạc được",
    "huy": "Huỷ",
}
# Kết quả được tính là "đã được gọi" khi thống kê ai chưa gọi.
KET_QUA_TINH_LA_DA_GOI = {"da_goi"}

CHE_DO_DEM = {
    "dem_nguoc": "Đếm ngược",     # có thời lượng cho phép, hết giờ thì báo
    "bam_gio": "Bấm giờ",         # đếm xuôi, không giới hạn
}

THOI_LUONG_MAC_DINH_GIAY = 5 * 60   # thời lượng cho phép mặc định của một cuộc gọi
