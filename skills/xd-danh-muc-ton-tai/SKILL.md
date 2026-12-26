---
name: xd-danh-muc-ton-tai
description: >-
  Dùng khi cần lập danh mục tồn tại, khiếm khuyết (punch list / snag list) từ ảnh chụp
  hiện trường, ghi chú đi kiểm tra hoặc bản ghi âm: mỗi lỗi một dòng kèm vị trí cụ thể,
  nhà thầu/hạng mục phụ trách, mô tả hiện trạng và tiêu chí đạt, mức độ ưu tiên A/B/C và
  tham chiếu ảnh để phát hành và theo dõi khắc phục.
---

# Danh mục tồn tại / khiếm khuyết hiện trường (`xd-danh-muc-ton-tai`)

Chuyển ảnh chụp và ghi chú sau buổi đi kiểm tra hiện trường thành danh sách tồn tại rõ ràng để từng nhà thầu/tổ đội nhận việc xử lý ngay, không phải gọi hỏi lại vị trí hay yêu cầu sửa chữa.

## 1. Thông tin cần thu thập

Làm từ dữ liệu người dùng gửi (ảnh, chú thích, ghi chú thô, mặt bằng đánh dấu), rồi hỏi gọn những mục thiếu:

- **Dự án và khu vực kiểm tra:** Công trình, tầng, phòng hoặc trục cột đã đi kiểm tra.
- **Ảnh / ghi chú:** Tốt nhất mỗi lỗi một ảnh kèm vị trí nếu ảnh không thể hiện rõ phòng/trục.
- **Danh sách nhà thầu / tổ đội:** Để phân đúng đơn vị chịu trách nhiệm xử lý.
- **Giai đoạn kiểm tra:** Tiền nghiệm thu bàn giao, kiểm tra chốt lỗi cuối hay giai đoạn bảo hành.
- **Biểu mẫu của dự án (nếu có).**

## 2. Quy trình lập danh mục

1. **Mỗi lỗi một dòng riêng.** Tách các ghi chú gom chung (như "cửa tầng 3 cần chỉnh lại") thành từng dòng cụ thể, hoặc đánh dấu `[cần xác nhận vị trí]`.
2. Phân tích ảnh theo skill `xd-hinh-anh`: chỉ mô tả đúng những gì nhìn thấy. Ảnh mờ hoặc không rõ lỗi thì ghi chú rõ, không suy đoán kích thước hay nguyên nhân ẩn.
3. Mỗi dòng gồm đủ thông tin: `STT/Mã lỗi` | `Vị trí (tầng, phòng, trục)` | `Đơn vị phụ trách` | `Mô tả lỗi & yêu cầu hoàn thiện` | `Ưu tiên` | `Mã ảnh` | `Hạn xử lý` | `Trạng thái`.
   - Cách viết mô tả: **hiện trạng lỗi + trạng thái đạt yêu cầu** (ví dụ: *"Cửa D3.14 cạ khuôn trên. Chỉnh bản lề để đóng mở nhẹ nhàng, khe hở đều."*).
4. Phân mức ưu tiên (hoặc theo thang riêng của dự án):
   - **A:** Ảnh hưởng an toàn, PCCC, an ninh, chống thấm/thời tiết hoặc cản trở bàn giao.
   - **B:** Lỗi ảnh hưởng công năng sử dụng.
   - **C:** Lỗi thẩm mỹ/hoàn thiện bề mặt.
5. Sắp xếp theo **đơn vị phụ trách**, sau đó theo **vị trí**; cuối bảng thống kê số lượng lỗi theo từng đơn vị và mức ưu tiên.
6. Tách riêng các điểm nghi ngờ là **vướng mắc thiết kế/chỉ dẫn** thay vì lỗi thi công để chuyển sang lập phiếu RFI (skill `xd-phieu-lam-ro-rfi`).

## 3. Lưu ý nghiệp vụ & xuất bản

- Danh mục tồn tại là căn cứ quan trọng khi xét nghiệm thu hoàn thành và giữ tiền bảo hành; người đi kiểm tra phải rà soát lại từng dòng với ảnh gốc trước khi phát hành.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx` hoặc `.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `punch-list-from-photos`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
