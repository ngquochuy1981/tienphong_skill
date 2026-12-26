# Checklist kiểm soát Excel xây dựng (Khối lượng – Đơn giá – Thanh toán – Chi phí)

Tài liệu này lọc và Việt hóa các tiêu chí thực dụng nhất từ bộ [construction-agent-skills-EXthamkhao](https://github.com/tienphong515ibst-create/construction-agent-skills-EXthamkhao) (giấy phép CC BY 4.0), điều chỉnh lại cho công việc rà soát hồ sơ TVGS và bảng tính Excel tại Việt Nam.

> **Nguyên tắc bắt buộc khi dùng:**
> - Không tự bịa khối lượng, đơn giá thị trường hoặc dự báo còn thiếu.
> - Mọi phép kiểm tra số học phải chạy bằng công thức Excel hoặc Python, không nhẩm.
> - Mọi dòng bị loại khỏi phép tính đều phải đếm và ghi rõ lý do (`Tổng dòng vào = Dòng phân tích + Dòng loại trừ`).

---

## 1. Soát bảng bóc tách khối lượng (BOQ / Takeoff)

*Nguồn tham khảo: `takeoff-review-checklist`*

| Nhóm kiểm tra | Nội dung cần soát | Cột nguồn / Bằng chứng cần ghi |
|---|---|---|
| Phiên bản bản vẽ | Bản vẽ dùng để đo bóc có đúng bản phát hành/đã duyệt mới nhất không? Có dùng lẫn bản cũ? | Số hiệu bản vẽ, lần sửa đổi (Rev), ngày phát hành |
| Bẫy tính trùng | Kiểm tra giao cắt giữa các hạng mục (cột/dầm/sàn, tường/lỗ mở cửa, lớp hoàn thiện, phụ kiện lặp). | Sheet + ô tính, chi tiết bản vẽ |
| Bẫy bỏ sót | Hạng mục phụ trợ, biện pháp tạm, nối chồng cốt thép, chống thấm, chênh cốt, hoàn thiện nhỏ. | Đối chiếu danh mục đầu việc / thuyết minh kỹ thuật |
| Quy tắc đo bóc & đơn vị | Xác nhận cách đo khớp chỉ dẫn kỹ thuật/hợp đồng; kiểm tra lẫn đơn vị (`m`, `m²`, `m³`, `tấn`, `kg`, `bộ`). | Điều khoản hợp đồng / ghi chú đầu bảng |
| Số học & hao hụt | Kiểm tra làm tròn, hệ số hao hụt, công thức nhân kích thước; chạy kiểm tra tỷ lệ nhanh (ví dụ diện tích tường/sàn). | Chạy `audit_excel.py` + kiểm tra tỷ lệ |

---

## 2. Kiểm tra tính hợp lý đơn giá & bảng dự toán

*Nguồn tham khảo: `unit-rate-sanity-check`*

- Kiểm tra cơ học trước:
  - Lỗi phép nhân `Khối lượng × Đơn giá ≠ Thành tiền`.
  - Dòng trống, khối lượng hoặc đơn giá bằng `0` nhưng không ghi chú.
  - Công việc giống nhau nhưng dùng khác đơn vị tính.
  - Mô tả công việc bị trùng lặp ở hai dòng.
  - Đơn giá chênh lệch bất thường so với các dòng cùng nhóm mã hiệu và đơn vị.
  - Tỷ trọng các dòng tạm tính/trọn gói chiếm bao nhiêu `%` tổng giá trị.
- Kiểm tra nghiệp vụ:
  - Khối lượng và đơn giá có khớp phạm vi công việc không?
  - Có dòng nào tương tự nhưng tính trên hai cơ sở khác nhau (đã gồm nhân công/vật tư vs. chưa gồm)?
  - **Lưu ý:** Không nhờ AI phán đơn giá "đúng thị trường" — mọi đơn giá phải đối chiếu với hợp đồng, dự toán được duyệt hoặc báo giá thực tế.

---

## 3. Rà soát hồ sơ thanh toán khối lượng hoàn thành

*Nguồn tham khảo: `pay-application-check`*

Lập bảng soát theo 4 cột: **Dòng / Hạng mục | Vấn đề | Giá trị liên quan | Hồ sơ cần bổ sung**.

- **Tính lại toàn bộ số học:**
  - `Lũy kế đến kỳ này = Lũy kế kỳ trước + Thực hiện kỳ này`
  - `Tỷ lệ hoàn thành (%) = Lũy kế đến kỳ này / Giá trị hợp đồng`
  - `Giá trị còn lại = Giá trị hợp đồng − Lũy kế đến kỳ này`
- **Cảnh báo bắt buộc kiểm tra:**
  - Dòng vượt `100%` khối lượng/giá trị hợp đồng.
  - Số `Lũy kế kỳ trước` không khớp với giá trị đã xác nhận ở đợt thanh toán trước.
  - Dòng có giá trị kỳ này bị âm (chưa có giải trình giảm trừ).
  - Tiền giữ lại bảo hành/tạm giữ tính sai cơ sở hoặc sai điều khoản hợp đồng.
  - Đề nghị thanh toán sớm (front-loading) ở các công tác đầu kỳ vượt tiến độ thực tế.
  - Vật tư tập kết tại công trường: có biên bản nghiệm thu/hợp đồng cho phép thanh toán chưa?
  - Khối lượng phát sinh: tách rõ phần **đã ký phụ lục/phê duyệt** và phần **chưa duyệt** (không đưa phần chưa duyệt vào giá trị thanh toán).

---

## 4. Phân tích chi phí / khối lượng bằng Python (đối chiếu sổ sách)

*Nguồn tham khảo: `job-cost-analysis-in-python`*

Mỗi khi viết hoặc chạy script Python phân tích bảng xuất Excel:
1. Kiểm tra tên cột bắt buộc ngay đầu script; nếu mẫu file thay đổi thì dừng và báo rõ.
2. Không âm thầm bỏ qua dòng lỗi/dòng trống — luôn in dòng đối chiếu:
   - `Tổng dòng đầu vào = Số dòng đưa vào phân tích + Số dòng bị loại trừ (kèm lý do)`
3. Giải thích rõ các giả định kế toán/số liệu cần người phụ trách xác nhận (độ trễ cập nhật số liệu, chi phí dở dang, giữ lại bảo hành đã trừ hay chưa).
4. Đặt ngưỡng cảnh báo cụ thể, ví dụ: **đã chi / đã nghiệm thu > 90% kế hoạch nhưng tiến độ thực tế < 80%**.

---

## 5. Theo dõi & dự báo phần việc / chi phí còn lại đến hoàn thành

*Nguồn tham khảo: `cost-to-complete-forecast`*

- Công thức cơ bản cho từng gói/mã công việc:
  - `Giá trị dự kiến khi hoàn thành (EAC) = Đã thực hiện/chi + Còn lại đến hoàn thành`
  - `Chênh lệch = Kế hoạch/Dự toán − EAC`
- 3 cờ cảnh báo cần soi ngay:
  - `Đã cam kết (hợp đồng/đơn hàng) > EAC`.
  - `Đã chi > Đã cam kết` (phát sinh ngoài cam kết).
  - `Chi phí/khối lượng còn lại = 0` trong khi hạng mục chưa nghiệm thu hoàn thành.
- Phần biến động so với kỳ trước: nêu rõ **3 hạng mục biến động lớn nhất** và nguyên nhân.
- Rủi ro và phát sinh chưa phê duyệt phải để bảng riêng, không cộng gộp vào số liệu chính khi chưa có quyết định.

---

## Gợi ý câu lệnh dùng nhanh với bộ Checklist này

- `Dùng mục 1 của 01_Checklist_Kiem_Soat_Excel_Xay_Dung.md để soát file BOQ "<đường dẫn>".`
- `Dùng mục 2 để kiểm tra đơn giá và phép nhân trong file "<đường dẫn>".`
- `Dùng mục 3 để rà bảng thanh toán đợt này "<file_moi>" đối chiếu đợt trước "<file_cu>".`
- `Viết script Python theo nguyên tắc mục 4 để phân tích "<đường dẫn>", nhớ in dòng đối chiếu tổng số dòng.`
