---
name: xd-tham-tra-trinh-duyet
description: >-
  Dùng khi cần kiểm tra, thẩm tra hồ sơ trình duyệt (vật liệu, thiết bị, shop drawing,
  catalogue, mẫu thử, báo cáo thí nghiệm) đối chiếu với chỉ dẫn kỹ thuật và bản vẽ thiết kế:
  lập bảng đối chiếu đạt/không đạt/chưa thể hiện, phát hiện thay đổi chủng loại chưa khai báo,
  đề xuất trạng thái phê duyệt và viết nhận xét gửi trả nhà thầu.
---

# Thẩm tra hồ sơ trình duyệt (`xd-tham-tra-trinh-duyet`)

Kiểm tra hồ sơ trình duyệt vật liệu, thiết bị hoặc bản vẽ thi công (shop drawing) trước khi cho phép đặt hàng hoặc thi công. Cần soi kỹ những mục nhà thầu ghi tắt "theo đúng thiết kế" vì thay đổi chủng loại ngầm thường nằm ở đó.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt nếu còn thiếu (không tự kết luận yêu cầu kỹ thuật khi chưa có văn bản gốc):

- **Hồ sơ trình duyệt:** File đính kèm (catalogue, datasheet, shop drawing, chứng chỉ CO/CQ, kết quả thí nghiệm), mã hồ sơ và lần trình (`Rev`).
- **Chỉ dẫn kỹ thuật:** Các điều khoản về vật liệu, tính năng kỹ thuật và yêu cầu hồ sơ trình duyệt.
- **Bản vẽ thiết kế:** Các bản vẽ và chi tiết liên quan kèm phiên bản mới nhất.
- **Vai trò người kiểm tra:** Nhà thầu tự soát trước khi trình hay TVGS/Thiết kế thẩm tra để chấp thuận.
- **Ý kiến lần trước:** Nếu là hồ sơ trình lại, đính kèm danh sách nhận xét cũ.

## 2. Quy trình kiểm tra

1. Lập bảng đối chiếu từng yêu cầu trong chỉ dẫn kỹ thuật: mỗi dòng một tiêu chí (chủng loại, tiêu chuẩn áp dụng, thông số kỹ thuật, kích thước, hoàn thiện, bảo hành, thành phần hồ sơ). Cột gồm: `Yêu cầu & nguồn` | `Nội dung hồ sơ trình` | `Trang tham chiếu` | `Đánh giá` (`Đạt` / `Sai lệch` / `Chưa thể hiện`).
2. Kiểm tra đủ thành phần hồ sơ theo yêu cầu hợp đồng/chỉ dẫn (catalogue, bản vẽ triển khai, mẫu, CO/CQ, chứng nhận hợp quy, thuyết minh tính toán, cam kết bảo hành).
3. Đối chiếu với bản vẽ thiết kế: kích thước, liên kết với hạng mục liền kề, lỗ chờ, khoảng hở lắp đặt và bảo trì.
4. Liệt kê tách riêng toàn bộ **sai lệch**, đặc biệt đánh dấu rõ những **thay đổi chủng loại/thông số không được nhà thầu khai báo**.
5. Nếu là hồ sơ trình lại, kiểm tra từng nhận xét vòng trước đã được xử lý triệt để hay chưa.
6. Đề xuất trạng thái phê duyệt theo quy ước dự án (`Chấp thuận` / `Chấp thuận có điều kiện` / `Chỉnh sửa và trình lại` / `Không chấp thuận`) và viết danh sách ý kiến đánh số, dẫn rõ điều khoản chỉ dẫn/bản vẽ và yêu cầu hành động cụ thể.
7. Tuyệt đối không ghi "Đạt" cho thông số kỹ thuật không có tài liệu chứng minh trong hồ sơ; ghi rõ `Chưa thể hiện`.

## 3. Lưu ý nghiệp vụ & xuất bản

- Ghi rõ nhận xét nào là lỗi cần sửa và nhận xét nào làm thay đổi yêu cầu thiết kế (có khả năng phát sinh chi phí/tiến độ) để chủ đầu tư và bộ phận hợp đồng xem xét.
- Việc TVGS/Thiết kế xem xét hồ sơ trình duyệt không miễn trừ trách nhiệm tuân thủ hợp đồng của nhà thầu; người có thẩm quyền kiểm tra lại toàn bộ ý kiến trước khi ký phát hành.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.docx`/`.pdf` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `submittal-review`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
