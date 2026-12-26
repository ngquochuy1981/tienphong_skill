---
name: xd-phan-tich-cham-tien-do
description: >-
  Dùng khi cần lập thuyết minh phân tích ảnh hưởng chậm tiến độ (TIA) hoặc hồ sơ đề nghị
  gia hạn thời gian thi công (EOT): sự kiện gây chậm, chứng từ lưu trữ, nhánh công việc
  phát sinh chèn vào tiến độ, tác động tới đường găng và ngày hoàn thành, chậm tiến độ
  đồng thời (concurrency) và biện pháp giảm thiểu.
---

# Thuyết minh phân tích chậm tiến độ và gia hạn (`xd-phan-tich-cham-tien-do`)

Trình bày rõ ràng kết quả phân tích tác động thời gian (TIA) để phục vụ hồ sơ gia hạn tiến độ (EOT), giúp người thẩm tra lần theo logic từ sự kiện gây chậm đến mốc hoàn thành mới mà không cần tự đoán.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (không tự bịa ngày, số ngày chậm, mối liên kết logic hay chứng từ):

- **Sự kiện gây chậm:** Nội dung, ngày bắt đầu/kết thúc, nguyên nhân.
- **Căn cứ hợp đồng:** Điều khoản gia hạn thời gian và phương pháp phân tích được thống nhất (nếu có).
- **Thông báo đã gửi:** Số hiệu và ngày gửi các công văn thông báo trước đó.
- **Tiến độ làm gốc:** Bản tiến độ được duyệt/cập nhật ngay trước khi xảy ra sự kiện (đường găng, dự trữ thời gian của các công tác liên quan).
- **Nhánh công việc sự kiện (`fragnet`):** Tên các công tác mô phỏng sự kiện và vị trí nối vào mạng tiến độ.
- **Kết quả từ phần mềm tiến độ:** Ngày hoàn thành trước và sau khi chèn sự kiện (do kỹ sư tiến độ chạy bằng MS Project/Primavera).
- **Chứng từ đối chứng:** Nhật ký thi công, RFI, chỉ thị công trường, công văn, ảnh, dữ liệu thời tiết.
- **Chậm tiến độ đồng thời:** Các lỗi/chậm trễ của chính nhà thầu xảy ra cùng giai đoạn (nếu có).
- **Biện pháp giảm thiểu** đã triển khai.

## 2. Quy trình lập thuyết minh

1. **Không tự chạy mô phỏng tiến độ hay bịa số ngày chậm.** Skill này tổng hợp và kiểm tra tính nhất quán từ kết quả phần mềm tiến độ do kỹ sư cung cấp.
2. Trình bày theo đúng thứ tự:
   - **Tóm tắt** (tối đa 3 câu): sự kiện, số ngày đề nghị gia hạn, mốc hoàn thành mới.
   - **Căn cứ hợp đồng** và danh sách thông báo đã gửi.
   - **Diễn biến theo ngày**, mỗi sự kiện gắn kèm mã chứng từ gốc.
   - **Phương pháp phân tích:** chọn tiến độ gốc nào, vì sao, cách dựng nhánh công việc sự kiện.
   - **Tác động:** ngày hoàn thành trước/sau, đường găng đi qua sự kiện, lượng thời gian dự trữ bị tiêu hao.
   - **Chậm tiến độ đồng thời** (nêu trung thực nếu có) và tác động tương ứng.
   - **Biện pháp giảm thiểu** đã thực hiện.
   - **Kiến nghị gia hạn** (phần chi phí liên quan tách riêng để theo dõi theo hợp đồng).
3. Kiểm tra logic và cảnh báo ngay nếu có mâu thuẫn: công việc không nằm trên đường găng nhưng vẫn đề nghị gia hạn; số ngày xin gia hạn dài hơn thời gian sự kiện mà không giải thích; ngày tháng thiếu chứng từ; khoảng trống chậm gửi thông báo.
4. Diễn giải rõ thuật ngữ tiến độ (đường găng, dự trữ toàn phần, fragnet) ngay lần đầu dùng.

## 3. Lưu ý nghiệp vụ & xuất bản

- Hồ sơ gia hạn tiến độ cần được kỹ sư tiến độ và bộ phận hợp đồng/lãnh đạo rà soát trước khi trình chủ đầu tư.
- Đối chiếu thêm dữ liệu thực tế tại `xd-tien-do` và `xd-nhat-ky-cong-trinh`.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.docx`/`.pdf` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `delay-time-impact-narrative`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
