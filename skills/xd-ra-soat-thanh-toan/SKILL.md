---
name: xd-ra-soat-thanh-toan
description: >-
  Dùng khi cần kiểm tra, rà soát hồ sơ thanh toán hoặc đề nghị thanh toán khối lượng theo
  đợt (của nhà thầu gửi chủ đầu tư hoặc nhà thầu phụ): kiểm tra lại số học, phần trăm hoàn
  thành so với kỳ trước, tiền giữ lại bảo hành, vật tư tập kết, hạng mục phát sinh và dấu
  hiệu thanh toán vượt khối lượng thực tế trước khi ký xác nhận.
---

# Rà soát hồ sơ thanh toán (`xd-ra-soat-thanh-toan`)

Kiểm tra hồ sơ thanh toán theo đợt trước khi trình ký hoặc xác nhận giá trị. Các sai sót hay gặp nhất nằm ở cộng trừ nhầm, số liệu lũy kế kỳ trước không khớp giấy chứng nhận cũ và khai vượt tiến độ thực tế.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có:

- **Hồ sơ đề nghị thanh toán:** Bảng giá trị hợp đồng, lũy kế kỳ trước, thực hiện kỳ này, vật tư tập kết (tốt nhất ở dạng `.csv` hoặc bảng tính).
- **Xác nhận thanh toán kỳ trước:** Giá trị đã được duyệt kỳ liền trước (chi tiết từng dòng nếu có).
- **Tỷ lệ giữ lại bảo hành:** Phần trăm giữ lại và có áp dụng cho vật tư tập kết hay không.
- **Hồ sơ phát sinh:** Các phụ lục/thay đổi đã được phê duyệt và giá trị tương ứng.
- **Bằng chứng tiến độ:** Nhật ký thi công, biên bản nghiệm thu, ảnh hiện trường hoặc tỷ lệ hoàn thành TVGS đánh giá.
- **Vai trò người kiểm tra:** Bên trả/duyệt (TVGS, chủ đầu tư) hay bên đề nghị (nhà thầu tự soát trước khi gửi).

## 2. Quy trình kiểm tra

1. Nếu dữ liệu đã ở dạng `.csv` theo mẫu [templates/bang-thanh-toan.csv](templates/bang-thanh-toan.csv), chạy script kiểm tra số học đi kèm:
   ```powershell
   py -3 scripts\check_pay_app.py bang-thanh-toan.csv --retention 5
   ```
   Script sẽ tính lại giá trị lũy kế, tỷ lệ `%`, phần còn lại và tiền giữ lại; đánh dấu dòng vượt `100%`, dòng lệch lũy kế kỳ trước, số âm và sai lệch phép cộng.
2. Sau khi soát xong số học, kiểm tra tiếp các yếu tố nghiệp vụ script không tự thấy được:
   - **Dồn giá trị đầu kỳ:** Các mục chi phí chung, huy động, lán trại bị đề nghị cao hơn tỷ lệ thực tế.
   - **Khối lượng / tỷ lệ hoàn thành:** Đối chiếu từng mục với nhật ký và biên bản nghiệm thu.
   - **Vật tư tập kết:** Đã có đủ chứng từ giao hàng, bảo hiểm/lưu kho và hợp đồng có cho phép thanh toán vật tư chưa.
   - **Phát sinh:** Có mục phát sinh nào đưa vào thanh toán trước khi được duyệt, hoặc đã duyệt nhưng chưa thanh toán không.
   - **Khấu trừ tạm ứng và giữ lại bảo hành:** Áp dụng đúng cơ sở tính theo hợp đồng.
3. Tổng hợp bảng phát hiện gồm: `Mục` | `Vấn đề` | `Giá trị liên quan` | `Chứng từ cần bổ sung`. Tách rõ lỗi số học (bắt buộc sửa) và chênh lệch đánh giá tiến độ (cần chứng minh).
4. Soạn ngắn ghi chú yêu cầu bổ sung (nếu là bên duyệt) hoặc danh sách điểm cần sửa trước khi trình (nếu là bên đề nghị).

## 3. Tài liệu trong skill

- [scripts/check_pay_app.py](scripts/check_pay_app.py) — Script Python kiểm tra số học bảng thanh toán (chỉ dùng thư viện chuẩn).
- [templates/bang-thanh-toan.csv](templates/bang-thanh-toan.csv) — Mẫu file CSV có sẵn vài lỗi minh họa để chạy thử.

## 4. Lưu ý nghiệp vụ

Thanh toán bị điều chỉnh chặt bởi hợp đồng và quy định pháp luật hiện hành (căn cứ tra qua `xd-thu-vien-phap-ly`). Người có thẩm quyền chịu trách nhiệm cuối cùng khi ký xác nhận thanh toán.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `pay-application-check`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
