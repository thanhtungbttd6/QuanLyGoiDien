# 03. Kế hoạch thực hiện

Mỗi bước là một pull request chạy được ngay. Đánh dấu ✅ khi xong.

| Bước | Nội dung | Trạng thái |
|---|---|---|
| 1 | **Nền tảng**: README, CLAUDE.md, tài liệu; lược đồ CSDL; hệ thiết kế "Ngà & Cam", phông chữ, biểu tượng; cửa sổ chính với 7 phân hệ; màn Tổng quan khung; kiểm thử, công cụ chụp giao diện | ✅ |
| 2 | **Đơn vị & quân nhân**: màn chào; cây đơn vị; danh sách quân nhân (STT, Họ tên + nhắc thời gian gọi bình quân, CB, CV, ĐV, sửa / xoá bằng biểu tượng); hồ sơ + danh bạ người thân; nhập Excel thông minh; hộp thoại, thông báo, hiệu ứng, âm thanh; dữ liệu mẫu tên giả (`--du-lieu-mau`) | ✅ |
| 3 | **Buổi gọi**: tạo buổi (tên, thời gian toàn buổi), tối đa 8 máy, chọn chiến sĩ và người thân (thêm mới tại chỗ), đếm ngược / bấm giờ có báo hết giờ, bảng theo dõi so buổi trước và tuần | ✅ |
| 4 | **Thống kê**: theo buổi / tuần / tháng / toàn bộ, theo đơn vị; biểu đồ; bảng chưa gọi, gọi ít, gọi nhiều | ✅ |
| 5 | **Lịch sử cuộc gọi** (theo chiến sĩ, cần quan tâm), **Cài đặt**, sao lưu / khôi phục; chỉ tính chiến sĩ; thẻ báo buổi đang diễn ra | ✅ |
| 6 | **Tinh gọn, siết logic**: chia nhóm người gọi, gợi ý người tiếp theo, tổng kết buổi, thống kê ít biểu đồ, dữ liệu mẫu 35 chiến sĩ | ✅ |
| 7 | **Xuất báo cáo** Word / Excel theo buổi, tuần, tháng, toàn bộ và theo đơn vị | ✅ |
| 8 | **Dữ liệu mẫu / thật, license key, đóng gói .exe** (`dong-goi.bat`, `cap-license.bat`) | ✅ |
| 9 | **Đăng nhập** | ⬜ |

## Tận dụng từ dự án cũ

| Nguồn | Phần | Dùng ở bước |
|---|---|---|
| CheDoNgayTuan | Khung gói Python, `cau_hinh.py`, `csdl.py` nâng cấp lược đồ, `bao_mat.py`, pytest offscreen, `chup_giao_dien` | 1 (đã dùng) |
| CheDoNgayTuan | `bao_cao/` (mô hình văn bản hành chính → Excel / Word), `cong_cu/dong_goi_demo.py`, workflow đóng gói | 7, 8 |
| VisitMilitary | Mô hình tổ chức đại đội / trung đội / tiểu đội hoả lực, quy tắc quản lý chiến sĩ, biểu mẫu Excel nhập danh sách | 2 |
| VisitMilitary | Vòng đời đợt thăm → buổi gọi, đăng ký dự kiến → danh sách dự kiến, tổng hợp theo đơn vị | 3, 4 |

## Bước 2 – đã làm

- **Màn chào** (`man_hinh/chao.py`): nền loang động, nút "Bắt đầu" (Enter / Space), bấm logo để quay lại.
- **Đơn vị** (`du_lieu/kho_don_vi.py`, `nghiep_vu/don_vi.py`): đại đội gốc tự tạo; trung đội → tiểu đội, tiểu đội /
  bộ phận trực thuộc; gợi ý tên, ký hiệu kế tiếp; không xoá khi còn đơn vị con hoặc quân nhân; không cần tài khoản.
- **Quân nhân** (`du_lieu/kho_quan_nhan.py`, `nghiep_vu/quan_nhan.py`): hồ sơ, danh bạ (một liên hệ chính, giữ id
  cũ khi sửa); không xoá người đã có cuộc gọi. Dưới họ tên: đánh giá 28 ngày gần nhất (`nghiep_vu/thong_ke.py`,
  ngưỡng chú ý > 10 ngày, cảnh báo > 21 ngày, gọi dài > 10 phút / cuộc).
- **Nhập Excel** (`nghiep_vu/nhap_lieu.py`, `du_lieu/excel.py`): tìm dòng tiêu đề trong 15 dòng đầu mọi trang, nhận
  tên cột biến thể ("TT", "CB", "SĐT mẹ"…), tự thêm số 0 bị mất, tách nhiều số trong một ô, khớp đơn vị theo ký
  hiệu / tên, chặn công thức, báo trùng trong file và trùng hồ sơ cũ; xem trước rồi nhập "tất cả hoặc không".
- **Sinh động**: `hop_thoai.py` (hộp thoại nổi, lớp mờ), `hieu_ung.py` (thông báo trượt, hiện dần, đếm số),
  `am_thanh.py` + `tai_nguyen/am_thanh/*.wav` (tự tổng hợp bằng `cong_cu/tao_am_thanh.py`).
- Tổng quan: buổi gọi gần đây và danh sách cần chú ý lấy từ dữ liệu thật.

## Bước 3 – đã làm

- **Buổi gọi** (`man_hinh/buoi_goi.py`, `du_lieu/kho_buoi_goi.py`, `nghiep_vu/buoi_goi.py`): mỗi lúc một buổi đang diễn
  ra; kết thúc rồi vẫn mở lại được; chỉ xoá buổi chưa có cuộc gọi.
- **Điều hành** (`man_hinh/dieu_hanh.py`, `may_goi.py`, `hop_thoai_goi.py`): thẻ Máy 1–8 đổi màu theo đồng hồ (đang gọi,
  còn 30 giây, hết giờ). Cuộc gọi ghi vào sổ ngay lúc bắt đầu (`ket_qua = 'dang_goi'`), đồng hồ tính từ giờ bắt đầu nên
  tắt phần mềm không mất; cuộc treo quá 3 giờ tự đóng theo thời gian cho phép.
- **Theo dõi**: chưa gọi (lâu nhất trước), đã gọi, gọi nhiều trong tuần (từ 2 cuộc và gấp rưỡi bình quân), sổ buổi này.
- **Buổi trước** = buổi đã kết thúc gần nhất có ít nhất một cuộc gọi. Tổng quan thêm thẻ "Chưa được gọi buổi trước".
- Lược đồ 2: thêm `buoi_goi.so_may`, `cuoc_goi.may` (tự nâng cấp dữ liệu cũ).
- Chưa làm: danh sách dự kiến (`buoi_goi_du_kien`), cuộc gọi ngoài buổi, giọng đọc báo hết giờ.

## Bước 4 – thống kê, đã làm

- `nghiep_vu/thong_ke_ky.py` (thuần Python) gộp số liệu; `du_lieu/kho_thong_ke.py` chỉ lấy cuộc gọi; màn
  `man_hinh/thong_ke.py`; biểu đồ tự vẽ `giao_dien/bieu_do.py` (không thêm thư viện).
- Một hàng bộ lọc (kỳ, số đo biểu đồ, đơn vị) áp dụng cho cả trang. Bấm cột buổi / tuần hay dòng đơn vị để xem riêng.
- Tỷ lệ được gọi tính trên quân số đang công tác hiện nay. Đơn vị của cuộc gọi cũ là đơn vị hiện tại của chiến sĩ.
- Gọi nhiều: từ 2 cuộc và gấp rưỡi bình quân của kỳ. Gọi ít: có gọi, không quá nửa bình quân.

## Bước 5 – đã làm

- **Chỉ tính chiến sĩ** (`nghiep_vu/quan_nhan.la_chien_si`): binh nhì đến thượng sĩ. Cán bộ không có trong danh sách gọi,
  buổi gọi, thống kê, tỷ lệ; hồ sơ vẫn giữ. Không ghi cấp bậc: xét chức vụ, chưa rõ thì coi là chiến sĩ.
- **Lịch sử cuộc gọi** (`man_hinh/lich_su.py`, `du_lieu/kho_lich_su.py`, `nghiep_vu/quan_tam.py`): người cần quan tâm lên
  đầu. Dấu hiệu: chưa gọi lần nào; quá số ngày trong Cài đặt; gọi thưa hẳn (tần suất 2 tuần qua không quá 40 % của 4 tuần
  trước đó, tính theo số buổi đơn vị tổ chức); 2 lần liền gia đình không nghe máy; có ghi chú trong 2 tuần qua.
- **Cài đặt** (`man_hinh/cai_dat.py`): sửa ô nào lưu ngay ô đó. Sao lưu / khôi phục (`du_lieu/sao_luu.py`) là một file
  .db; trước khi khôi phục luôn tự lưu sổ đang dùng.
- **Buổi đang diễn ra** (`man_hinh/buoi_dang_chay.py`): thẻ cam góc dưới bên trái khi ở màn khác; tắt phần mềm phải lưu
  hoặc huỷ buổi. Huỷ là xoá hẳn buổi và các cuộc gọi trong buổi (có nhật ký).
- Chữ thường mặc định Medium; bảng, danh sách ghi rõ phông vì Windows gán phông riêng cho chúng.
- Dữ liệu mẫu còn 47 người (41 chiến sĩ), dựng sẵn vài tình huống cần quan tâm.

## Bước 6 – đã làm

- **Điều hành buổi gọi**: ba mục Chưa gọi / Đang gọi / Đã gọi, mỗi mục một màu chữ. Mục Chưa gọi chia nhóm theo thứ tự nên
  gọi (`nghiep_vu/buoi_goi.NHOM_CHO`): cần gọi lại (gia đình chưa nghe máy), ưu tiên (buổi trước chưa được gọi), lần lượt,
  nên nhường lượt (tuần này đã gọi nhiều). Máy rảnh ghi sẵn người gọi tiếp theo. Bốn thẻ số liệu gộp còn một dải tiến độ.
- **Buổi đã kết thúc** (`man_hinh/tong_ket_buoi.py`): ba con số, từng đơn vị, ghi chú, danh sách chưa / đã được gọi.
- **Thống kê**: câu nhận định (`thong_ke_ky.nhan_dinh`), ba con số, hai biểu đồ, bảng từng người. Bỏ biểu đồ theo tuần, lưới
  tỷ lệ, phân bố số cuộc, quan hệ, thời lượng. Màn Lịch sử bỏ biểu đồ 8 tuần.
- **Tổng quan**: phút bình quân = tổng thời gian gọi tuần này chia cho mọi chiến sĩ đang công tác.
- **Logic**: buổi mới bày sẵn số máy như buổi trước; kết thúc buổi khi còn máy đang gọi thì ghi thời gian đến lúc đó; buổi
  trống không lưu vào sổ; chỉ mở lại buổi hôm nay, hôm qua; buổi bị bỏ quên quá 6 giờ (máy tắt đột ngột) tự đóng khi mở lại.
- **Dữ liệu mẫu**: 35 chiến sĩ, 5 buổi đã kết thúc, ai cũng có cuộc gọi trong 3 ngày gần nhất.

## Bước 7 – đã làm

- **Báo cáo** (`bao_cao/`): `noi_dung.lap(kho, ky, don_vi_id)` gộp số liệu bằng `thong_ke_ky` nên khớp màn Thống kê; `word.py`
  theo thể thức văn bản hành chính, phụ lục sổ ghi cuộc gọi ở trang ngang; `excel.py` ba trang: Báo cáo, Từng người, Sổ ghi
  cuộc gọi (số, ngày giờ là giá trị thật để tính tiếp; chữ bắt đầu bằng "=" không thành công thức).
- **Nút Xuất báo cáo** ở Thống kê (đúng kỳ, đơn vị đang xem) và ở buổi đã kết thúc, mở `man_hinh/xuat_bao_cao.py`. Phần thể
  thức, thư mục lưu nhớ cho lần sau. Có thể bỏ sổ ghi từng cuộc khi không muốn gửi số điện thoại, ghi chú đi.
- **Tạo buổi gọi** bỏ ô thời gian mỗi cuộc: lấy theo Cài đặt; sửa buổi giữ thời gian cũ; vẫn đổi được cho từng cuộc.
- Chưa có biểu mẫu báo cáo riêng của đơn vị; khi có thì sửa `word.py`, `excel.py`.

## Bước 8 – đã làm

- **Hai sổ tách riêng** (`du_lieu/so_mau.py`, `ung_dung.PhienLamViec`): nút nhỏ cạnh nút loa; đổi sổ
  là mở cửa sổ mới nên không lẫn số liệu; đang có buổi gọi thì không cho đổi; lần mở sau vào đúng sổ đang dùng. Ở sổ mẫu
  không có sao lưu / khôi phục, thay bằng "Tạo lại dữ liệu mẫu".
- **Dữ liệu mẫu**: 5 buổi trong 7 ngày gần nhất; mỗi lần mở tự dời ngày cho buổi cuối là tối qua, giữ phần đã nhập thử.
- **License key** theo cách của NhanThucChinhTri: chữ ký Ed25519 trên UUID của máy, phần mềm chỉ mang khoá công khai.
- **Đóng gói** (`cong_cu/dong_goi.py`): bộ cài Inno Setup hoặc một file .exe; tự chạy thử trước khi báo xong. Workflow
  `dong-goi` chạy lại toàn bộ trên Windows bằng khoá dùng một lần.
- **Sổ thật mở ra là trống**: chỉ có nút gốc "Đại đội" chưa đặt tên để thêm đơn vị vào. Sổ thật từng nạp dữ liệu mẫu ở bản
  cũ tự cất vào `sao-luu` một lần (`so_mau.don_so_that`).
