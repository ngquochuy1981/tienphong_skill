---
name: xd-ke-hoach-kiem-tra-itp
description: >-
  Dùng khi cần lập kế hoạch kiểm tra và thí nghiệm (ITP, kế hoạch QA/QC, bảng điểm dừng
  nghiệm thu) cho một công tác hoặc gói thầu thi công: liệt kê trình tự thi công, nội dung
  kiểm tra/thí nghiệm, nguồn tiêu chuẩn nghiệm thu, tần suất, hồ sơ phải lập và các điểm
  dừng H/W/R/S của nhà thầu, TVGS, thiết kế, chủ đầu tư.
---

# Kế hoạch kiểm tra và thí nghiệm – ITP (`xd-ke-hoach-kiem-tra-itp`)

Lập kế hoạch kiểm tra và thí nghiệm (ITP) sắp xếp theo đúng trình tự thi công ngoài hiện trường, gom toàn bộ yêu cầu kiểm tra/thí nghiệm đang nằm rải rác trong chỉ dẫn kỹ thuật, bản vẽ và tiêu chuẩn về một bảng thống nhất để biết rõ ai ký gì trước khi chuyển bước.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục người dùng chưa cung cấp (có đến đâu làm đến đó, không tự điền giá trị nghiệm thu không có nguồn):

- **Công tác hoặc gói thầu:** Tên hạng mục và trình tự thi công thực tế.
- **Chỉ dẫn kỹ thuật / thuyết minh:** Các mục về chất lượng, thí nghiệm và sai số cho phép.
- **Bản vẽ thiết kế:** Các chi tiết có yêu cầu kiểm tra trọng yếu (kèm số hiệu và phiên bản).
- **Các bên tham gia:** Nhà thầu chính, thầu phụ, TVGS, tư vấn thiết kế, chủ đầu tư, phòng thí nghiệm LAS-XD, cơ quan chuyên môn.
- **Biểu mẫu ITP của dự án (nếu có):** Hệ ký hiệu điểm kiểm tra đang áp dụng (`H`, `W`, `R`, `S`).

## 2. Quy trình lập bảng ITP

1. Liệt kê các bước theo đúng trình tự từ lúc vật liệu về công trường đến khi nghiệm thu hoàn thành công tác.
2. Với mỗi bước, ghi rõ:
   - Nội dung kiểm tra hoặc thí nghiệm.
   - Tiêu chí nghiệm thu và **nguồn dẫn** (điều khoản chỉ dẫn kỹ thuật, bản vẽ, tiêu chuẩn TCVN/QCVN hoặc catalogue nhà sản xuất).
   - Tần suất kiểm tra / lấy mẫu.
   - Hồ sơ, biên bản tạo ra.
   - Loại điểm kiểm tra cho từng bên:
     - **H (Hold – Điểm dừng bắt buộc):** Dừng thi công, chỉ làm tiếp khi đã ký giải tỏa.
     - **W (Witness – Chứng kiến):** Báo trước đúng thời hạn, bên liên quan có thể có mặt chứng kiến.
     - **R (Review – Xem xét hồ sơ):** Kiểm tra chứng chỉ, kết quả thí nghiệm, biên bản nội bộ.
     - **S (Surveillance – Giám sát thường xuyên):** Kiểm tra ngẫu nhiên hoặc định kỳ trong quá trình làm.
3. Đặt **điểm H** ngay trước các công việc sẽ bị che khuất hoặc không thể sửa lại sau khi làm (trước khi đổ bê tông, trước khi lấp đất, trước khi đóng trần, trước khi đóng điện/thử áp).
4. Chỗ nào chưa có chỉ dẫn kỹ thuật hoặc tiêu chuẩn trong hồ sơ thì ghi `[cần đối chiếu chỉ dẫn kỹ thuật / TCVN]`, không tự ghi con số điển hình.
5. Cuối bảng, tổng hợp danh mục hồ sơ chất lượng phải gom cho hồ sơ hoàn thành và thời hạn báo trước đối với từng điểm **H**, **W**.

## 3. Lưu ý nghiệp vụ & xuất bản

- Căn cứ pháp lý, tiêu chuẩn TCVN/QCVN phải tra qua skill `xd-thu-vien-phap-ly`, không viện dẫn theo trí nhớ.
- Bản thảo ITP phải được các bên thống nhất trước khi áp dụng; người ký giải tỏa điểm **H** phải có đúng thẩm quyền theo hợp đồng và quy định.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất báo cáo bằng `python -m core_engines md2xlsx` hoặc `md2docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `inspection-and-test-plan`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
