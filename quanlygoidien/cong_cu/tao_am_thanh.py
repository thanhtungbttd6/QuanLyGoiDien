"""Tạo các file âm thanh hiệu ứng (WAV) trong ``tai_nguyen/am_thanh`` bằng tổng hợp sóng – không dùng mẫu của ai,
không cần thư viện ngoài. Chạy lại khi muốn chỉnh âm sắc:

    python -m quanlygoidien.cong_cu.tao_am_thanh
"""

from __future__ import annotations

import math
import struct
import wave

from quanlygoidien.cau_hinh import thu_muc_tai_nguyen

TAN_SO_MAU = 22050


def _not(ten: str) -> float:
    """``"C5"`` → Hz."""
    bac = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
    so = bac[ten[0]] + (1 if "#" in ten else 0) + 12 * (int(ten[-1]) - 4)
    return 440.0 * 2 ** (so / 12)


def _tieng(tan_so: float, dai: float, to: float = 1.0) -> list[float]:
    """Tiếng gõ mềm kiểu đàn gỗ: sóng sin + hoạ âm bậc 2, bậc 4 tắt nhanh, đầu vào 6 ms tránh tiếng tách."""
    n = int(TAN_SO_MAU * dai)
    mau = []
    for i in range(n):
        t = i / TAN_SO_MAU
        bao = min(1.0, t / 0.006) * math.exp(-t * 7.5)
        s = (math.sin(2 * math.pi * tan_so * t)
             + 0.35 * math.exp(-t * 18) * math.sin(2 * math.pi * tan_so * 2 * t)
             + 0.12 * math.exp(-t * 30) * math.sin(2 * math.pi * tan_so * 4 * t))
        mau.append(to * bao * s / 1.47)
    return mau


def _ghep(cac_not: list[tuple[str, float, float]], dai_tong: float) -> list[float]:
    """(nốt, thời điểm bắt đầu giây, độ to) chồng lên nhau."""
    kq = [0.0] * int(TAN_SO_MAU * dai_tong)
    for ten, bat_dau, to in cac_not:
        dau = int(bat_dau * TAN_SO_MAU)
        for i, v in enumerate(_tieng(_not(ten), dai_tong - bat_dau, to)):
            if dau + i < len(kq):
                kq[dau + i] += v
    return kq


AM_THANH = {
    "chao": ([("C5", 0.0, 0.8), ("E5", 0.11, 0.75), ("G5", 0.22, 0.7), ("C6", 0.34, 0.65)], 1.3),
    "thanh_cong": ([("E5", 0.0, 0.8), ("A5", 0.09, 0.8)], 0.7),
    "thong_tin": ([("G5", 0.0, 0.7)], 0.5),
    "canh_bao": ([("A4", 0.0, 0.85), ("F4", 0.13, 0.85)], 0.8),
    "loi": ([("D4", 0.0, 0.9), ("D4", 0.16, 0.9)], 0.8),
    "xoa": ([("G5", 0.0, 0.7), ("D5", 0.08, 0.7)], 0.6),
    "mo": ([("C6", 0.0, 0.35)], 0.18),
    "sap_het": ([("E5", 0.0, 0.7), ("E5", 0.2, 0.7)], 0.7),
    # hết giờ cuộc gọi: ba hồi chuông, mỗi hồi ba tiếng
    "het_gio": ([(n, hoi * 0.75 + i * 0.13, 0.9) for hoi in range(3) for i, n in enumerate(("A5", "C6", "A5"))], 2.6),
}


def ghi(ten: str, mau: list[float], am_luong: float = 0.4) -> None:
    dinh = max(1e-9, max(abs(v) for v in mau))
    duong_dan = thu_muc_tai_nguyen() / "am_thanh" / f"{ten}.wav"
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(duong_dan), "wb") as tep:
        tep.setnchannels(1)
        tep.setsampwidth(2)
        tep.setframerate(TAN_SO_MAU)
        tep.writeframes(b"".join(struct.pack("<h", int(32767 * am_luong * v / dinh)) for v in mau))


def main() -> None:
    for ten, (cac_not, dai) in AM_THANH.items():
        ghi(ten, _ghep(cac_not, dai), {"mo": 0.22, "het_gio": 0.75}.get(ten, 0.4))
    print("Đã tạo:", ", ".join(AM_THANH))


if __name__ == "__main__":
    main()
