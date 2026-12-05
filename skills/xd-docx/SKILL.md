---
name: xd-docx
description: >-
  Dùng khi cần đọc, tạo hoặc chỉnh sửa file Word (.docx, .doc): chuyển Word sang
  Markdown, xuất báo cáo Markdown ra Word đúng thể thức, điền mẫu Word có {{biến}},
  xử lý tracked changes và comment.
---

# Xử lý file Word (`xd-docx`)

## 1. Lệnh nhanh

```bat
:: Word -> Markdown (đoạn văn và bảng giữ đúng thứ tự; đọc được cả .doc nếu máy có Word/LibreOffice)
python -m core_engines read "<file.docx>" -o "<file.md>"

:: Markdown -> Word: A4, Times New Roman 13, lề trái 3 cm, đánh số trang
python -m core_engines md2docx "<bao_cao.md>" "<bao_cao.docx>"

:: Điền dữ liệu JSON vào mẫu Word có {{biến}} (giữ nguyên 100% trình bày của mẫu)
python -m core_engines render "<mau.docx>" "<data.json>" "<ket_qua.docx>"
```

## 2. Cú pháp Markdown mở rộng cho báo cáo

Ngoài tiêu đề `#`, `**đậm**`, `*nghiêng*`, danh sách, bảng, lệnh `md2docx`/`md2pdf` hiểu thêm:

```markdown
---
huong: ngang          ← trang ngang cho bảng rộng (bỏ đi nếu trang dọc)
co_chu: 13
---

:::quoc-hieu
co_quan_chu_quan: VIỆN KHOA HỌC CÔNG NGHỆ XÂY DỰNG
co_quan: PHÂN VIỆN MIỀN TRUNG
so: 12/BC-TVGS
dia_danh_ngay: Đà Nẵng, ngày 05 tháng 12 năm 2026
:::

# BÁO CÁO …                      ← tiêu đề cấp 1 tự căn giữa

| STT | Công việc | Khối lượng |    ← hàng đầu in đậm, lặp lại khi sang trang
|:---:|---|---:|                   ← :---: căn giữa, ---: căn phải

![Đổ bê tông sàn tầng 3](../01-dau-vao/anh/IMG_0012.jpg)
![Cốt thép cột tầng 4](../01-dau-vao/anh/IMG_0015.jpg)
                                  ← các ảnh liền nhau tự xếp lưới 2 cột, chú thích nằm dưới ảnh

<!-- ngat-trang -->

:::chu-ky
ĐẠI DIỆN NHÀ THẦU | TƯ VẤN GIÁM SÁT
(Ký, ghi rõ họ tên) | (Ký, ghi rõ họ tên)
|
|
Trần Văn B | Nguyễn Tiên Phong
:::
```

Đường dẫn ảnh tính từ thư mục chứa file `.md`. Ảnh điện thoại được tự xoay đúng chiều và thu nhỏ. Ảnh không tìm thấy sẽ hiện `[Thiếu ảnh: …]` và có cảnh báo khi chạy lệnh: phải sửa trước khi bàn giao.

## 3. Mẫu Word có biến (docxtpl)

- Giá trị đơn: `{{ ten_cong_trinh }}`.
- Bảng nhiều dòng: đặt `{%tr for d in cong_viec %}` ở một hàng riêng phía trên hàng dữ liệu, hàng dữ liệu dùng `{{ d.ten }}`, `{{ d.khoi_luong }}`, rồi một hàng `{%tr endfor %}`.
- Trước khi điền, chạy `python -m core_engines mau` để xem mẫu có những biến nào; JSON phải đủ các biến đó.
