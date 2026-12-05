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

`md2xlsx` tự đổi chữ thành số khi chắc chắn: `1.250,5` → 1250,5; `85%` → 85%; `12/11/2026` → ngày. Mã hiệu có số 0 đứng đầu giữ nguyên dạng chữ.

## 2. Lưu ý khi đọc số liệu

- `read` trả về **giá trị đã tính** của ô công thức. File vừa được tạo bằng công cụ mà chưa mở bằng Excel thì ô công thức có thể trống: chạy `recalc.py` hoặc mở và lưu lại bằng Excel.
- Bảng có ô gộp, tiêu đề nhiều tầng: dùng `read_data.py --summary` để xem cấu trúc trước khi lấy số.
- Cộng khối lượng, tính tỷ lệ, so sánh kế hoạch – thực tế: viết công thức Excel hoặc chạy Python, không nhẩm.

## 3. Script phụ

Trong `lib\core_engines\Skill_EXCEL\scripts\` của plugin (gọi bằng `python "<đường dẫn>\<script>.py" --help`):

- `read_data.py`: đọc một sheet, lọc theo cột, tóm tắt cấu trúc.
- `write_format.py`: tạo Excel nhiều sheet từ JSON, có định dạng tiêu đề, khung, lọc.
- `compare_excel.py`: đối chiếu hai file theo một cột khóa, tô màu dòng lệch (ví dụ khối lượng nhà thầu đề nghị so với khối lượng TVGS xác nhận).
- `plot_charts.py`: vẽ biểu đồ cột ra ảnh `.png` để chèn vào báo cáo.
- `recalc.py`: tính lại công thức và quét lỗi `#REF!`, `#DIV/0!`, `#VALUE!` (cần LibreOffice).
