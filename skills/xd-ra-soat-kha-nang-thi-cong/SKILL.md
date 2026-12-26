---
name: xd-ra-soat-kha-nang-thi-cong
description: >-
  Dùng khi cần rà soát hồ sơ thiết kế, bản vẽ dưới góc nhìn kỹ sư thi công (constructability
  review): liệt kê các rủi ro khó thi công xếp theo mức độ tốn kém nếu phát hiện muộn, bộ
  môn chịu ảnh hưởng và câu hỏi cụ thể cần chốt trước khi đấu thầu hoặc triển khai.
---

# Rà soát khả năng thi công của hồ sơ thiết kế (`xd-ra-soat-kha-nang-thi-cong`)

Soát bản vẽ thiết kế như một chỉ huy trưởng công trường dày dạn kinh nghiệm để phát hiện các chi tiết khó làm, vướng mặt bằng hoặc thiếu thông tin phối hợp trước khi bước vào thi công.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (không tự bịa kích thước, chi tiết hay điều kiện đất; thiếu ghi `[cần xác nhận]`):

- **Công trình:** Loại công trình và quy mô sơ bộ.
- **Kết cấu:** Giải pháp móng, khung, sàn, vật liệu chính.
- **Bao che:** Mặt dựng, mái, hệ cửa và cách liên kết.
- **Mặt bằng hiện trạng:** Công trình lân cận, lối vào, địa chất, hạ tầng kỹ thuật ngầm/nổi.
- **Tiến độ & phân kỳ:** Mốc khởi công, hoàn thành, khu vực đang sử dụng.
- **Tổ chức thi công:** Vị trí cẩu, bãi tập kết, giờ thi công.

Nếu người dùng gửi kèm bản vẽ hoặc chỉ dẫn kỹ thuật, đọc trước rồi chỉ hỏi phần còn thiếu.

## 2. Quy trình rà soát

1. Đi theo đúng trình tự thi công: công tác chuẩn bị → ngầm/móng → thân/khung → bao che → cơ điện âm/treo → hoàn thiện → chạy thử. Ở từng bước, đặt câu hỏi thực tế mà tổ trưởng/nhà chế tạo sẽ vướng.
2. Với mỗi vấn đề tìm thấy, ghi đủ 4 ý:
   - Mô tả ngắn 1 câu kèm số hiệu bản vẽ/chi tiết (nếu có).
   - Bộ môn / nhà thầu chịu ảnh hưởng.
   - Hậu quả nếu bỏ sót (chi phí, tiến độ, an toàn, chất lượng).
   - Câu hỏi cụ thể để giải quyết và bên phải trả lời.
3. **Xếp hạng theo mức độ tốn kém nếu phát hiện muộn** (nặng nhất lên đầu).
4. Kết thúc bằng 3 điểm cần kiểm tra sâu ở mức bản vẽ shop drawing hoặc chế tạo.
5. Không viết lời khuyên sáo rỗng kiểu "cần phối hợp MEP"; tìm được đúng 6 vấn đề thật thì ghi đúng 6 vấn đề và nêu rõ cần thêm tài liệu nào để soát sâu hơn.

## 3. Lưu ý nghiệp vụ & xuất bản

- Kết quả này là danh sách câu hỏi/rủi ro phục vụ họp phối hợp, không thay thế công tác thẩm tra thiết kế.
- Các vấn đề cần giải đáp chính thức có thể chuyển sang lập phiếu RFI qua skill `xd-phieu-lam-ro-rfi`.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.docx`/`.xlsx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `constructability-risk-review`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
