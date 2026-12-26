---
name: xd-bien-ban-hop
description: >-
  Dùng khi cần lập biên bản họp xây dựng (họp giao ban công trường, họp với chủ đầu tư,
  họp phối hợp thiết kế, họp nhà thầu phụ) từ ghi chú hoặc bản gỡ băng: tách rõ quyết định,
  đầu việc, thông tin báo cáo và nội dung chưa chốt; kèm bảng theo dõi đầu việc nối tiếp
  các mục tồn đọng từ cuộc họp trước.
---

# Biên bản họp và bảng theo dõi đầu việc (`xd-bien-ban-hop`)

Chuyển ghi chú thô hoặc bản gỡ băng cuộc họp thành biên bản rõ ràng, tách bạch quyết định với thảo luận, và giữ nguyên các đầu việc còn mở từ kỳ họp trước để không bị trôi việc.

## 1. Thông tin cần thu thập

Bắt đầu từ nội dung người dùng gửi, rồi hỏi gọn những thông tin còn thiếu trong một lượt:

- **Ghi chú / bản gỡ băng:** Ghi tay, tin nhắn, tóm tắt ghi âm hoặc bản xuất từ Teams/Zoom.
- **Thông tin cuộc họp:** Tên dự án, loại cuộc họp, lần họp số mấy, ngày giờ, địa điểm, thành phần tham dự và đơn vị.
- **Bảng đầu việc kỳ trước:** Danh sách mục còn tồn đọng để chuyển tiếp sang biên bản mới.
- **Quy ước đánh số (nếu có):** Ví dụ `12.3` nghĩa là cuộc họp lần 12, mục 3.

## 2. Quy trình lập biên bản

1. Đọc toàn bộ ghi chú trước khi viết và phân thành 4 loại:
   - **Quyết định:** Nội dung đã được thống nhất bởi người có thẩm quyền.
   - **Đầu việc:** Công việc cụ thể ai đó phải thực hiện.
   - **Thông tin:** Nội dung báo cáo tiến độ/hiện trạng, không phát sinh việc mới.
   - **Chưa chốt:** Đã bàn nhưng chưa thống nhất được hướng xử lý.
2. Ghi từng đầu việc gồm: `Số hiệu` | `Nội dung (bắt đầu bằng động từ)` | `Người chịu trách nhiệm (ghi tên cụ thể, không ghi "tất cả" hay "TBD")` | `Hạn hoàn thành`. Nếu ghi chú không có tên người hoặc ngày thì ghi `[chưa rõ người]` / `[chưa rõ hạn]`, không tự gán.
3. Chuyển tiếp **toàn bộ đầu việc còn mở** từ kỳ trước giữ nguyên số hiệu gốc, cập nhật trạng thái: `Đang thực hiện` / `Đã đóng (ghi ngày và kết quả)` / `Quá hạn`.
4. Trình bày nội dung cuộc họp theo đúng mục chương trình. Viết ngắn gọn, tập trung vào kết luận và hành động; chỉ ghi lại ý kiến khác biệt khi ảnh hưởng đến hồ sơ dự án và giữ giọng trung lập.
5. Đánh dấu riêng mọi phát biểu mang tính chỉ đạo thay đổi thiết kế hoặc phát sinh (ví dụ "cứ làm trước rồi tính sau") để người dùng quyết định có cần lập văn bản xác nhận chính thức theo hợp đồng hay không.
6. Kết thúc bằng bảng tổng hợp đầu việc gọn gàng để copy thẳng vào file theo dõi.

## 3. Lưu ý nghiệp vụ & xuất bản

- Biên bản họp là hồ sơ lưu của dự án và có thể được viện dẫn khi xử lý vướng mắc hợp đồng; nên gửi các bên xác nhận nội dung.
- Các chỉ đạo làm thay đổi chi phí/tiến độ trong cuộc họp vẫn cần được cụ thể hóa bằng văn bản đúng thủ tục hợp đồng.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `meeting-minutes-and-action-log`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
