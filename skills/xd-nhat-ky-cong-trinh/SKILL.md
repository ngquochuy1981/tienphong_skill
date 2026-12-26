---
name: xd-nhat-ky-cong-trinh
description: >-
  Dùng khi cần ghi, hoàn thiện hoặc tổng hợp nhật ký công trình: nhật ký giám sát của
  tư vấn giám sát, ý kiến giám sát trong nhật ký thi công của nhà thầu, số hóa nhật ký
  viết tay, tổng hợp nhật ký theo tuần/tháng để làm báo cáo.
---

# Nhật ký công trình (`xd-nhat-ky-cong-trinh`)

## 0. Nhật ký TVGS theo mẫu của đơn vị (dùng lệnh, không tự dàn trang)

Dữ liệu nằm trong file Excel nhật ký ở `01-dau-vao\` (tên có chữ "Nhật ký"; mỗi dòng một ngày, các cột Trang, Lịch, T.đoàn, GSV, BCH, C.nhân, Sáng, NĐ sáng, Chiều, NĐ chiều, Tối, NĐ tối, Thiết bị, Vật liệu, Công việc thực hiện, Nghiệm thu, Nhận xét; có thể thêm cột `ATLĐ` = Đạt/Không đạt và `VSMT` = Tốt/Trung bình/Xấu). Mẫu Word ở `mau\nhat-ky\`.

```bat
python -m core_engines nhatky "<thư mục công trình>" --tu 01/06/2026 --den 30/06/2026
```

- Xuất `04-bao-cao\<từ ngày>_nhat-ky-tvgs.docx`, mỗi ngày một trang, kèm `…_can-bo-sung.md`. Lệnh `tuan lap` cũng tự xuất nhật ký của tuần.
- Lệnh đối chiếu mã biên bản `[..]` trong cột Nghiệm thu với Danh mục NTCV và báo ngày nào lệch.
- Ô ATLĐ/VSMT: người dùng chọn để trống khi Excel không có cột `ATLĐ`, `VSMT`. Chỉ dùng `--atld … --vsmt …` khi người dùng yêu cầu; AI không tự chọn.
- Mỗi ngày tối đa 2 trang: ngày dài được phép sang trang 2; ngày ước tính vượt 2 trang thì lệnh tự giảm cỡ chữ nội dung xuống 10 pt và ghi vào file cần bổ sung để người dùng mở bản in kiểm tra.
- Người dùng muốn thêm, sửa nội dung một ngày: sửa dòng tương ứng trong Excel rồi chạy lại lệnh, không sửa thẳng file Word.
- Nếu các cột thời tiết (`Sáng`, `NĐ sáng`, `Chiều`, `NĐ chiều`, `Tối`, `NĐ tối`) còn trống, có thể chạy lệnh `thoitiet --dien-excel` (mục 2A) để tự điền theo địa chỉ dự án trước khi xuất Word.
- Ô `Lịch` nhập dạng ngày hoặc chữ `dd/mm/yyyy`. Dòng không đọc được ngày bị bỏ qua và được ghi vào file cần bổ sung.

## 1. Nguyên tắc

- Nhật ký là hồ sơ ghi nhận sự việc theo ngày. Chỉ ghi điều đã xảy ra và đã được người dùng cung cấp (ghi chú, tin nhắn, ảnh, biên bản). Không thêm công việc, con số, nhận xét mà dữ liệu không có.
- Không sửa nội dung ngày đã chốt. Cần đính chính thì ghi bổ sung ở ngày phát hiện, nêu rõ đính chính cho ngày nào.
- Trước khi dùng lần đầu cho một công trình, tra thư viện (skill `xd-thu-vien-phap-ly`, từ khóa "nhật ký thi công") để nắm: ai lập nhật ký thi công, nội dung bắt buộc, cách ghi ý kiến của người giám sát, có được dùng nhật ký điện tử không. Ghi tóm tắt kết quả tra cứu kèm số hiệu, điều khoản vào `00-thong-tin\quy-dinh-nhat-ky.md` để các lần sau dùng lại.
- Có mẫu trong `mau\nhat-ky\` thì theo mẫu.

## 2. Ghi nhật ký một ngày

Hỏi (hoặc lấy từ dữ liệu người dùng gửi) những mục còn thiếu, rồi ghi theo khung mặc định:

```markdown
## Ngày 12/11/2026 (Thứ Năm)

- **Thời tiết**: sáng nắng nhẹ (25–28°C), chiều mưa nhỏ (15h–16h) (26–29°C), tối ít mây (24–26°C) *(tham khảo Open-Meteo khu vực)*
- **Nhân lực nhà thầu**: 42 người (cốp pha 12, cốt thép 15, bê tông 10, điện nước 5)
- **Thiết bị chính**: cẩu tháp 01, bơm bê tông 01, máy trộn 02

### Công việc thi công trong ngày
| Hạng mục / vị trí | Công việc | Khối lượng | Ghi chú |
|---|---|---|---|

### Vật liệu, cấu kiện nhập về – lấy mẫu thí nghiệm
### Nghiệm thu trong ngày
### An toàn lao động, vệ sinh môi trường
### Sự việc bất thường, thay đổi so với thiết kế / biện pháp
### Ý kiến, yêu cầu của TVGS
### Ý kiến của nhà thầu / chủ đầu tư (nếu có)

Người ghi: <họ tên trong ho_so.yaml> – Tư vấn giám sát
```

- Mục nào không có thì ghi "Không", không bỏ trống đề mục.
- Ý kiến của TVGS viết thành yêu cầu cụ thể: việc gì, ai làm, hạn khi nào, căn cứ (bản vẽ số, biện pháp thi công được duyệt, tiêu chuẩn áp dụng).
- Ảnh trong ngày: phân loại theo skill `xd-hinh-anh`, dẫn tên file ảnh vào đúng mục.

Lưu mỗi tháng một file `03-ket-qua-md\nhat-ky\YYYY-MM_nhat-ky-giam-sat.md`, ngày mới nối xuống cuối file.

## 2A. Tự động lấy thời tiết theo địa chỉ dự án

Khi người dùng chưa nhập thời tiết (hoặc cần cập nhật hàng loạt cho nhiều ngày):

1. Đọc `cong_trinh.dia_diem` (hoặc `cong_trinh.toa_do` nếu đã có, hỗ trợ cả dạng thập phân `lat, lon` và DMS như `21°01'42.0"N 105°51'15.0"E`) trong `00-thong-tin\thong_tin_cong_trinh.yaml`. Nếu cả hai đều trống thì hỏi địa chỉ hoặc tọa độ khu vực thi công.
2. Chạy lệnh lấy thời tiết từ Open-Meteo (hỗ trợ cả ngày hiện tại lẫn dữ liệu lịch sử theo giờ):
   ```bat
   :: Lấy thời tiết 1 ngày hoặc nhiều ngày để điền khung Markdown
   python -m core_engines thoitiet "<thư mục công trình>" --tu 01/12/2026 --den 07/12/2026

   :: Hoặc truyền trực tiếp địa chỉ / tọa độ khi chưa có thư mục công trình
   python -m core_engines thoitiet --dia-chi "Hà Nội" --toa-do "21°01'42.0\"N 105°51'15.0\"E" --tu 07/12/2026

   :: Tự điền vào các ô trống (Sáng, NĐ sáng, Chiều, NĐ chiều, Tối, NĐ tối) trong Excel nhật ký
   python -m core_engines thoitiet "<thư mục công trình>" --tu 01/12/2026 --den 07/12/2026 --dien-excel

   :: Xuất bảng tổng hợp thời tiết độc lập dạng HTML (có thanh tra cứu ngày & nút in A4)
   python -m core_engines thoitiet --dia-chi "Hà Nội" --toa-do "21°01'42.0\"N 105°51'15.0\"E" --tu 07/12/2026 --den 16/12/2026 --format html --out "thoi-tiet.html"
   ```
3. Quy ước mặc định: chia 3 buổi **Sáng (06h–11h)**, **Chiều (12h–17h)**, **Tối (18h–23h)**; nhiệt độ ghi dạng khoảng (ví dụ `24–29°C`).
4. Nguyên tắc đối chiếu:
   - Không ghi đè dữ liệu thời tiết mà kỹ sư đã ghi nhận trực tiếp tại công trường (chỉ dùng `--ghi-de` khi người dùng yêu cầu).
   - Lệnh sửa thẳng vào file nhật ký trong `01-dau-vao\`; bản trước khi điền được chép vào `sao-luu\` của công trình. Nhắc người dùng đóng file Excel trước khi chạy.
   - Dữ liệu từ Open-Meteo là số liệu khí tượng khu vực; khi bàn giao bản thảo cần nhắc kỹ sư xác nhận lại nếu công trường có mưa cục bộ hoặc ảnh hưởng đến việc ngừng thi công.

## 3. Số hóa nhật ký viết tay hoặc ảnh chụp trang nhật ký

1. `python -m core_engines read "<ảnh trang nhật ký>"` để lấy bản OCR nháp.
2. Mở ảnh gốc, đọc lại và chép đúng nguyên văn vào khung ở mục 2. Giữ cả lỗi chính tả của bản gốc nếu ảnh hưởng nghĩa; chữ không đọc được ghi `[không đọc được]`.
3. Đầu mỗi ngày ghi nguồn: `Nguồn: ảnh IMG_0231.jpg – chép từ nhật ký viết tay`.
4. Liệt kê cho người dùng các chỗ đọc không chắc (số lượng, khối lượng, giờ) để xác nhận.

## 4. Tổng hợp nhật ký theo kỳ

Dùng làm đầu vào cho `xd-bao-cao-thi-cong` và `xd-tien-do`:

- Bảng công việc – khối lượng theo hạng mục, cộng lũy kế trong kỳ (tính bằng Python hoặc xuất `md2xlsx` rồi dùng công thức).
- Số ngày mưa, ngày ngừng thi công và lý do.
- Nhân lực bình quân, cao nhất, thấp nhất.
- Danh sách yêu cầu của TVGS: ngày nêu, nội dung, hạn, tình trạng thực hiện (đã xong / chưa xong / quá hạn).
- Các sự việc bất thường.

## 5. Xuất bản

```bat
python -m core_engines md2docx "03-ket-qua-md\nhat-ky\2026-11_nhat-ky-giam-sat.md" "04-bao-cao\2026-11_nhat-ky-giam-sat.docx"
```

Cần in mỗi ngày một trang thì chèn `<!-- ngat-trang -->` giữa các ngày.
