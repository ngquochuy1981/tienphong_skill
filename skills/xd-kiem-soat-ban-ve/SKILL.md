---
name: xd-kiem-soat-ban-ve
description: >-
  Dùng khi tiếp nhận đợt phát hành bản vẽ mới hoặc cần rà soát, đối chiếu hồ sơ bản vẽ
  với danh mục bản vẽ hiện hành: kiểm tra khung tên, ký hiệu và ngày sửa đổi, đám mây
  sửa đổi, bản vẽ bị thay thế cần thu hồi, bản vẽ thiếu/dư và trạng thái phát hành
  (thi công, tham khảo, sơ bộ).
---

# Kiểm soát phiên bản và thay đổi bản vẽ (`xd-kiem-soat-ban-ve`)

Đối chiếu đợt phát hành bản vẽ mới với danh mục bản vẽ đang dùng ngoài công trường để phát hiện bản vẽ lỗi thời, bản vẽ thiếu hoặc thay đổi không được ghi rõ trước khi phát xuống tổ đội thi công.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có:

- **Đợt phát hành mới:** File bản vẽ PDF, phiếu giao nhận hồ sơ hoặc bảng danh sách số hiệu, tên bản vẽ, phiên bản và trạng thái.
- **Danh mục bản vẽ hiện hành:** Bản danh mục đang theo dõi hoặc đợt phát hành liền trước.
- **Quy ước dự án:** Cách đánh số bản vẽ, ký hiệu sửa đổi (`Rev 0`, `Rev A`, `P1`, `C1`...) và mã trạng thái (`Để thi công`, `Tham khảo`, `Sơ bộ`, `Mời thầu`).

## 2. Quy trình kiểm tra

1. Đọc khung tên từng tờ bản vẽ (nếu có PDF): số hiệu, tên bản vẽ, phiên bản, ngày phát hành, trạng thái và bảng lịch sử sửa đổi. Tờ nào mờ hoặc không đọc được khung tên thì báo rõ, không suy đoán.
2. Đối chiếu đợt mới với danh mục hiện hành để phân loại từng tờ:
   - Bản vẽ có phiên bản sửa đổi mới.
   - Bản vẽ có trong danh mục nhưng **thiếu** ở đợt mới (bị bỏ sót hay đã hủy?).
   - Bản vẽ **mới bổ sung** chưa có trong danh mục.
   - Bản vẽ phát hành lại cùng phiên bản (kiểm tra xem có thay đổi nội dung mà quên nâng ký hiệu `Rev` hay không).
   - Phiên bản bị nhảy cóc hoặc lùi ngược.
3. Kiểm tra tính nhất quán trong từng khung tên: ký hiệu `Rev` ở khung tên có khớp dòng cuối bảng lịch sử sửa đổi không; ngày mới có sớm hơn ngày cũ không; trạng thái bản vẽ đã đủ điều kiện **thi công** chưa.
4. Với mỗi bản vẽ sửa đổi mới, ghi lại mô tả nội dung sửa đổi và kiểm tra có đám mây sửa đổi (revision cloud) trên bản vẽ không. Phiên bản mới mà không có mây sửa đổi hoặc ghi chung chung ("cập nhật chung") thì phải đưa vào danh sách yêu cầu làm rõ.
5. Xuất đủ 3 phần:
   - Các dòng cập nhật cho danh mục bản vẽ.
   - Danh sách bản vẽ cũ **bị thay thế** cần thu hồi khỏi hiện trường.
   - Danh sách câu hỏi gửi tư vấn thiết kế / quản lý hồ sơ.

## 3. Lưu ý nghiệp vụ & xuất bản

- Ghi nhận rõ những thay đổi trên bản vẽ có khả năng làm phát sinh khối lượng, chi phí hoặc ảnh hưởng tiến độ để chuyển bộ phận hợp đồng/dự toán đánh giá.
- Cán bộ quản lý hồ sơ phải đối chiếu lại kết quả với bản vẽ gốc trước khi phát hành ra công trường.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx`/`.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `drawing-revision-check`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
