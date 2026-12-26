---
name: xd-pptx
description: >-
  Dùng khi cần đọc nội dung slide PowerPoint (.pptx) hoặc điền số liệu, hình ảnh vào
  mẫu slide có sẵn (báo cáo giao ban, họp công trường) mà giữ nguyên định dạng.
---

# Xử lý file PowerPoint (`xd-pptx`)

```bat
:: Đọc chữ và bảng trên các slide
python -m core_engines read "<file.pptx>" -o "<file.md>"

:: Điền mẫu: {{biến}} trong ô chữ; ảnh chèn vào hình có tên image_<khóa>
python -m core_engines render "<mau.pptx>" "<data.json>" "<ket_qua.pptx>"

:: Slide -> PDF
python -m core_engines topdf "<file.pptx>"
```

Ví dụ `data.json`:

```json
{
  "ky_bao_cao": "Tháng 11/2026",
  "ty_le_hoan_thanh": "62%",
  "image_tien_do": "C:/Users/<tên máy>/TVGS-XayDung/cong-trinh/nha-a1/04-bao-cao/bieu-do-tien-do.png"
}
```

Công cụ thay chữ ở cấp từng đoạn định dạng nên font, màu, cỡ chữ của mẫu được giữ nguyên. Ảnh biểu đồ tạo bằng `plot_charts.py` của skill `xd-excel`.
