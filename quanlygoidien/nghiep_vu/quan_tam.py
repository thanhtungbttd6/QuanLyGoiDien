"""Dấu hiệu cần quan tâm của một chiến sĩ, rút ra từ sổ gọi điện. Thuần Python.

Ít dấu hiệu, mỗi dấu hiệu là một câu cán bộ đọc hiểu ngay:
  * chưa gọi về nhà lần nào, hoặc lâu chưa gọi (hai ngưỡng ngày trong Cài đặt);
  * gọi thưa hẳn đi so với chính mình trước đó;
  * gia đình không nghe máy nhiều lần liền;
  * cán bộ có ghi chú ở cuộc gọi gần đây.
Đây là gợi ý để cán bộ gặp gỡ, nắm tình hình, không phải kết luận về tư tưởng.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from quanlygoidien.nghiep_vu.thong_ke import NGUONG_CANH_BAO_NGAY, NGUONG_CHU_Y_NGAY

NGAY_GAN, NGAY_TRUOC = 14, 28       # so 2 tuần gần đây với 4 tuần trước đó
SO_NGAY_CAN = NGAY_GAN + NGAY_TRUOC
SO_LAN_KHONG_NGHE = 2
THU_TU_MUC = {"canh_bao": 0, "chu_y": 1, "on": 2}


@dataclass(frozen=True)
class LanGoi:
    ngay: date
    da_goi: bool
    ghi_chu: str = ""


@dataclass(frozen=True)
class DauHieu:
    muc: str        # canh_bao | chu_y
    chu: str

    @property
    def ngan(self) -> str:
        """Bản ngắn cho dòng danh sách."""
        return self.chu.split(":")[0] if self.chu.startswith("Gọi thưa") else self.chu


def dau_hieu(lan: list[LanGoi], so_ngay_chua_goi: int | None, ngay_co_buoi: set[date], tuoi_so: int, hom_nay: date,
             chu_y: int = NGUONG_CHU_Y_NGAY, canh_bao: int = NGUONG_CANH_BAO_NGAY) -> list[DauHieu]:
    """``lan``: các lần gọi (kể cả không nghe máy) trong ``SO_NGAY_CAN`` ngày, mới nhất trước.
    ``ngay_co_buoi``: các ngày đơn vị có tổ chức gọi. ``tuoi_so``: sổ đã dùng bao nhiêu ngày (sổ mới dùng thì chưa ai
    bị coi là lâu chưa gọi)."""
    ds: list[DauHieu] = []
    lau = False
    if so_ngay_chua_goi is None:
        if tuoi_so > chu_y:
            lau = True
            ds.append(DauHieu("canh_bao", "Chưa gọi về nhà lần nào"))
    elif so_ngay_chua_goi > chu_y:
        lau = True
        ds.append(DauHieu("canh_bao" if so_ngay_chua_goi > canh_bao else "chu_y", f"{so_ngay_chua_goi} ngày chưa gọi"))

    khong_nghe = 0
    for x in lan:
        if x.da_goi:
            break
        khong_nghe += 1
    if khong_nghe >= SO_LAN_KHONG_NGHE:
        ds.append(DauHieu("chu_y", f"{khong_nghe} lần gần nhất gia đình không nghe máy"))

    if not lau:
        gan = lambda n: (hom_nay - n).days < NGAY_GAN  # noqa: E731
        trong = lambda n: (hom_nay - n).days < SO_NGAY_CAN  # noqa: E731
        so_gan = sum(1 for x in lan if x.da_goi and gan(x.ngay))
        so_truoc = sum(1 for x in lan if x.da_goi and trong(x.ngay) and not gan(x.ngay))
        buoi_gan = sum(1 for n in ngay_co_buoi if gan(n))
        buoi_truoc = sum(1 for n in ngay_co_buoi if trong(n) and not gan(n))
        # so theo số ngày đơn vị có tổ chức, để tuần ít buổi không làm cả đơn vị bị nhắc
        if so_truoc >= 6 and buoi_gan >= 2 and so_gan / buoi_gan <= 0.4 * so_truoc / buoi_truoc:
            ds.append(DauHieu("chu_y", f"Gọi thưa hẳn: 2 tuần qua {so_gan} cuộc, 4 tuần trước đó {so_truoc} cuộc"))

    ghi = next((x for x in lan if x.ghi_chu and (hom_nay - x.ngay).days < NGAY_GAN), None)
    if ghi:
        ds.append(DauHieu("chu_y", f"Ghi chú {ghi.ngay:%d/%m}: {ghi.ghi_chu}"))
    return ds


def muc_chung(ds: list[DauHieu]) -> str:
    return min((d.muc for d in ds), key=THU_TU_MUC.get, default="on")
