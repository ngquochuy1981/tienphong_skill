---
name: xd-bien-phap-thi-cong
description: >-
  Dùng khi cần soạn thảo hoặc rà soát biện pháp thi công (BPTC) cho một công tác cụ thể
  (đào đất, đổ bê tông, lắp dựng kết cấu thép, cẩu lắp, phá dỡ, hoàn thiện...): phạm vi,
  trình tự thi công, nhân lực, máy móc, vật tư, điểm dừng kiểm tra, an toàn lao động,
  bảo vệ môi trường, phương án ứng phó sự cố và ký duyệt.
---

# Biện pháp thi công (`xd-bien-phap-thi-cong`)

Soạn thảo hoặc kiểm tra biện pháp thi công (BPTC) bám đúng thực tế thi công của tổ đội tại công trình, tránh dùng mẫu chung chung chỉ thay mỗi tên công trình.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (không tự bịa tải trọng, sức nâng, số hiệu giấy phép hay chứng chỉ):

- **Hạng mục / công tác:** Nội dung công việc, vị trí, quy mô (khối lượng, cao độ, diện tích).
- **Trình tự thực tế:** Cách tổ đội dự kiến triển khai từng bước ngoài hiện trường.
- **Nhân lực:** Cán bộ phụ trách, số lượng công nhân, chứng chỉ hành nghề/thẻ an toàn bắt buộc.
- **Máy móc và thiết bị:** Thiết bị thi công, giáo thao tác, thiết bị nâng và phụ kiện cẩu.
- **Vật tư:** Vận chuyển, tập kết, bảo quản và hóa chất nguy hiểm (nếu có).
- **Vị trí giao cắt:** Công tác liền kề, đường giao thông, hệ thống kỹ thuật đang vận hành, khu dân cư.
- **Giấy phép và kiểm tra:** Giấy phép thi công, điểm dừng nghiệm thu (ITP), kiểm tra trước/sau khi làm.
- **Đánh giá rủi ro an toàn:** Hồ sơ nhận diện nguy cơ đi kèm (nếu đã lập).
- **Biểu mẫu yêu cầu** của chủ đầu tư / nhà thầu chính (nếu có).

## 2. Quy trình soạn / rà soát

1. Dùng bố cục theo mẫu dự án nếu có; nếu không, dùng các mục: `Phạm vi & căn cứ` → `Vị trí & mặt bằng` → `Tiến độ & giờ làm việc` → `Phân công trách nhiệm & chứng chỉ` → `Máy móc thiết bị` → `Vật tư` → `Trình tự thi công` → `Giấy phép, điểm dừng & kiểm tra` → `An toàn lao động & bảo vệ khu vực xung quanh` → `Kiểm soát môi trường (bụi, ồn, rác thải, tràn dầu)` → `Phương án cứu hộ/khẩn cấp` → `Phổ biến biện pháp & ký duyệt`.
2. Viết **trình tự thi công** thành từng bước đánh số ngắn gọn, rõ người làm và nội dung phải kiểm tra trước khi chuyển sang bước kế tiếp.
3. Dẫn chiếu hồ sơ đánh giá an toàn (hoặc skill `xd-an-toan-lao-dong`) thay vì chép lặp lại dài dòng.
4. Các thông số kỹ thuật bắt buộc (tải trọng nâng, cự ly an toàn, giới hạn gió, mác vật liệu...) nếu chưa có tài liệu gốc thì để trống có đánh dấu `[người phụ trách điền theo catalogue/thiết kế]`.
5. Bắt buộc có **phương án cứu hộ** đối với công tác trên cao, không gian hạn chế hoặc hố đào sâu.
6. Cuối tài liệu có bảng ghi nhận **phổ biến biện pháp**: ai nghe, ai phổ biến, ngày giờ và chữ ký.

## 3. Lưu ý nghiệp vụ & xuất bản

- BPTC là tài liệu an toàn và chất lượng; phải được người có chuyên môn lập, TVGS/chủ đầu tư kiểm tra chấp thuận và phổ biến cho tổ đội trước khi làm.
- Tra căn cứ pháp lý, quy chuẩn QCVN 18:2021/BXD qua skill `xd-thu-vien-phap-ly`.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.docx`/`.pdf` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `method-statement-draft`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
