---
name: xd-so-theo-doi-trinh-duyet
description: >-
  Dùng khi cần đọc chỉ dẫn kỹ thuật để lập sổ theo dõi hồ sơ trình duyệt (submittal
  register) dưới dạng bảng/CSV: liệt kê mọi hồ sơ phải trình theo từng mục, phân loại,
  bên chịu trách nhiệm, luồng duyệt, thời gian chờ đặt hàng/duyệt và tính ngược hạn chót
  nộp để bảo vệ tiến độ.
---

# Lập sổ theo dõi hồ sơ trình duyệt từ chỉ dẫn kỹ thuật (`xd-so-theo-doi-trinh-duyet`)

Trích toàn bộ nghĩa vụ trình duyệt vật liệu, mẫu, shop drawing và chứng chỉ từ chỉ dẫn kỹ thuật thành một bảng theo dõi có mốc hạn nộp rõ ràng để không bị trễ đặt hàng hoặc thiếu hồ sơ khi nghiệm thu.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có:

- **Chỉ dẫn kỹ thuật:** Các mục hoặc toàn bộ tập chỉ dẫn (PDF/Word/Markdown) kèm mã đánh số.
- **Tiến độ thi công:** Ngày bắt đầu lắp đặt dự kiến của từng hạng mục/gói thầu để tính ngược hạn nộp.
- **Thời gian duyệt theo hợp đồng** và khoảng dự phòng cho việc chỉnh sửa, trình lại.
- **Thời gian đặt hàng / gia công giao hàng** (lead time) nếu đã biết.
- **Danh sách nhà thầu phụ** phụ trách từng phần.
- **Mẫu cột sổ theo dõi** của dự án (nếu có).

## 2. Quy trình lập sổ

1. Đọc kỹ mục quy định trình duyệt ở từng chương chỉ dẫn (và cả yêu cầu rải rác ở phần thi công như "trình mẫu dựng thử"). Tách **mỗi yêu cầu thành một dòng riêng**: catalogue/datasheet, shop drawing, mẫu vật liệu, mock-up, thuyết minh tính toán, báo cáo thí nghiệm, chứng chỉ CO/CQ, bảo hành, tài liệu O&M.
2. Mỗi dòng gồm đủ các cột: `Mã mục` | `Điều khoản` | `Nội dung hồ sơ trình` | `Loại` | `Cần để duyệt hay lưu` | `Bên nộp` | `Giai đoạn cần (trước gia công / trước lắp đặt / khi bàn giao)` | `Thời gian giao hàng` | `Hạn chót phải nộp`.
3. Khi có đủ ngày cần hàng trên công trường và các thời gian chờ, tính ngược theo công thức (ghi rõ phép tính):
   - `Hạn chót nộp = Ngày cần tại công trường − Thời gian đặt/giao hàng − Thời gian duyệt − Dự phòng trình lại`
   - Thiếu dữ liệu đầu vào nào thì để trống ô ngày, không tự đoán.
4. Xuất dạng bảng Markdown hoặc `CSV` để dán thẳng vào Excel theo dõi.
5. Liệt kê riêng những chương **không có điều khoản trình duyệt** hoặc **file mờ/không đọc được** để không ai mặc định rằng đã đủ 100%.

## 3. Lưu ý nghiệp vụ & xuất bản

- Sổ theo dõi là công cụ quản lý tiến độ hồ sơ, không thay thế nội dung gốc của chỉ dẫn kỹ thuật; cán bộ hồ sơ phải rà lại với bản gốc trước khi phát hành.
- Khi nhà thầu nộp từng hồ sơ trong sổ, dùng skill `xd-tham-tra-trinh-duyet` để kiểm tra.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `spec-to-submittal-register`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
