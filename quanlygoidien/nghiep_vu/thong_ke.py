"""Đánh giá việc gọi điện của từng chiến sĩ – dòng nhắc dưới họ tên trong danh sách quân nhân.

Số liệu đầu vào lấy trong ``SO_NGAY_XET`` ngày gần nhất (mặc định 4 tuần). Ngưỡng mặc định ở đây, hai ngưỡng ngày sửa được
trong Cài đặt (``Kho.nguong_ngay``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from quanlygoidien.nghiep_vu.thoi_gian import dinh_dang_thoi_luong, so_ngay_tu

SO_NGAY_XET = 28
NGUONG_CHU_Y_NGAY = 10      # quá 10 ngày chưa gọi → chú ý (hổ phách)
NGUONG_CANH_BAO_NGAY = 21   # quá 21 ngày chưa gọi → cảnh báo (đỏ)
NGUONG_GOI_DAI_GIAY = 10 * 60  # bình quân mỗi cuộc quá 10 phút → nhắc gọi dài


@dataclass(frozen=True)
class DanhGiaGoi:
    muc: str          # chua_co | on | chu_y | canh_bao | can_bo
    chu: str          # dòng nhắc ngắn
    giai_thich: str   # chú giải khi rê chuột


CAN_BO = DanhGiaGoi("can_bo", "Cán bộ, không tính vào gọi điện", "Chỉ chiến sĩ được đưa vào buổi gọi và thống kê.")


def danh_gia_goi(so_cuoc_ky: int, tong_giay_ky: int, lan_goi_cuoi: str | None, hom_nay: date,
                 so_ngay_xet: int = SO_NGAY_XET, chu_y: int = NGUONG_CHU_Y_NGAY,
                 canh_bao: int = NGUONG_CANH_BAO_NGAY) -> DanhGiaGoi:
    """Gộp số cuộc, thời lượng bình quân và số ngày từ lần gọi cuối thành một dòng nhắc."""
    so_ngay = so_ngay_tu(lan_goi_cuoi, hom_nay)
    if so_ngay is None:
        return DanhGiaGoi("chua_co", "Chưa có cuộc gọi nào", "Chiến sĩ chưa được ghi cuộc gọi nào trong sổ.")
    tuan = so_ngay_xet / 7
    if so_cuoc_ky:
        binh_quan = tong_giay_ky / so_cuoc_ky
        phan_tb = f"TB {dinh_dang_thoi_luong(binh_quan)}/cuộc · {so_cuoc_ky / tuan:.1f} cuộc/tuần".replace(".", ",")
    else:
        binh_quan = 0
        phan_tb = f"không gọi trong {so_ngay_xet} ngày qua"
    giai_thich = (f"{so_cuoc_ky} cuộc trong {so_ngay_xet} ngày qua, tổng {dinh_dang_thoi_luong(tong_giay_ky)}. "
                  f"Lần gọi gần nhất cách đây {so_ngay} ngày.")
    if so_ngay > canh_bao:
        return DanhGiaGoi("canh_bao", f"{so_ngay} ngày chưa gọi · {phan_tb}", giai_thich)
    if so_ngay > chu_y:
        return DanhGiaGoi("chu_y", f"{so_ngay} ngày chưa gọi · {phan_tb}", giai_thich)
    if binh_quan > NGUONG_GOI_DAI_GIAY:
        return DanhGiaGoi("chu_y", f"Gọi dài · {phan_tb}", giai_thich)
    gan_nhat = "hôm nay" if so_ngay == 0 else f"{so_ngay} ngày trước"
    return DanhGiaGoi("on", f"{phan_tb} · gần nhất {gan_nhat}", giai_thich)
