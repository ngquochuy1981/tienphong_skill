---
name: xd-pdf
description: >-
  Dùng khi cần đọc file PDF (kể cả PDF scan phải OCR tiếng Việt), trích bảng biểu từ
  PDF, xuất báo cáo ra PDF, điền biểu mẫu PDF, mở khóa PDF có mật khẩu.
---

# Xử lý file PDF (`xd-pdf`)

## 1. Lệnh nhanh

```bat
:: PDF -> Markdown. Trang scan không có lớp chữ được OCR tự động, đánh dấu <!-- Page N (OCR) -->
python -m core_engines read "<file.pdf>" -o "<file.md>"

:: OCR lại toàn bộ (khi lớp chữ của PDF bị lỗi font, ra ký tự lạ); thêm --bang cho trang toàn bảng số
python -m core_engines ocr "<file.pdf>" -o "<file.txt>"

:: Báo cáo Markdown -> PDF; --kem-docx giữ thêm bản Word để người dùng sửa tay
python -m core_engines md2pdf "<bao_cao.md>" "<bao_cao.pdf>" --kem-docx

:: Word/Excel/PowerPoint -> PDF
python -m core_engines topdf "<file.docx>"
```

`md2pdf` dựng PDF qua Microsoft Word (hoặc LibreOffice) nên giống hệt bản Word. Máy không có cả hai thì công cụ tự dựng PDF, bố cục đơn giản hơn nhưng đủ nội dung.

## 2. Đọc PDF scan

- Trang có nhãn `(OCR)` là chữ nhận dạng từ ảnh: dấu tiếng Việt, số liệu, bảng kẻ ô dễ sai. Số liệu quan trọng phải đối chiếu bản gốc.
- Báo "Chưa có OCR": chạy `python -m core_engines kiem-tra` và làm theo hướng dẫn.
- Bản vẽ, bảng phức tạp, chữ viết tay: OCR không đủ tin cậy. Mở trực tiếp trang đó dưới dạng ảnh để đọc.

## 3. Python API

```python
from core_engines import PdfEngine

with PdfEngine("bien_ban.pdf") as eng:
    text = eng.extract_text()
    bang = eng.extract_tables()

PdfEngine.decrypt("khoa.pdf", "mat_khau", "mo_khoa.pdf")
```
