"""Báo cáo gọi điện theo kỳ: ``noi_dung.lap`` gộp số liệu từ sổ, ``xuat`` ghi ra file Word (.docx) hoặc Excel (.xlsx).

Đơn vị có biểu mẫu riêng thì sửa cách trình bày ở ``word.py`` / ``excel.py``, số liệu ở ``noi_dung.py`` giữ nguyên.
"""

from __future__ import annotations

from pathlib import Path

from quanlygoidien.bao_cao.mo_hinh import BaoCao, TheThuc

DINH_DANG = {"docx": "Word", "xlsx": "Excel"}


def xuat(bc: BaoCao, tt: TheThuc, duong_dan: Path | str) -> Path:
    """Ghi file theo đuôi của ``duong_dan``. Ghi xong mới đổi tên, nên lỗi giữa chừng không làm hỏng file cũ."""
    dich = Path(duong_dan)
    if dich.suffix.lower() == ".docx":
        from quanlygoidien.bao_cao.word import ghi
    elif dich.suffix.lower() == ".xlsx":
        from quanlygoidien.bao_cao.excel import ghi
    else:
        raise ValueError("Báo cáo chỉ xuất được ra file Word (.docx) hoặc Excel (.xlsx).")
    tam = dich.with_name(f"~{dich.stem}.tam{dich.suffix}")
    try:
        ghi(bc, tt, tam)
        tam.replace(dich)
    except PermissionError as loi:
        raise ValueError(f"Không ghi được {dich.name}. Nếu file này đang mở, hãy đóng lại rồi xuất lần nữa, "
                         "hoặc lưu với tên khác.") from loi
    finally:
        try:
            tam.unlink(missing_ok=True)
        except OSError:
            pass
    return dich
