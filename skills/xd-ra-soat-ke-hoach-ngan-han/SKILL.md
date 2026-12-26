---
name: xd-ra-soat-ke-hoach-ngan-han
description: >-
  Dùng khi cần rà soát kế hoạch thi công ngắn hạn 3–6 tuần tới để phát hiện sớm các điểm
  nghẽn trước khi dừng việc: thiết kế, trình duyệt vật tư, vật tư về công trường, nhân lực,
  máy móc, mặt bằng, công tác tiền nhiệm, giấy phép/nghiệm thu và thời tiết; kèm người phụ
  trách, hạn xử lý, dấu hiệu cảnh báo sớm và phương án công việc dự phòng.
---

# Rà soát ràng buộc kế hoạch ngắn hạn (`xd-ra-soat-ke-hoach-ngan-han`)

Kiểm tra kế hoạch thi công 3–6 tuần tới để gỡ vướng trước khi tổ đội ra công trường, thay vì đợi bị dừng việc rồi mới báo cáo chậm tiến độ.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có:

- **Công trình và giai đoạn thi công hiện tại.**
- **Danh sách công việc dự kiến 3–6 tuần tới:** Công tác, khu vực thi công, tổ đội dự kiến.
- **Vướng mắc đang biết:** Mục nào đang chờ gì và trạng thái hiện tại.
- **Nguồn lực:** Nhân lực và thiết bị sẵn có.
- **Thời tiết:** Dự báo và ảnh hưởng mùa mưa/nắng nóng (nếu có).
- **Hồ sơ đang chờ duyệt:** RFI, trình duyệt vật tư, giấy phép, nghiệm thu chưa xong.

## 2. Quy trình rà soát

1. Với mỗi công việc dự kiến, quét lần lượt các nhóm điều kiện bắt buộc:
   - Hồ sơ thiết kế (đã đủ bản vẽ thi công bản mới nhất chưa?).
   - Hồ sơ trình duyệt vật tư / BPTC (đã ký duyệt chưa?).
   - Vật tư trên công trường (đã về kho chưa hay còn đang đặt hàng?).
   - Nhân lực và máy móc thiết bị.
   - Mặt bằng thi công (có sạch, trống và không vướng tổ đội khác không?).
   - Công tác tiền nhiệm (đã nghiệm thu giải tỏa điểm dừng chưa?).
   - Giấy phép và lịch nghiệm thu/thí nghiệm.
   - Điều kiện thời tiết.
2. Với mỗi ràng buộc chưa xong, ghi rõ:
   - **Bằng chứng xác nhận đã giải tỏa:** Phiếu giao hàng, biên bản nghiệm thu, văn bản duyệt... (không chấp nhận lý do chung chung kiểu "nhà cung cấp bảo tuần sau giao").
   - **Người phụ trách & hạn chót phải xong** để không ảnh hưởng ngày bắt đầu.
   - **Dấu hiệu cảnh báo sớm** nếu có nguy cơ trượt hạn.
   - **Công việc dự phòng** cho tổ đội nếu vướng mắc chưa được gỡ kịp.
3. Cuối cùng, lọc riêng danh sách **việc cần xử lý ngay trong tuần này**, sắp xếp theo mức độ gấp.

## 3. Lưu ý nghiệp vụ & xuất bản

- Kết hợp đối chiếu với tiến độ tổng tại skill `xd-tien-do` và biên bản họp giao ban tại `xd-bien-ban-hop`.
- Ngày nghiệm thu, phê duyệt phải xác nhận lại với bên có thẩm quyền (chủ đầu tư, TVGS, thiết kế).
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx`/`.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `lookahead-constraint-sweep`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
