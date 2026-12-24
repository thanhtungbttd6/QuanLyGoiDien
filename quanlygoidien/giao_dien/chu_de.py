"""Hệ thiết kế "NGÀ & CAM": nền sáng, ấm, bo góc mềm – lấy cảm hứng từ giao diện Claude.

Tỷ lệ màu 60 – 30 – 10:
  * 60 % nền trung tính: trắng ngà ``NEN`` / trắng ``THE`` / chữ than ``CHU``.
  * 30 % màu phụ dịu: xanh lá mạ ``XANH*`` – thanh điều hướng, nhãn thông tin, trạng thái "đã gọi".
  * 10 % màu nhấn: cam đất ``CAM*`` – mục đang chọn (cam nhạt), nút chính, ô đang nhập, đồng hồ đếm.
Đỏ ``DO`` và hổ phách ``HO_PHACH`` chỉ dùng cho cảnh báo / chú ý, không dùng trang trí.

Phông chữ nhúng (OFL) trong ``tai_nguyen/phong_chu``:
  * ``Plus Jakarta Sans`` – mọi chữ giao diện, số liệu.
  * ``Lora`` – chỉ tiêu đề trang và số lớn trên thẻ, tạo nét ấm, khác phần mềm văn phòng.
Mọi màu, phông lấy từ file này; màn hình không viết mã màu tại chỗ.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase

from quanlygoidien.cau_hinh import thu_muc_tai_nguyen


class Mau:
    # 60 % – nền trung tính
    NEN = "#FAF9F5"          # nền cửa sổ (trắng ngà)
    THE = "#FFFFFF"          # thẻ, bảng, ô nhập
    NEN_PHU = "#F3F1EA"      # vùng phụ, dòng xen kẽ, thanh tiến độ rỗng
    VIEN = "#E8E4DA"
    VIEN_DAM = "#D6D0C3"
    CHU = "#1F1E1B"
    CHU_PHU = "#6B675F"
    CHU_MO = "#A29D92"

    # 30 % – xanh lá mạ dịu
    XANH = "#4E8467"         # chữ / biểu tượng
    XANH_DAM = "#3B6A52"
    XANH_NHAT = "#E7F0EA"    # nền thanh điều hướng, chip thông tin
    XANH_VUA = "#CFE2D6"     # viền / thanh biểu đồ phụ
    XANH_BIEU_DO = "#8FB5A0"  # cột biểu đồ ngoài kỳ đang xem (cột đang xem: CAM)

    # 10 % – cam nhấn
    CAM = "#D97757"          # nút chính, viền ô đang nhập, đồng hồ
    CAM_DAM = "#B85C3E"      # chữ trên nền cam nhạt, nút chính khi rê chuột
    CAM_NHAT = "#FBE6DA"     # mục đang chọn / đã tích
    CAM_NHAT_2 = "#FDF2EC"   # rê chuột
    CAM_VIEN = "#F1C3AC"

    # cảnh báo
    HO_PHACH = "#B7791F"
    HO_PHACH_NHAT = "#FBF0D9"
    DO = "#C2493D"
    DO_NHAT = "#FBE7E4"

    @staticmethod
    def q(ma: str, alpha: int = 255) -> QColor:
        c = QColor(ma)
        c.setAlpha(alpha)
        return c


M = Mau

PHONG_CHU = "Plus Jakarta Sans"
PHONG_TIEU_DE = "Lora"

BO_GOC = 10        # bo góc thẻ
BO_GOC_NHO = 8     # nút, ô nhập


def nap_phong_chu() -> None:
    for tep in sorted((thu_muc_tai_nguyen() / "phong_chu").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(tep))


def phong(co: float = 14, dam: QFont.Weight = QFont.Weight.Medium, ho: str = PHONG_CHU,
          gian: float = 0.0) -> QFont:
    """Chữ thường mặc định đậm vừa (Medium): nét Regular quá mảnh trên màn hình Windows."""
    f = QFont(ho)
    f.setPixelSize(round(co))
    f.setWeight(dam)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if gian:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, gian)
    return f


def phong_tieu_de(co: float = 28) -> QFont:
    return phong(co, QFont.Weight.Medium, PHONG_TIEU_DE)


def phong_nhan(co: float = 12) -> QFont:
    """Nhãn nhỏ (tiêu đề nhóm, tên trường): đậm vừa, giãn nhẹ."""
    return phong(co, QFont.Weight.DemiBold, gian=0.3)


_BT = (thu_muc_tai_nguyen() / "bieu_tuong").as_posix()

QSS = f"""
* {{ outline: none; }}
QMainWindow, QDialog {{ background: {M.NEN}; }}
QWidget {{ color: {M.CHU}; }}
QLabel {{ background: transparent; }}
QToolTip {{
    background: {M.CHU}; color: {M.THE}; border: none; border-radius: 6px; padding: 5px 9px;
}}

/* ---------- nút ---------- */
QPushButton {{
    background: {M.THE}; color: {M.CHU};
    border: 1px solid {M.VIEN_DAM}; border-radius: {BO_GOC_NHO}px;
    padding: 8px 16px; font-weight: 600;
}}
QPushButton:hover {{ background: {M.CAM_NHAT_2}; border-color: {M.CAM_VIEN}; color: {M.CAM_DAM}; }}
QPushButton:pressed {{ background: {M.CAM_NHAT}; }}
QPushButton:disabled {{ color: {M.CHU_MO}; background: {M.NEN_PHU}; border-color: {M.VIEN}; }}
QPushButton[kieu="chinh"] {{ background: {M.CAM}; color: white; border: 1px solid {M.CAM}; }}
QPushButton[kieu="chinh"]:hover {{ background: {M.CAM_DAM}; border-color: {M.CAM_DAM}; color: white; }}
QPushButton[kieu="phu"] {{ background: {M.XANH_NHAT}; color: {M.XANH_DAM}; border: 1px solid {M.XANH_VUA}; }}
QPushButton[kieu="phu"]:hover {{ background: {M.XANH_VUA}; color: {M.XANH_DAM}; }}
QPushButton[kieu="chinh"]:disabled, QPushButton[kieu="phu"]:disabled {{
    color: {M.CHU_MO}; background: {M.NEN_PHU}; border-color: {M.VIEN};
}}
QPushButton[kieu="nhe"] {{ background: transparent; border: 1px solid transparent; color: {M.CHU_PHU}; }}
QPushButton[kieu="nhe"]:hover {{ background: {M.CAM_NHAT_2}; color: {M.CAM_DAM}; }}
QPushButton[kieu="nguy_hiem"] {{ background: {M.DO}; color: white; border: 1px solid {M.DO}; }}
QPushButton[kieu="nguy_hiem"]:hover {{ background: #A93B30; border-color: #A93B30; color: white; }}
/* nút chỉ có biểu tượng (sửa, xoá, đóng): nền trong, rê chuột nền cam rất nhạt; kiểu xoá rê chuột nền đỏ nhạt */
QPushButton[kieu="bieu_tuong"], QPushButton[kieu="bieu_tuong_xoa"] {{
    background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 0;
}}
QPushButton[kieu="bieu_tuong"]:hover {{ background: {M.CAM_NHAT_2}; border-color: {M.CAM_VIEN}; }}
QPushButton[kieu="bieu_tuong_xoa"]:hover {{ background: {M.DO_NHAT}; border-color: #EFC2BC; }}

/* nút lọc dạng thẻ (đang chọn: cam nhạt) */
QPushButton[kieu="the_loc"] {{ background: transparent; border: 1px solid transparent; color: {M.CHU_PHU}; padding: 7px 11px; }}
QPushButton[kieu="the_loc"]:hover {{ background: {M.CAM_NHAT_2}; color: {M.CAM_DAM}; }}
QPushButton[kieu="the_loc"]:checked {{ background: {M.CAM_NHAT}; color: {M.CAM_DAM}; border-color: {M.CAM_VIEN}; }}

/* ---------- ô nhập ---------- */
QLineEdit, QDateEdit, QTimeEdit, QSpinBox, QComboBox, QPlainTextEdit, QTextEdit {{
    background: {M.THE};
    border: 1px solid {M.VIEN_DAM}; border-radius: {BO_GOC_NHO}px;
    padding: 7px 10px; min-height: 20px;
    selection-background-color: {M.CAM_NHAT}; selection-color: {M.CHU};
}}
QLineEdit:hover, QDateEdit:hover, QTimeEdit:hover, QSpinBox:hover, QComboBox:hover,
QPlainTextEdit:hover, QTextEdit:hover {{ border-color: {M.CAM_VIEN}; }}
QLineEdit:focus, QDateEdit:focus, QTimeEdit:focus, QSpinBox:focus, QComboBox:focus,
QPlainTextEdit:focus, QTextEdit:focus {{ border: 1px solid {M.CAM}; }}
QLineEdit[loi="true"] {{ border: 1px solid {M.DO}; background: {M.DO_NHAT}; }}
QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 28px; }}
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url("{_BT}/chevron-down.svg"); width: 14px; height: 14px; margin-right: 8px;
}}
QComboBox QAbstractItemView {{
    background: {M.THE}; border: 1px solid {M.VIEN_DAM}; border-radius: {BO_GOC_NHO}px; padding: 4px;
    selection-background-color: {M.CAM_NHAT}; selection-color: {M.CAM_DAM};
}}
QSpinBox::up-button, QSpinBox::down-button, QTimeEdit::up-button, QTimeEdit::down-button {{
    width: 0; border: none;
}}

/* ---------- tích chọn: cam nhạt ---------- */
QCheckBox, QRadioButton {{ spacing: 8px; background: transparent; }}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px; height: 16px; border: 1px solid {M.VIEN_DAM}; background: {M.THE};
}}
QCheckBox::indicator {{ border-radius: 5px; }}
QRadioButton::indicator {{ border-radius: 9px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {M.CAM}; background: {M.CAM_NHAT_2}; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background: {M.CAM_NHAT}; border: 1px solid {M.CAM};
}}
QCheckBox::indicator:checked {{ image: url("{_BT}/check-cam.svg"); }}
QRadioButton::indicator:checked {{ image: url("{_BT}/cham-cam.svg"); }}

/* ---------- bảng / danh sách ----------
   Ghi rõ phông: Windows gán phông riêng của hệ thống cho bảng, danh sách, ô chọn xổ xuống. */
QAbstractItemView, QHeaderView, QHeaderView::section, QComboBox, QComboBox QAbstractItemView {{
    font-family: "{PHONG_CHU}"; font-size: 14px; font-weight: 500;
}}
QTableView, QTableWidget, QListView, QListWidget, QTreeView, QTreeWidget {{
    background: {M.THE}; border: 1px solid {M.VIEN}; border-radius: {BO_GOC}px;
    gridline-color: transparent; alternate-background-color: #FCFBF8;
    selection-background-color: {M.CAM_NHAT}; selection-color: {M.CHU};
}}
QTableView::item, QTableWidget::item {{ padding: 0 10px; border-bottom: 1px solid {M.NEN_PHU}; }}
QTableView::item:hover, QTableWidget::item:hover, QListView::item:hover, QTreeView::item:hover {{
    background: {M.CAM_NHAT_2};
}}
QTableView::item:selected, QTableWidget::item:selected, QListView::item:selected, QTreeView::item:selected {{
    background: {M.CAM_NHAT}; color: {M.CHU};
}}
QHeaderView {{ background: transparent; border: none; }}
QHeaderView::section {{
    background: {M.XANH_NHAT}; color: {M.XANH_DAM};
    font-weight: 700; border: none; border-bottom: 1px solid {M.XANH_VUA};
    padding: 9px 10px;
}}
QHeaderView::section:first {{ border-top-left-radius: {BO_GOC}px; }}
QHeaderView::section:last {{ border-top-right-radius: {BO_GOC}px; }}
QTableCornerButton::section {{ background: {M.XANH_NHAT}; border: none; }}

/* ---------- thanh cuộn mảnh ---------- */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {M.VIEN_DAM}; min-height: 32px; border-radius: 3px; }}
QScrollBar::handle:vertical:hover {{ background: {M.CAM_VIEN}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {M.VIEN_DAM}; min-width: 32px; border-radius: 3px; }}
QScrollBar::handle:horizontal:hover {{ background: {M.CAM_VIEN}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}

/* ---------- khung dựng sẵn ---------- */
QFrame#the {{ background: {M.THE}; border: 1px solid {M.VIEN}; border-radius: {BO_GOC}px; }}
QFrame#thanhBen {{ background: {M.XANH_NHAT}; border-right: 1px solid {M.XANH_VUA}; }}
QMessageBox {{ background: {M.THE}; }}
"""
