"""Sao lưu và khôi phục: một file .db duy nhất, dùng cơ chế backup của SQLite (an toàn cả khi sổ đang mở)."""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

from quanlygoidien.cau_hinh import thu_muc_sao_luu
from quanlygoidien.du_lieu import csdl

_BANG_CAN = {"thong_tin", "don_vi", "quan_nhan", "nguoi_than", "buoi_goi", "cuoc_goi"}


def ten_goi_y(luc: datetime | None = None) -> str:
    return f"so-goi-dien-{luc or datetime.now():%Y-%m-%d-%H%M}.db"


def sao_luu(kho, duong_dan: Path | str) -> Path:
    """Ghi toàn bộ sổ ra một file. Ghi xong mới đổi tên, nên lỗi giữa chừng không để lại bản hỏng."""
    dich = Path(duong_dan)
    if dich.resolve() == Path(kho.duong_dan).resolve():
        raise ValueError("Hãy chọn file khác, đây là sổ đang dùng.")
    tam = dich.with_name(dich.name + ".tam")
    tam.unlink(missing_ok=True)
    kn = sqlite3.connect(str(tam))
    try:
        kho._kn.backup(kn)
        kn.execute("PRAGMA journal_mode = DELETE")      # gói gọn trong một file
    finally:
        kn.close()
    tam.replace(dich)
    kho.dat_thong_tin("sao_luu_luc", datetime.now().isoformat(timespec="seconds"))
    return dich


def _kiem_tra(kn: sqlite3.Connection) -> dict:
    """Đúng là file sổ gọi điện, không hỏng, không phải của phiên bản mới hơn. Trả tóm tắt để cán bộ xác nhận."""
    try:
        bang = {d[0] for d in kn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        tot = kn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    except sqlite3.DatabaseError:
        raise ValueError("File này không phải bản sao lưu của Sổ gọi điện.") from None
    if not _BANG_CAN <= bang:
        raise ValueError("File này không phải bản sao lưu của Sổ gọi điện.")
    if not tot:
        raise ValueError("Bản sao lưu bị hỏng, không dùng được.")
    pb = kn.execute("SELECT gia_tri FROM thong_tin WHERE khoa = 'phien_ban_luoc_do'").fetchone()
    if pb and int(pb[0]) > csdl.PHIEN_BAN_LUOC_DO:
        raise ValueError("Bản sao lưu tạo từ phiên bản phần mềm mới hơn. Hãy cập nhật phần mềm trước.")
    mot = lambda sql: kn.execute(sql).fetchone()[0]  # noqa: E731
    return {"quan_nhan": mot("SELECT COUNT(*) FROM quan_nhan"), "cuoc_goi": mot("SELECT COUNT(*) FROM cuoc_goi"),
            "den": mot("SELECT MAX(bat_dau_luc) FROM cuoc_goi")}


def _mo_ban_sao(duong_dan: Path | str, thu_muc: str) -> sqlite3.Connection:
    """Mở một bản chép tạm, không đụng vào file người dùng chọn (có thể ở USB chỉ đọc)."""
    ban = Path(thu_muc) / "ban-sao.db"
    shutil.copyfile(duong_dan, ban)
    return sqlite3.connect(str(ban))


def xem_ban_sao(duong_dan: Path | str) -> dict:
    with tempfile.TemporaryDirectory() as tm:
        kn = _mo_ban_sao(duong_dan, tm)
        try:
            return _kiem_tra(kn)
        finally:
            kn.close()


def khoi_phuc(kho, duong_dan: Path | str) -> Path:
    """Thay toàn bộ sổ đang dùng bằng bản sao lưu. Trả đường dẫn bản lưu sổ cũ (tự tạo trước khi thay)."""
    if kho.buoi_dang_dien_ra():
        raise ValueError("Đang có buổi gọi diễn ra. Hãy kết thúc buổi trước khi khôi phục.")
    with tempfile.TemporaryDirectory() as tm:
        kn = _mo_ban_sao(duong_dan, tm)
        try:
            _kiem_tra(kn)
            cu = sao_luu(kho, thu_muc_sao_luu() / f"truoc-khi-khoi-phuc-{datetime.now():%Y-%m-%d-%H%M%S}.db")
            kn.backup(kho._kn)
        finally:
            kn.close()
    csdl.chuan_bi(kho._kn)
    kho.nap_cai_dat()
    return cu


def cat_so_cu(duong_dan: Path) -> Path | None:
    """Cất sổ đang dùng vào thư mục sao lưu để bắt đầu sổ trống. Gọi khi sổ chưa mở. Trả nơi cất, None nếu chưa có sổ."""
    if not duong_dan.exists():
        return None
    from quanlygoidien.du_lieu.kho import Kho
    kho = Kho(duong_dan)
    try:
        cu = sao_luu(kho, thu_muc_sao_luu() / f"so-cu-{datetime.now():%Y-%m-%d-%H%M%S}.db")
    finally:
        kho.dong()
    for duoi in ("", "-wal", "-shm"):
        duong_dan.with_name(duong_dan.name + duoi).unlink(missing_ok=True)
    return cu
