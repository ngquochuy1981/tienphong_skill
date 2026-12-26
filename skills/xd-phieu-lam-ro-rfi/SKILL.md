---
name: xd-phieu-lam-ro-rfi
description: >-
  Dùng khi có xung đột, thiếu thông tin hoặc sai khác giữa hiện trường và hồ sơ thiết kế
  cần soạn phiếu yêu cầu làm rõ kỹ thuật / thiết kế (RFI, TQ) gửi tư vấn thiết kế hoặc
  chủ đầu tư: một câu hỏi rõ ràng, dẫn chiếu bản vẽ, số liệu đo thực tế, phương án đề xuất,
  hạn trả lời và ảnh hưởng tiến độ/chi phí, kèm dòng cập nhật sổ theo dõi RFI.
---

# Soạn phiếu yêu cầu làm rõ kỹ thuật – RFI (`xd-phieu-lam-ro-rfi`)

Soạn phiếu yêu cầu làm rõ (RFI / TQ) ngắn gọn, trung lập và đủ thông tin để thiết kế có thể trả lời ngay trong lần đầu tiên, đồng thời ghi nhận rõ thời hạn và hệ quả tiến độ.

## 1. Thông tin cần thu thập

Hỏi gọn một lượt những mục còn thiếu. Không tự bịa số hiệu bản vẽ, chi tiết hay ngày tháng:

- **Vấn đề vướng mắc:** Điểm mâu thuẫn, thiếu sót hoặc không khớp với thực tế thi công.
- **Tài liệu dẫn chiếu:** Số hiệu bản vẽ, chi tiết, phiên bản và mục chỉ dẫn kỹ thuật liên quan.
- **Ghi nhận hiện trường:** Số liệu đo thực tế tại công trường (kèm ảnh nếu có).
- **Phương án đề xuất:** Cách xử lý dự kiến để bên trả lời chỉ cần xác nhận.
- **Hạn cần phản hồi:** Ngày cần câu trả lời và công tác nào bị chững nếu quá hạn.
- **Ảnh hưởng dự kiến:** Nguy cơ chậm tiến độ hoặc phát sinh chi phí (nêu sự kiện thực tế).
- **Mã dự án / số RFI kế tiếp** (nếu đã có sổ theo dõi).

## 2. Quy trình soạn phiếu

1. Kiểm tra đảm bảo **mỗi phiếu chỉ nêu một vấn đề**. Nếu người dùng có nhiều vướng mắc khác nhau, tách thành từng phiếu RFI riêng để không bị treo cả phiếu vì một câu hỏi khó.
2. Điền đầy đủ theo biểu mẫu tại [templates/phieu-rfi.md](templates/phieu-rfi.md) (trình bày gọn, giọng trung lập, không đổ lỗi, ưu tiên dưới 250 từ cho phần nội dung chính):
   - Tiêu đề nêu rõ vấn đề và vị trí để dễ tìm trong sổ.
   - Bối cảnh tối đa 4 câu.
   - Câu hỏi cụ thể (đánh số nếu có ý phụ).
   - Phương án đề xuất xử lý.
   - Hạn trả lời và lý do.
   - Ảnh hưởng nếu trả lời chậm.
3. Xuất kèm một dòng dữ liệu theo cấu trúc [templates/so-theo-doi-rfi.csv](templates/so-theo-doi-rfi.csv) để dán thẳng vào sổ theo dõi.
4. Nếu vấn đề có thể kéo theo gia hạn thời gian hoặc phát sinh chi phí, nhắc người dùng kiểm tra quy định thông báo trong hợp đồng — đọc thêm tại [references/lich-theo-doi-rfi.md](references/lich-theo-doi-rfi.md).

## 3. Tài liệu trong skill

- [templates/phieu-rfi.md](templates/phieu-rfi.md) — Mẫu phiếu RFI tiếng Việt.
- [templates/so-theo-doi-rfi.csv](templates/so-theo-doi-rfi.csv) — Mẫu cột sổ theo dõi RFI.
- [references/lich-theo-doi-rfi.md](references/lich-theo-doi-rfi.md) — Mốc đôn đốc và lưu ý pháp lý hợp đồng khi chậm trả lời.

## 4. Lưu ý nghiệp vụ

RFI là văn bản trao đổi kỹ thuật trong quá trình thực hiện hợp đồng, nhưng thường **không thay thế** thông báo phát sinh hay thông báo chậm tiến độ theo điều khoản hợp đồng. Mọi phiếu có yếu tố chi phí hoặc tiến độ cần người có thẩm quyền xem xét trước khi phát hành.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `rfi-drafting`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
