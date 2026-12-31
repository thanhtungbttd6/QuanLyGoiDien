"""Chuẩn bị môi trường ``.venv`` rồi chạy phần mềm hoặc một công cụ. Các file .bat gọi qua đây.

    python quanlygoidien/cong_cu/chuan_bi.py [--dong-goi | --cap-license | --chi-cai-dat] [tham số khác]

Chỉ dùng thư viện chuẩn vì chạy trước khi cài gì. Thư viện chỉ tải lần đầu và khi danh sách thay đổi.
"""

import subprocess
import sys
import venv
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
VENV = GOC / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
DANH_SACH = GOC / "requirements-dong-goi.txt"
DA_CAI = VENV / "da-cai.txt"
CONG_CU = {"--dong-goi": "quanlygoidien.cong_cu.dong_goi", "--cap-license": "quanlygoidien.cong_cu.cap_license"}


def chuan_bi() -> None:
    if not PYTHON.exists():
        print("Đang tạo môi trường .venv…", flush=True)
        venv.create(VENV, with_pip=True)
    can = DANH_SACH.read_bytes() + (GOC / "requirements.txt").read_bytes()
    if DA_CAI.exists() and DA_CAI.read_bytes() == can:
        return
    print("Đang tải thư viện, chỉ làm lần đầu hoặc khi có thay đổi…", flush=True)
    subprocess.run([PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "-r", DANH_SACH], check=True)
    DA_CAI.write_bytes(can)


def main() -> int:
    try:
        chuan_bi()
    except subprocess.CalledProcessError:
        print("Chưa cài được thư viện. Hãy kiểm tra mạng rồi chạy lại.")
        return 1
    ts = sys.argv[1:]
    if "--chi-cai-dat" in ts:
        print("Đã sẵn sàng.")
        return 0
    mo_dun = "quanlygoidien"
    for co, ten in CONG_CU.items():
        if co in ts:
            ts.remove(co)
            mo_dun = ten
    return subprocess.run([PYTHON, "-m", mo_dun, *ts], cwd=GOC).returncode


if __name__ == "__main__":
    sys.exit(main())
