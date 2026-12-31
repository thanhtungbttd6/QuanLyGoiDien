"""License key gắn với UUID của máy, kiểm tra được khi không có mạng. Lấy từ phần mềm NhanThucChinhTri.

Key là chữ ký Ed25519 (RFC 8032) trên UUID. Phần mềm chỉ mang khoá công khai nên kiểm tra được key nhưng không tạo được
key. Khoá bí mật nằm ở máy người cấp, xem ``cong_cu/cap_license.py``.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import re

_THONG_DIEP = "SoGoiDien license 1\n{}"      # khác phần mềm khác nên key không dùng chéo được
_UUID = re.compile(r"[0-9A-F]{8}(-[0-9A-F]{4}){3}-[0-9A-F]{12}")
DO_DAI_KEY = 103                             # số ký tự của key, không kể dấu gạch


def uuid_chuan(chu: str) -> str:
    """UUID viết hoa đúng mẫu, hoặc chuỗi rỗng nếu không phải UUID."""
    chu = chu.strip().strip("{}").upper()
    return chu if _UUID.fullmatch(chu) else ""


def thong_diep(uuid: str) -> bytes:
    return _THONG_DIEP.format(uuid_chuan(uuid)).encode()


def viet_key(chu_ky: bytes) -> str:
    """Chữ ký viết bằng chữ cái và số, chia nhóm 6 ký tự cho dễ đối chiếu."""
    chu = base64.b32encode(chu_ky).decode().rstrip("=")
    return "-".join(chu[i:i + 6] for i in range(0, len(chu), 6))


def doc_key(chu: str) -> bytes | None:
    """Đọc key người dùng dán vào, bỏ qua dấu gạch, dấu cách và xuống dòng."""
    chu = re.sub(r"[^A-Z2-7]", "", chu.upper())
    if len(chu) != DO_DAI_KEY:
        return None
    try:
        return base64.b32decode(chu + "=")
    except binascii.Error:
        return None


def hop_le(key: str, uuid: str, khoa_cong_khai: bytes) -> bool:
    chu_ky = doc_key(key)
    if chu_ky is None or not uuid_chuan(uuid) or len(khoa_cong_khai) != 32:
        return False
    return kiem_tra_chu_ky(khoa_cong_khai, thong_diep(uuid), chu_ky)


# ---------- Ed25519, viết theo mã tham khảo trong RFC 8032 ----------
P = 2**255 - 19
BAC = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, P - 2, P) % P
_CAN = pow(2, (P - 1) // 4, P)

Diem = tuple[int, int, int, int]             # toạ độ mở rộng (X, Y, Z, T)


def bam_so(du_lieu: bytes) -> int:
    return int.from_bytes(hashlib.sha512(du_lieu).digest(), "little") % BAC


def _cong(p: Diem, q: Diem) -> Diem:
    a = (p[1] - p[0]) * (q[1] - q[0]) % P
    b = (p[1] + p[0]) * (q[1] + q[0]) % P
    c = 2 * p[3] * q[3] * _D % P
    d = 2 * p[2] * q[2] % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return e * f % P, g * h % P, f * g % P, e * h % P


def nhan(so: int, diem: Diem) -> Diem:
    kq = (0, 1, 1, 0)
    while so:
        if so & 1:
            kq = _cong(kq, diem)
        diem = _cong(diem, diem)
        so >>= 1
    return kq


def _tim_x(y: int, dau: int) -> int | None:
    if y >= P:
        return None
    binh_phuong = (y * y - 1) * pow(_D * y * y + 1, P - 2, P) % P
    if binh_phuong == 0:
        return None if dau else 0
    x = pow(binh_phuong, (P + 3) // 8, P)
    if (x * x - binh_phuong) % P:
        x = x * _CAN % P
    if (x * x - binh_phuong) % P:
        return None
    return P - x if x & 1 != dau else x


_Y_GOC = 4 * pow(5, P - 2, P) % P
_X_GOC = _tim_x(_Y_GOC, 0)
DIEM_GOC: Diem = (_X_GOC, _Y_GOC, 1, _X_GOC * _Y_GOC % P)


def nen_diem(diem: Diem) -> bytes:
    nghich_dao = pow(diem[2], P - 2, P)
    x, y = diem[0] * nghich_dao % P, diem[1] * nghich_dao % P
    return (y | (x & 1) << 255).to_bytes(32, "little")


def _giai_nen(du_lieu: bytes) -> Diem | None:
    so = int.from_bytes(du_lieu, "little")
    y = so & ((1 << 255) - 1)
    x = _tim_x(y, so >> 255)
    return None if x is None else (x, y, 1, x * y % P)


def kiem_tra_chu_ky(khoa_cong_khai: bytes, noi_dung: bytes, chu_ky: bytes) -> bool:
    cong_khai, r = _giai_nen(khoa_cong_khai), _giai_nen(chu_ky[:32])
    s = int.from_bytes(chu_ky[32:], "little")
    if cong_khai is None or r is None or s >= BAC:
        return False
    k = bam_so(chu_ky[:32] + khoa_cong_khai + noi_dung)
    return nen_diem(nhan(s, DIEM_GOC)) == nen_diem(_cong(r, nhan(k, cong_khai)))
