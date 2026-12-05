---
name: xd-hinh-anh
description: >-
  Dùng khi đầu vào là hình ảnh: ảnh chụp hoặc bản scan văn bản, biên bản, phiếu thí
  nghiệm; ảnh chụp bảng số liệu, nhật ký viết tay; ảnh hiện trường thi công cần mô
  tả, phân loại và chèn vào báo cáo.
---

# Xử lý hình ảnh (`xd-hinh-anh`)

## 1. Chuyển ảnh sang Markdown

```bat
python -m core_engines read "<anh.jpg>" -o "<anh.jpg.md>"
python -m core_engines read "<anh_bang_so_lieu.jpg>" --bang      :: giữ hàng lối cho bảng
python -m core_engines convert "<thư mục ảnh>"                    :: cả thư mục
```

File `.md` thu được gồm: đường dẫn ảnh gốc, kích thước, thời điểm chụp (nếu ảnh còn EXIF), và phần chữ OCR tiếng Việt. Hỗ trợ JPG, PNG, TIFF, BMP, WEBP, HEIC.

## 2. Xử lý theo loại ảnh

**Văn bản scan/chụp (công văn, biên bản, quyết định).** Dùng chữ OCR làm bản nháp, sau đó mở ảnh gốc đọc lại để sửa: số văn bản, ngày tháng, tên người, số liệu. Ghi `[không đọc được]` ở chỗ mờ, không đoán.

**Bảng số liệu, phiếu thí nghiệm, nhật ký viết tay.** OCR chỉ để tham khảo. Mở ảnh gốc, tự đọc và dựng lại thành bảng Markdown, giữ nguyên thứ tự cột của bản gốc. Sau khi dựng xong, kiểm tra chéo: tổng các dòng có khớp dòng "Tổng cộng" trên ảnh không; số liệu có nằm trong khoảng hợp lý không. Ô nào không chắc thì đánh dấu `(?)` và liệt kê cho người dùng xác nhận.

**Ảnh hiện trường.** Mở xem trực tiếp từng ảnh rồi ghi vào bảng:

| Ảnh | Thời điểm | Vị trí / hạng mục | Nội dung quan sát được | Nhóm |
|---|---|---|---|---|

- *Thời điểm*: lấy từ EXIF; không có thì hỏi người dùng hoặc lấy theo tên thư mục, không tự gán.
- *Vị trí / hạng mục*: chỉ ghi khi thấy rõ trong ảnh (biển, trục, tầng) hoặc người dùng cho biết; nếu không thì để `[cần xác nhận]`.
- *Nội dung*: mô tả điều nhìn thấy (ví dụ "công nhân trên sàn tầng 4 không đeo dây an toàn, mép sàn chưa có lan can"). Không suy ra điều ảnh không thể hiện (cường độ bê tông, đường kính thép…).
- *Nhóm*: tiến độ / chất lượng / an toàn lao động / vệ sinh môi trường / vật tư – thiết bị.

## 3. Chèn ảnh vào báo cáo

Trong file Markdown của báo cáo viết `![Chú thích](đường_dẫn_ảnh)`; các ảnh liền nhau tự xếp lưới 2 cột. Chú thích theo dạng "Hình 3: Lắp dựng cốt thép cột trục A–B tầng 4 (12/11/2026)". Mỗi báo cáo chỉ chọn ảnh minh chứng cho nội dung đã viết; ảnh an toàn lao động có người rõ mặt chỉ dùng trong hồ sơ nội bộ của công trình.
