---
name: xd-xu-ly-va-cham-mep
description: >-
  Dùng khi cần phân loại, ưu tiên xử lý báo cáo va chạm MEP (từ Navisworks, Revizto,
  Solibri, BIM 360 hoặc ACC) hay danh sách xung đột hệ thống kỹ thuật: tách va chạm thật
  và lỗi dựng hình, xác định hệ nào cần dịch chuyển, hậu quả nếu sửa ngoài hiện trường,
  người quyết định và hạn chốt.
---

# Phân loại và xử lý va chạm MEP (`xd-xu-ly-va-cham-mep`)

Gom nhóm và sắp xếp thứ tự ưu tiên cho báo cáo va chạm BIM/MEP để buổi họp phối hợp tập trung xử lý đúng các điểm xung đột thật thay vì chìm trong hàng trăm cảnh báo rác.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có:

- **Danh sách va chạm:** File xuất từ Navisworks/Revizto/ACC (`CSV`/`XML`/`HTML`) hoặc danh sách mô tả vị trí và bộ môn.
- **Loại công trình.**
- **Chiều cao khoang trần / hành lang kỹ thuật** theo từng khu vực.
- **Khu vực đặc biệt:** Phòng máy, trục đứng, phòng sạch, bếp, phòng server, trần hở.
- **Quy tắc ưu tiên** trong chỉ dẫn kỹ thuật hoặc kế hoạch thực hiện BIM (BEP) của dự án.
- **Ưu tiên tiến độ:** Khu vực nào sắp thi công trước.

## 2. Quy trình phân loại

1. **Gom nhóm trước khi đánh giá.** Nhiều báo cáo có hàng trăm dòng va chạm nhưng thực chất chỉ lặp lại từ vài lỗi gốc (hoặc nhiễu dung sai do bảo ôn chạm nhẹ, giá treo, lỗ chờ đã bố trí sẵn).
2. Với mỗi nhóm va chạm, phân tích:
   - Là **va chạm thật** hay **lỗi dựng mô hình**, nêu rõ lý do.
   - **Hệ nào cần dịch chuyển** theo thứ tự khó di dời giảm dần (ưu tiên theo BEP dự án trước): thoát nước tự chảy & ống gió lớn → máng cáp & ống PCCC chính → ống nhỏ & dây mềm.
   - Hậu quả chi phí và tiến độ nếu đợi ra công trường mới sửa.
   - Bộ môn quyết định và hạn chốt theo tiến độ lắp đặt.
3. Chốt **5 nhóm va chạm cần giải quyết ngay trong cuộc họp tuần này** và chỉ ra **nguyên nhân gốc lặp lại** (ví dụ: sai chiều cao trần, đặt lệch cao độ cả tầng, chưa phân vùng hành lang ống).
4. Nếu có file dữ liệu cố định (`CSV`/`XML`), đọc và thống kê bằng script thay vì nhìn mắt thường; ghi rõ số lượng va chạm thuộc từng nhóm.

## 3. Lưu ý nghiệp vụ & xuất bản

- Thay đổi tuyến ống, kích thước hay lỗ xuyên kết cấu là quyết định thiết kế, phải có kỹ sư bộ môn liên quan chấp thuận.
- Khoảng hở an toàn và khoảng cách kỹ thuật phải dẫn chiếu theo chỉ dẫn kỹ thuật/tiêu chuẩn dự án, không tự suy đoán.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx`/`.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `mep-coordination-clash-triage`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
