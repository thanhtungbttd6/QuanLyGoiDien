"""Kiểm tra bản quyền khi mở phần mềm: đọc UUID của máy, hỏi license key ở lần mở đầu tiên.

Chỉ bản đóng gói mới hỏi key; chạy từ mã nguồn thì không.
"""

from __future__ import annotations

import logging
import sys
import uuid

from quanlygoidien.cau_hinh import thu_muc_du_lieu
from quanlygoidien.nghiep_vu import ban_quyen

FILE_KEY = "license.key"
_RSMB = 0x52534D42
# Vài bo mạch chủ để UUID mặc định giống nhau trên mọi máy, không dùng được để phân biệt.
_DUNG_CHUNG = {"03000200-0400-0500-0006-000700080009", "12345678-1234-5678-90AB-CDDEEFAABBCC"}


def khoa_cong_khai() -> bytes:
    """Khoá công khai do ``cong_cu/dong_goi.py`` ghi vào trước khi đóng gói."""
    try:
        from quanlygoidien.khoa_cong_khai import KHOA_CONG_KHAI
    except ImportError:
        return b""
    return bytes.fromhex(KHOA_CONG_KHAI)


def duoc_phep_chay() -> bool:
    """True nếu máy đã kích hoạt; chưa thì mở màn hình nhập key."""
    ma_may, khoa, file = uuid_may(), khoa_cong_khai(), thu_muc_du_lieu() / FILE_KEY

    def dung(key: str) -> bool:
        return ban_quyen.hop_le(key, ma_may, khoa)

    try:
        if dung(file.read_text(encoding="utf-8")):
            return True
    except (OSError, UnicodeDecodeError):
        pass
    from quanlygoidien.giao_dien.man_hinh.nhap_license import CuaSoKichHoat
    return CuaSoKichHoat(ma_may, dung, lambda key: file.write_text(key, encoding="utf-8")).chay()


# ---------- UUID của máy ----------
def uuid_may() -> str:
    """UUID của bo mạch chủ, cùng giá trị với Win32_ComputerSystemProduct trong PowerShell.
    Bo mạch không ghi UUID riêng thì dùng mã cài đặt Windows. Chuỗi rỗng nếu không đọc được."""
    if sys.platform != "win32":
        return ""
    try:
        return _uuid_smbios(_doc_smbios()) or _ma_windows()
    except OSError:
        logging.exception("Không đọc được UUID của máy")
        return ""


def _doc_smbios() -> bytes:
    import ctypes

    kernel = ctypes.windll.kernel32
    co = kernel.GetSystemFirmwareTable(_RSMB, 0, None, 0)
    vung = ctypes.create_string_buffer(co)
    kernel.GetSystemFirmwareTable(_RSMB, 0, vung, co)
    return vung.raw


def _uuid_smbios(tho: bytes) -> str:
    """Tìm khối "System Information" (loại 1) trong bảng SMBIOS."""
    bang = tho[8:]              # 8 byte đầu là phần mô tả của Windows
    dau = 0
    while dau + 4 <= len(bang):
        loai, dai = bang[dau], bang[dau + 1]
        if dai < 4 or loai == 127:
            break
        if loai == 1 and dai >= 24:
            du_lieu = bang[dau + 8:dau + 24]
            gia_tri = str(uuid.UUID(bytes_le=du_lieu)).upper()
            rieng = du_lieu.strip(b"\x00") and du_lieu.strip(b"\xff") and gia_tri not in _DUNG_CHUNG
            return gia_tri if rieng else ""
        cuoi = bang.find(b"\x00\x00", dau + dai)     # hết phần chữ của khối
        if cuoi < 0:
            break
        dau = cuoi + 2
    return ""


def _ma_windows() -> str:
    import winreg

    quyen = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, quyen) as khoa:
        return ban_quyen.uuid_chuan(winreg.QueryValueEx(khoa, "MachineGuid")[0])
