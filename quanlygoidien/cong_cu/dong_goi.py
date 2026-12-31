"""Đóng gói bản gửi khách thành MỘT file .exe. Chạy trên Windows: bấm đúp dong-goi.bat.

Máy có Inno Setup: ra bộ cài ``dong-goi/CaiDat-SoGoiDien-<phiên bản>.exe`` (có lối tắt màn hình, gỡ cài đặt).
Không có (hoặc thêm ``--mot-file``): ra ``dong-goi/SoGoiDien-<phiên bản>.exe``, chép sang máy khách là chạy.
Bản nào cũng hỏi license key ở lần mở đầu và để dữ liệu ở %LOCALAPPDATA%\\SoGoiDien.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from quanlygoidien import __version__
from quanlygoidien.cau_hinh import FILE_SO, MA_PHAN_MEM
from quanlygoidien.cong_cu import cap_license
from quanlygoidien.kich_hoat import FILE_KEY, uuid_may

GOC = Path(__file__).resolve().parents[2]
RA = GOC / "dong-goi"
TAM = RA / "tam"


def tim_inno() -> Path | None:
    """Trình tạo bộ cài Inno Setup, cài cho mọi người dùng hoặc riêng người dùng này."""
    cho = [os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")]
    if os.environ.get("LOCALAPPDATA"):
        cho.append(str(Path(os.environ["LOCALAPPDATA"]) / "Programs"))
    return max((f for c in cho if c for f in Path(c).glob("Inno Setup */ISCC.exe")), default=None)


def ve_bieu_tuong(file: Path) -> None:
    """Ô cam bo góc có hình điện thoại, như biểu trưng trong phần mềm."""
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter

    from quanlygoidien.giao_dien import bieu_tuong
    from quanlygoidien.giao_dien.chu_de import M
    from quanlygoidien.ung_dung import tao_app
    tao_app([sys.argv[0]])
    anh = QImage(256, 256, QImage.Format.Format_ARGB32)
    anh.fill(Qt.GlobalColor.transparent)
    p = QPainter(anh)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(M.CAM))
    p.drawRoundedRect(QRectF(8, 8, 240, 240), 64, 64)
    p.drawPixmap(60, 60, bieu_tuong.anh("phone-call", "#FFFFFF", 136, ti_le=1))
    p.end()
    if not anh.save(str(file), "ICO"):
        raise SystemExit("Không tạo được biểu tượng .ico.")


def tham_so_pyinstaller(mot_file: bool) -> list[str]:
    goi = GOC / "quanlygoidien"
    return [
        str(goi / "__main__.py"), "--name", MA_PHAN_MEM, "--windowed", "--noconfirm", "--clean", "--log-level", "WARN",
        "--onefile" if mot_file else "--onedir", "--paths", str(GOC), "--icon", str(TAM / "bieu-tuong.ico"),
        "--add-data", f"{goi / 'tai_nguyen'}{os.pathsep}quanlygoidien/tai_nguyen",
        "--collect-data", "docx",                                   # mẫu trống của python-docx
        "--collect-submodules", "quanlygoidien",
        "--exclude-module", "quanlygoidien.cong_cu",                # công cụ cấp key không bao giờ gửi cho khách
        "--exclude-module", "pytest", "--exclude-module", "tkinter",
        "--distpath", str(TAM / "dist"), "--workpath", str(TAM / "build"), "--specpath", str(TAM),
    ]


def chay_thu(exe: Path, bi_mat: bytes) -> None:
    """Mở thử bản đóng gói (ẩn, tự đóng): chưa có key thì không được mở sổ, có key thì mở được cả sổ mẫu."""
    for co_key in (False, True):
        with tempfile.TemporaryDirectory(prefix="so-goi-dien-", ignore_cleanup_errors=True) as tm:
            moi_truong = {**os.environ, "QLGD_THU_MUC_DU_LIEU": tm, "QT_QPA_PLATFORM": "offscreen",
                          "QLGD_TAT_AM_THANH": "1", "QLGD_TU_THOAT_SAU_MS": "3000"}
            if co_key:
                (Path(tm) / FILE_KEY).write_text(cap_license.tao_key(bi_mat, uuid_may()), encoding="utf-8")
            p = subprocess.Popen([exe, "--du-lieu-mau"], env=moi_truong)
            try:
                ma = p.wait(90 if co_key else 25)
            except subprocess.TimeoutExpired:
                ma = None                                           # đang đứng ở màn hình nhập key
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
                p.wait()
            loi = Path(tm) / "loi.log"
            vet = loi.read_text(encoding="utf-8") if loi.exists() else ""
            mo_duoc = (Path(tm) / FILE_SO["mau"]).exists()
            if vet or mo_duoc != co_key or ma != (0 if co_key else None):
                raise SystemExit(f"Chạy thử bản đóng gói thất bại ({'có' if co_key else 'chưa có'} key, mã {ma}).\n{vet}")
    print("Chạy thử: chưa có key thì không mở, có key thì mở được.", flush=True)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.platform != "win32":
        print("Cần chạy trên Windows: PyInstaller chỉ đóng gói cho hệ điều hành đang chạy.")
        return 1
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if not uuid_may():
        print("Không đọc được UUID của máy này nên không chạy thử được bản đóng gói.")
        return 1
    inno = None if "--mot-file" in sys.argv else tim_inno()
    thu_muc = cap_license.thu_muc_khoa()
    print(f"1/4 Khoá license. Khoá bí mật nằm ở: {thu_muc}", flush=True)
    bi_mat = cap_license.nap_khoa(thu_muc)
    cap_license.ghi_khoa_cong_khai(bi_mat)
    shutil.rmtree(TAM, ignore_errors=True)
    TAM.mkdir(parents=True)
    ve_bieu_tuong(TAM / "bieu-tuong.ico")
    print("2/4 Đóng gói phần mềm, mất vài phút…", flush=True)
    subprocess.run([sys.executable, "-m", "PyInstaller", *tham_so_pyinstaller(inno is None)], cwd=GOC, check=True)
    exe = TAM / "dist" / f"{MA_PHAN_MEM}.exe" if inno is None else TAM / "dist" / MA_PHAN_MEM / f"{MA_PHAN_MEM}.exe"
    print("3/4 Chạy thử…", flush=True)
    chay_thu(exe, bi_mat)
    if inno:
        print("4/4 Tạo bộ cài…", flush=True)
        subprocess.run([inno, "/Q", f"/DPhienBan={__version__}", GOC / "cai-dat" / "bo-cai.iss"], check=True)
        kq = RA / f"CaiDat-{MA_PHAN_MEM}-{__version__}.exe"
    else:
        print("4/4 Không dùng Inno Setup nên tạo một file .exe chạy thẳng, không cần cài.", flush=True)
        kq = RA / f"{MA_PHAN_MEM}-{__version__}.exe"
        shutil.copyfile(exe, kq)
    shutil.rmtree(TAM, ignore_errors=True)
    print(f"\nXong. Gửi khách file này ({kq.stat().st_size / 1_048_576:.0f} MB):\n{kq}")
    print("Khách mở lần đầu sẽ gửi lại UUID của máy. Bấm đúp cap-license.bat để tạo key cho UUID đó.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
