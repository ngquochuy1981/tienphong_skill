---
name: xd-excel
description: >-
  Dùng khi làm việc với file Excel (.xlsx, .xls): đọc bảng khối lượng, bảng tiến độ,
  kết quả thí nghiệm; xuất bảng từ Markdown ra Excel; điền mẫu Excel giữ nguyên công
  thức và định dạng; đối chiếu hai file Excel; vẽ biểu đồ.
---

# Xử lý file Excel (`xd-excel`)

## 1. Lệnh nhanh

```bat
:: Đọc mọi sheet sang Markdown (hoặc --format json để lấy dữ liệu có cấu trúc)
python -m core_engines read "<file.xlsx>" -o "<file.md>"

:: Mỗi bảng trong file Markdown thành một sheet (tên sheet = tiêu đề ngay phía trên bảng)
python -m core_engines md2xlsx "<bang.md>" "<bang.xlsx>"

:: Điền mẫu Excel: {{biến}} trong ô, __TABLE_START__ đánh dấu dòng đầu của bảng dữ liệu
python -m core_engines render "<mau.xlsx>" "<data.json>" "<ket_qua.xlsx>"

:: Excel -> PDF
python -m core_engines topdf "<file.xlsx>"
```

`md2xlsx` tự đổi chữ thành số khi chắc chắn: `1.250,5` → 1250,5; `85%` → 85%; `12/11/2026` → ngày. Mã hiệu có số 0 đứng đầu giữ nguyên dạng chữ. Chữ bắt đầu bằng `=`, `+`, `-`, `@` luôn là chữ, không thành công thức; cần công thức thì viết vào file Excel sau khi xuất.

## 2. Lưu ý khi đọc số liệu

- `read` trả về **giá trị đã tính** của ô công thức. File vừa được tạo bằng công cụ mà chưa mở bằng Excel thì ô công thức có thể trống: chạy `recalc.py` hoặc mở và lưu lại bằng Excel.
- Bảng có ô gộp, tiêu đề nhiều tầng: dùng `read_data.py --summary` để xem cấu trúc trước khi lấy số.
- Cộng khối lượng, tính tỷ lệ, so sánh kế hoạch – thực tế: viết công thức Excel hoặc chạy Python, không nhẩm.

## 3. Script phụ

Trong `lib\core_engines\Skill_EXCEL\scripts\` của plugin (gọi bằng `python "<đường dẫn>\<script>.py" --help`):

- `read_data.py`: đọc một sheet, lọc theo cột, tóm tắt cấu trúc. Chỉ điền giá trị cho các dòng của ô gộp thật; ô trống vẫn là trống.
- `write_format.py`: tạo Excel nhiều sheet từ JSON, có định dạng tiêu đề, khung, lọc.
- `compare_excel.py`: đối chiếu hai file theo một cột khóa, tô màu dòng lệch và ghi lệch ở cột nào (ví dụ khối lượng nhà thầu đề nghị so với khối lượng TVGS xác nhận). Khóa lặp trong một file cũng được báo.
- `plot_charts.py`: vẽ biểu đồ cột ra ảnh `.png` để chèn vào báo cáo.
- `recalc.py`: tính lại công thức (cần LibreOffice) và quét lỗi `#REF!`, `#DIV/0!`, `#VALUE!`, `#NUM!`… Mặc định ghi ra bản mới `<tên file>_recalc.xlsx`; chỉ ghi đè file gốc khi có `--in-place`, và không bao giờ ghi vào `01-dau-vao\` (file ở đó thì bản tính lại nằm trong thư mục đang làm việc, hoặc nơi ghi ở `--output`).

## 4. Audit, dọn dữ liệu bẩn & checklist xây dựng

Các script độc lập trong `scripts\` của skill này (không sửa file gốc, không cần LibreOffice):

- `scripts\audit_excel.py "<file.xlsx>"`: quét lỗi công thức (`#REF!`, `#DIV/0!`...), phát hiện ô số cứng gõ đè cột công thức và vùng `SUM`/`SUBTOTAL` nghi thiếu dòng, xuất `*_audit.md`.
- `scripts\clean_excel.py "<file.xlsx>"`: xóa khoảng trắng thừa (giữ chỗ xuống dòng trong ô), chuẩn hóa chuỗi ngày rõ ràng về `dd/mm/yyyy`, tô vàng nhạt dòng trùng lặp (không tự xóa), xuất `*_clean.xlsx` và `*_clean.md`.
- `scripts\compare_excel.py "<file_cu.xlsx>" "<file_moi.xlsx>"`: đối chiếu giá trị từng ô ở các sheet chung và xuất báo cáo `diff_*.md` (dùng khi cần báo cáo `.md`; nếu cần tô màu dòng lệch theo cột khóa thì dùng bản trong `lib\core_engines\Skill_EXCEL\scripts\`).

Tài liệu tham chiếu (chỉ mở khi cần để tiết kiệm token):

- `references\00_Bo_8_Prompt_Excel_Chuan.md`: bộ 8 prompt Excel tối ưu tiếng Việt (theo thứ tự Audit → Dọn → Công thức → Phân tích → Hỏi đáp → Báo cáo → Dashboard → Tự động hóa).
- `references\01_Checklist_Kiem_Soat_Excel_Xay_Dung.md`: checklist soát khối lượng bóc tách, đơn giá, hồ sơ thanh toán, đối chiếu chi phí Python và dự báo `EAC` (lọc từ `construction-agent-skills`, CC BY 4.0).
