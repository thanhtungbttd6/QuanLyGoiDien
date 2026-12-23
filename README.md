# Sổ gọi điện – Phần mềm quản lý gọi điện thoại chiến sĩ cấp Đại đội

Ứng dụng máy tính **chạy offline trên một máy**, số hoá cuốn sổ ghi chép việc chiến sĩ gọi điện về nhà.
Đơn vị quản lý quân số, số điện thoại người thân, tổ chức **buổi gọi** trong giờ đọc báo, xem tin buổi tối,
ghi từng cuộc gọi với **đồng hồ đếm ngược / bấm giờ**, rồi **thống kê** ai chưa được gọi, ai gọi ít, gọi nhiều,
gọi cho ai, tổng thời gian gọi theo ngày, tuần, tháng.

> Phiên bản **0.1.0 – bước 1: nền tảng**. Có khung giao diện, lược đồ dữ liệu, tài liệu; các phân hệ làm dần
> theo [kế hoạch](docs/03-ke-hoach.md).

![Tổng quan](docs/anh/01-tong-quan.png)

![Thành phần giao diện: nút, ô tích cam nhạt, chip, bảng](docs/anh/02-thanh-phan.png)

## Chức năng (theo kế hoạch)

| Phân hệ | Nội dung | Bước |
|---|---|---|
| Tổng quan | Số liệu tuần hiện tại: quân số, số cuộc gọi, thời gian gọi, số người chưa được gọi; buổi gọi gần đây; cần chú ý | 1 (khung) → 4 |
| Buổi gọi | Tạo buổi gọi, danh sách dự kiến, ghi cuộc gọi với đồng hồ đếm ngược / bấm giờ | 3 |
| Lịch sử cuộc gọi | Tra cứu theo ngày, đơn vị, chiến sĩ, người nghe | 4 |
| Quân nhân | Hồ sơ chiến sĩ, danh bạ người thân, nhập từ Excel | 2 |
| Đơn vị | Đại đội, trung đội, tiểu đội, bộ phận | 2 |
| Thống kê | Chưa gọi, gọi ít / nhiều, gọi cho ai nhiều, thời gian gọi theo ngày / tuần / tháng | 4 |
| Cài đặt | Tên đơn vị, ngưỡng thống kê, sao lưu, báo cáo Excel / Word, đăng nhập | 5 |

## Cài đặt và chạy (Windows, PowerShell, Python 3.11 trở lên)

```powershell
python -m venv .venv                          # 1. tạo môi trường ảo (một lần)
.\.venv\Scripts\Activate.ps1                  # 2. kích hoạt (mỗi lần mở terminal mới)
python -m pip install -r requirements.txt     # 3. cài thư viện

python -m quanlygoidien                       # chạy phần mềm
python -m pytest -q                           # chạy kiểm thử
python -m quanlygoidien.cong_cu.chup_giao_dien  # chụp ảnh mọi màn hình vào anh-giao-dien/
```

Nếu PowerShell chặn `Activate.ps1`: chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần.
Trên Linux / macOS: `source .venv/bin/activate`.

Dữ liệu lưu ở thư mục `du-lieu/` tại gốc dự án (không đưa lên git). Đặt biến `QLGD_THU_MUC_DU_LIEU` để dùng thư mục khác.

## Cấu trúc thư mục

```
QuanLyGoiDien/
├── quanlygoidien/          mã nguồn (gói Python)
│   ├── nghiep_vu/          danh mục, thời gian, số điện thoại, mật khẩu (thuần Python)
│   ├── du_lieu/            CSDL SQLite, kho truy vấn
│   ├── giao_dien/          giao diện PySide6: chủ đề, biểu tượng, thành phần, màn hình
│   ├── cong_cu/            công cụ phát triển
│   └── tai_nguyen/         phông chữ, biểu tượng nhúng
├── tests/                  kiểm thử pytest
├── docs/                   phân tích yêu cầu, kiến trúc, kế hoạch, ảnh giao diện
└── requirements.txt
```

## Tài liệu

- [01 – Phân tích yêu cầu](docs/01-phan-tich-yeu-cau.md)
- [02 – Kiến trúc và giao diện](docs/02-kien-truc-va-giao-dien.md)
- [03 – Kế hoạch](docs/03-ke-hoach.md)
- [CLAUDE.md](CLAUDE.md) – quy ước làm việc với mã nguồn

## Bảo mật dữ liệu

Phần mềm không kết nối mạng. Dữ liệu quân nhân và số điện thoại người thân chỉ nằm trên máy cài đặt;
không đưa file `du-lieu/` hay `*.db` lên git hoặc dịch vụ đám mây.

## Giấy phép tài nguyên

Phông chữ Plus Jakarta Sans và Lora: SIL Open Font License 1.1. Biểu tượng Lucide: ISC.
Văn bản giấy phép kèm trong `quanlygoidien/tai_nguyen/`.
