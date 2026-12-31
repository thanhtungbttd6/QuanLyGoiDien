# Sổ gọi điện – Phần mềm quản lý gọi điện thoại chiến sĩ cấp Đại đội

Ứng dụng máy tính **chạy offline trên một máy**, số hoá cuốn sổ ghi chép việc chiến sĩ gọi điện về nhà.
Đơn vị quản lý quân số, số điện thoại người thân, tổ chức **buổi gọi** trong giờ đọc báo, xem tin buổi tối,
ghi từng cuộc gọi với **đồng hồ đếm ngược / bấm giờ**, rồi **thống kê** ai chưa được gọi, ai gọi ít, gọi nhiều,
gọi cho ai, tổng thời gian gọi theo ngày, tuần, tháng.

> Phiên bản **1.0.0 – bước 8: dữ liệu mẫu / thật, license key, đóng gói .exe**. Còn lại: đăng nhập, theo [kế hoạch](docs/03-ke-hoach.md).

![Màn chào](docs/anh/00-chao.png)

![Điều hành buổi gọi: các máy bên trái, theo dõi ai đã / chưa được gọi bên phải](docs/anh/05-buoi-goi.png)

![Tổng kết một buổi gọi đã kết thúc](docs/anh/09-tong-ket.png)

![Chọn chiến sĩ, người thân, cách đếm giờ](docs/anh/06-chon-goi.png)

![Lịch sử cuộc gọi: ai cần quan tâm, chuyện gọi về nhà của từng chiến sĩ](docs/anh/08-lich-su.png)

![Thống kê: câu nhận định, ba con số, hai biểu đồ, chi tiết từng người](docs/anh/07-thong-ke.png)

![Xuất báo cáo Word / Excel cho buổi, tuần, tháng đang xem](docs/anh/10-xuat-bao-cao.png)

![Danh sách quân nhân: dưới họ tên là nhắc thời gian gọi bình quân](docs/anh/03-quan-nhan.png)

![Nhập Excel: xem trước, đánh dấu dòng lỗi trước khi nhập](docs/anh/04-nhap-excel.png)

## Chức năng (theo kế hoạch)

| Phân hệ | Nội dung | Bước |
|---|---|---|
| Tổng quan | Quân số, số cuộc và phút bình quân tuần này, số người chưa được gọi; buổi gọi gần đây; cần quan tâm | 6 ✅ |
| Buổi gọi | Tạo buổi gọi, tối đa 8 máy, ghi cuộc gọi với đồng hồ đếm ngược / bấm giờ, chia nhóm chưa gọi (cần gọi lại, ưu tiên, lần lượt) / đang gọi / đã gọi, gợi ý người tiếp theo; tổng kết buổi | 3, 6 ✅ |
| Lịch sử cuộc gọi | Ai cần quan tâm và vì sao; mọi cuộc gọi, ghi chú của từng chiến sĩ; tìm theo tên hoặc số điện thoại | 5 ✅ |
| Quân nhân | Hồ sơ chiến sĩ, danh bạ người thân, nhập từ Excel (tự nhận cột, xem trước, báo dòng lỗi) | 2 ✅ |
| Đơn vị | Đại đội, trung đội, tiểu đội, bộ phận (không cần tài khoản cho trung đội) | 2 ✅ |
| Thống kê | Một câu nhận định, số người đã gọi, phút bình quân theo buổi / tuần / tháng, so sánh đơn vị, từng người | 4, 6 ✅ |
| Báo cáo | File Word (thể thức văn bản hành chính) hoặc Excel cho buổi, tuần, tháng, từng đơn vị; kèm sổ ghi từng cuộc gọi | 7 ✅ |
| Cài đặt | Tên đơn vị, cán bộ ghi sổ, thời gian mặc định, ngưỡng cần quan tâm, âm thanh, sao lưu / khôi phục | 5 ✅ |

## Cài đặt và chạy (Windows, PowerShell, Python 3.11 trở lên)

```powershell
python -m venv .venv                          # 1. tạo môi trường ảo (một lần)
.\.venv\Scripts\Activate.ps1                  # 2. kích hoạt (mỗi lần mở terminal mới)
python -m pip install -r requirements.txt     # 3. cài thư viện

python -m quanlygoidien                       # chạy phần mềm
python -m quanlygoidien --du-lieu-mau         # mở sổ mẫu: 35 chiến sĩ tên giả, 5 buổi gọi trong 7 ngày gần nhất
python -m quanlygoidien --du-lieu-mau-moi     # tạo lại sổ mẫu từ đầu
python -m quanlygoidien --so-moi              # cất sổ thật đang dùng vào du-lieu/sao-luu rồi mở sổ thật trống
python -m pytest -q                           # chạy kiểm thử
python -m quanlygoidien.cong_cu.chup_giao_dien  # chụp ảnh mọi màn hình vào anh-giao-dien/
```

Nếu PowerShell chặn `Activate.ps1`: chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` một lần.
Trên Linux / macOS: `source .venv/bin/activate`.

Thay âm báo hết giờ bằng giọng đọc: chép đè `quanlygoidien/tai_nguyen/am_thanh/het_gio.wav`, hoặc thêm file riêng
từng máy `het_gio_may_1.wav` … `het_gio_may_8.wav` (định dạng WAV).

Chỉ hạ sĩ quan, binh sĩ được đưa vào danh sách gọi và mọi số liệu gọi; sĩ quan, quân nhân chuyên nghiệp vẫn có hồ sơ.

Âm thanh chỉ phát trên Windows; tắt / bật bằng nút loa ở góc dưới thanh bên.

Dữ liệu lưu ở thư mục `du-lieu/` tại gốc dự án (không đưa lên git). Đặt biến `QLGD_THU_MUC_DU_LIEU` để dùng thư mục khác.

## Dữ liệu thật và dữ liệu mẫu

Nút nhỏ cạnh nút loa ở cuối thanh bên chuyển qua lại giữa hai sổ tách riêng: **dữ liệu thật** của đơn vị (`so-goi-dien.db`) và **dữ liệu mẫu**
để trưng bày (`so-mau.db`, tên và số đều giả). Dữ liệu thật ban đầu trống
hoàn toàn, đơn vị tự nhập. Sổ mẫu tự dời ngày mỗi lần mở nên buổi gọi gần nhất luôn là tối qua.

## Gửi phần mềm cho khách (Windows)

1. Bấm đúp **`dong-goi.bat`**. Lần đầu cần mạng để tải thư viện. File gửi khách nằm trong thư mục `dong-goi/`:
   - máy có [Inno Setup](https://jrsoftware.org/isdl.php): bộ cài `CaiDat-SoGoiDien-<phiên bản>.exe`;
   - máy không có: một file `SoGoiDien-<phiên bản>.exe` chạy thẳng, không cần cài.
2. Khách mở phần mềm lần đầu, bấm **Sao chép** rồi gửi UUID của máy cho bạn.
3. Bạn bấm đúp **`cap-license.bat`**, dán UUID, bấm **Tạo key**, gửi key (hoặc file `license.key`) cho khách.

Mỗi key chỉ dùng cho một máy, kiểm tra không cần mạng. Khoá bí mật tự sinh ở lần chạy đầu, nằm trong
`%LOCALAPPDATA%\SoGoiDien-CapLicense` cùng sổ các key đã cấp. **Hãy chép thư mục này ra USB cất riêng, không gửi cho ai,
không đưa lên GitHub.** Mất khoá thì không cấp thêm được key cho các bản đã gửi; đóng gói ở máy khác thì chép thư mục này
sang trước. Trên máy khách, dữ liệu và key nằm ở `%LOCALAPPDATA%\SoGoiDien`: cài đè bản mới vẫn giữ nguyên.

## Cấu trúc thư mục

```
QuanLyGoiDien/
├── quanlygoidien/          mã nguồn (gói Python)
│   ├── nghiep_vu/          danh mục, thời gian, số điện thoại, quy tắc đơn vị / quân nhân, đọc Excel (thuần Python)
│   ├── du_lieu/            CSDL SQLite, kho truy vấn
│   ├── giao_dien/          giao diện PySide6: chủ đề, biểu tượng, thành phần, màn hình
│   ├── cong_cu/            công cụ phát triển
│   └── tai_nguyen/         phông chữ, biểu tượng, âm thanh nhúng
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
