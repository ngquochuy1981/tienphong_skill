---
name: xd-kiem-tra-do-nhay-nang-suat
description: >-
  Dùng khi cần kiểm tra độ nhạy năng suất lao động và định mức thi công trong dự toán
  hoặc tiến độ: tính số giờ công và chi phí nhân công ở 3 kịch bản năng suất 85%, 100%
  và 115%, kèm các chỉ số cần theo dõi sớm ngoài công trường.
---

# Kiểm tra độ nhạy năng suất lao động (`xd-kiem-tra-do-nhay-nang-suat`)

Đánh giá xem chi phí nhân công hoặc lợi nhuận dự kiến đang phụ thuộc mạnh vào những giả định năng suất nào, để kịp theo dõi thực tế ngoài công trường ngay từ những tuần đầu.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (không tự bịa định mức năng suất như số liệu chuẩn):

- **Hạng mục / gói thầu** cần đánh giá.
- **Giả định đang dùng:** Khối lượng, năng suất thi công dự kiến và đơn giá nhân công.
- **Nguồn giả định:** Số liệu lịch sử công ty, định mức nhà nước, chào thầu phụ hay ước lượng.
- **Số liệu thực tế tương tự trước đây** (nếu có).
- **Bố trí tổ đội:** Số người/tổ và số tổ dự kiến.
- **Điều kiện hiện trường khác biệt:** Chiều cao, mặt bằng chật, thời tiết, làm thêm giờ, khu vực đang vận hành, tổ đội mới.

## 2. Quy trình phân tích

1. Quy đổi toàn bộ giả định về cùng công thức và thể hiện rõ phép tính:
   - `Khối lượng ÷ Năng suất = Số công / giờ công`
   - `Số công / giờ công × Đơn giá nhân công = Chi phí nhân công`
2. Chỉ ra giả định nào gây thiệt hại lớn nhất nếu giảm 15% và giả định nào dễ bị trượt nhất dưới điều kiện hiện trường này.
3. Lập bảng độ nhạy ở **3 kịch bản năng suất: 85%, 100% và 115%** cho từng đầu việc và tổng cộng.
   - Lưu ý công thức chính xác: năng suất đạt 85% nghĩa là số công = `công gốc ÷ 0,85` (không phải `× 1,15`).
4. Với mỗi giả định rủi ro cao, nêu **chỉ số cảnh báo sớm** đo được trong vòng 2–4 tuần đầu (ví dụ: m² lắp dựng/tổ/ngày).
5. Chốt lại 2 giả định quan trọng nhất nên đo đạc thực tế ngay ngoài công trường.

## 3. Lưu ý nghiệp vụ & xuất bản

- Số liệu độ nhạy chỉ chính xác trong phạm vi đầu vào người dùng cung cấp; cần cập nhật lại khi có số liệu thực đo sau 4 tuần thi công.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx`/`.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `productivity-assumption-stress-test`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
