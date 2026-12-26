# Bộ 8 Prompt Excel Tối Ưu (Xử lý hồ sơ & dự án xây dựng)

Thứ tự được sắp lại theo đúng luồng làm việc an toàn: **Kiểm lỗi công thức → Dọn dữ liệu → Công thức → Phân tích → Hỏi đáp → Báo cáo → Dashboard → Tự động hóa**.

> **Nguyên tắc chung nên giữ:**
> - Không sửa trực tiếp file gốc; mọi chỉnh sửa xuất sang bản sao (`_clean`, `_v2`).
> - Không nhẩm số liệu; mọi phép cộng/trừ/tính `%` phải chạy bằng công thức Excel hoặc Python.
> - Ghi rõ tên sheet và địa chỉ ô (ví dụ: `KL!E12:E45`).

---

## 1. Kiểm lỗi trong bảng tính (Audit công thức)

> *Gọi nhanh:* `Audit file "<đường dẫn>": tìm lỗi công thức, số cứng đè công thức và vùng SUM thiếu dòng.`

**Prompt đầy đủ:**
```text
Hãy kiểm tra (audit) workbook Excel "<ĐƯỜNG_DẪN_FILE>".
Không sửa file gốc. Dùng Python (openpyxl) đọc cả công thức và giá trị hiển thị để tìm:
1. Lỗi công thức: #REF!, #DIV/0!, #VALUE!, #NAME?, #N/A, #NUM!, #NULL!.
2. Ô bị gõ đè số cứng trong một cột hoặc hàng đang dùng công thức.
3. Vùng hàm SUM/SUBTOTAL khả nghi bị thiếu dòng đầu hoặc cuối so với vùng dữ liệu liền kề.
4. Công thức không nhất quán trong cùng một cột, tham chiếu sai sheet, và ô trống bất thường.

Với mỗi vấn đề, lập bảng gồm: Sheet | Ô/Vùng | Loại lỗi | Nội dung | Đề xuất sửa.
Xuất kết quả ra file báo cáo Markdown riêng.
```

---

## 2. Dọn dữ liệu bẩn

> *Gọi nhanh:* `Dọn file "<đường dẫn>", xuất bản sao _clean và báo cáo các dòng đã chỉnh/đánh dấu.`

**Prompt đầy đủ:**
```text
Hãy đóng vai chuyên gia xử lý dữ liệu Excel. Phân tích file "<ĐƯỜNG_DẪN_FILE>" để tìm:
- Dòng trùng lặp (chỉ đánh dấu cảnh báo, không tự xóa làm mất thông tin).
- Giá trị bị thiếu hoặc mã hiệu công việc không khớp giữa các sheet.
- Khoảng trắng thừa, ký tự ẩn, định dạng chữ hoa/thường không nhất quán.
- Ngày tháng sai chuẩn Việt Nam (dd/mm/yyyy) hoặc dấu thập phân lẫn lộn ("," và ".").

Xuất ra bản sao mới có hậu tố "_clean.xlsx" (giữ nguyên file gốc và toàn bộ công thức).
Kèm báo cáo ngắn liệt kê từng sheet: đã sửa gì, còn gì cần người dùng tự xác nhận.
```

---

## 3. Viết công thức Excel phức tạp

> *Gọi nhanh:* `Ở file "<đường dẫn>", viết công thức để [mục tiêu] tại cột [X] (kèm 1 cách đơn giản hơn).`

**Prompt đầy đủ:**
```text
Tôi cần một công thức Excel để: [MÔ TẢ VIỆC CẦN LÀM].
Hãy đọc tên sheet, tiêu đề cột và vài dòng dữ liệu mẫu của file "<ĐƯỜNG_DẪN_FILE>".
Yêu cầu:
1. Viết công thức tối ưu nhất tương thích Excel phiên bản tôi đang dùng.
2. Giải thích ngắn gọn cách công thức hoạt động và cách kéo/áp dụng cho toàn bộ bảng.
3. Đưa thêm 1 phương án đơn giản hơn (nếu có) hoặc cách xử lý bằng Power Query / cột phụ.
4. Lưu ý các lỗi dễ gặp (ô trống, dữ liệu dạng text, chia cho 0).
```

---

## 4. Phân tích dữ liệu & tìm xu hướng

> *Gọi nhanh:* `Phân tích file "<đường dẫn>", nêu 5 phát hiện chính và biến động bất thường.`

**Prompt đầy đủ:**
```text
Phân tích bộ dữ liệu trong file "<ĐƯỜNG_DẪN_FILE>" (dùng Python để tính toán, không nhẩm số).
Tìm các xu hướng, quy luật, hạng mục chậm/vượt khối lượng và biến động bất thường.
Trình bày:
1. 5 phát hiện quan trọng nhất (kèm số liệu, đơn vị, tên sheet và địa chỉ ô nguồn).
2. Ý nghĩa của từng phát hiện bằng ngôn ngữ ngắn gọn, dễ hiểu.
3. Đề xuất việc cần kiểm tra hoặc quyết định tiếp theo.
Nếu thiếu dữ liệu gốc để kết luận thì ghi rõ, không suy đoán.
```

---

## 5. Hỏi dữ liệu như hỏi analyst riêng

> *Gọi nhanh:* `Xem file "<đường dẫn>" và trả lời: [câu hỏi].`

**Prompt đầy đủ:**
```text
Hãy đóng vai nhà phân tích dữ liệu riêng. Dựa trên file "<ĐƯỜNG_DẪN_FILE>", trả lời các câu hỏi sau:
[ĐIỀN CÂU HỎI]

Với mỗi câu trả lời:
1. Trình bày rõ phép tính hoặc đoạn code Python đã chạy.
2. Chỉ rõ sheet và các cột liên quan.
3. Giải thích kết quả ngắn gọn.
4. Nêu rõ các hạn chế của dữ liệu hiện có (ô trống, thiếu kỳ trước, chưa rõ đơn vị...).
```

---

## 6. Biến dữ liệu thô thành báo cáo

> *Gọi nhanh:* `Lập báo cáo ngắn gọn từ file "<đường dẫn>", xuất .md (hoặc .docx/.html) không bịa số liệu.`

**Prompt đầy đủ:**
```text
Biến dữ liệu trong file "<ĐƯỜNG_DẪN_FILE>" thành một báo cáo chuyên nghiệp, súc tích.
Yêu cầu:
1. Tóm tắt các chỉ số chính, thay đổi về tiến độ/khối lượng/hiệu suất và các vấn đề nổi bật.
2. Dùng tiêu đề rõ ràng, mỗi ý gạch đầu dòng ngắn gọn.
3. Kiến nghị cụ thể, có thể thực hiện ngay.
4. Tuyệt đối không bịa dữ liệu còn thiếu; chỗ nào thiếu ghi "[chưa có – cần bổ sung]".
```

---

## 7. Dựng dashboard Excel

> *Gọi nhanh:* `Đề xuất và dựng phần làm được của dashboard cho file "<đường dẫn>".`

**Prompt đầy đủ:**
```text
Giúp tôi tạo dashboard Excel từ bộ dữ liệu "<ĐƯỜNG_DẪN_FILE>".
1. Đề xuất các chỉ số KPI, biểu đồ, PivotTable và bộ lọc hữu ích nhất.
2. Trình bày bố cục gọn gàng, dễ đọc trên một trang.
3. Phần nào Python/openpyxl tạo trực tiếp được trong bản sao mới (bảng tổng hợp KPI, biểu đồ, định dạng có điều kiện) thì làm luôn.
4. Phần nào Excel cần thao tác tay (PivotTable tương tác, Slicer, Timeline) thì hướng dẫn ngắn gọn từng bước để tôi tự gắn thêm.
```

---

## 8. Tự động hóa việc Excel lặp lại

> *Gọi nhanh:* `Xem quy trình Excel [mô tả] và gợi ý cách tự động hóa an toàn (Power Query / Python / VBA).`

**Prompt đầy đủ:**
```text
Phân tích quy trình Excel tôi đang làm lặp lại: [MÔ TẢ CÁC BƯỚC HÀNG NGÀY/TUẦN].
Tìm các khâu nên tự động hóa và đề xuất giải pháp theo thứ tự đơn giản nhất trước:
1. Công thức Excel chuẩn / Table.
2. Power Query (nếu hay gộp nhiều file hoặc làm sạch định kỳ).
3. Script Python (nếu cần xử lý hàng loạt, đối chiếu, xuất báo cáo .md/.docx).
4. VBA (chỉ khi thực sự cần chạy nút bấm ngay trong Excel).

Nếu đưa mã VBA hoặc Python, luôn kèm hướng dẫn chạy thử trên bản sao và giữ nguyên file gốc.
```

---

## Phụ lục: Đối chiếu nhanh 2 file Excel (thường dùng khi nhận bản sửa đổi)

> *Gọi nhanh:* `So sánh "<file cũ>" và "<file mới>", chỉ ra dòng thêm/bớt/lệch khối lượng.`

**Prompt đầy đủ:**
```text
Đối chiếu hai file Excel:
- File cũ: "<FILE_CU>"
- File mới: "<FILE_MOI>"
Chỉ ra: sheet thêm/bớt, dòng thêm/bớt, và các ô thay đổi giá trị (đặc biệt là khối lượng, đơn giá, thành tiền, ngày tháng).
Xuất báo cáo thay đổi ra file Markdown riêng; không chỉnh sửa cả hai file gốc.
```
