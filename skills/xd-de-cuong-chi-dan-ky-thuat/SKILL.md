---
name: xd-de-cuong-chi-dan-ky-thuat
description: >-
  Dùng khi cần lập đề cương một mục chỉ dẫn kỹ thuật thi công theo cấu trúc 3 phần
  (Quy định chung, Vật liệu/Sản phẩm, Thi công): nêu rõ nội dung từng điều khoản cần
  chốt, đánh dấu chỗ cần thiết kế quyết định, đối chiếu quy chuẩn Việt Nam và phối hợp
  giữa các bộ môn mà không tự bịa mã vật liệu hay giá trị thí nghiệm.
---

# Đề cương chỉ dẫn kỹ thuật (`xd-de-cuong-chi-dan-ky-thuat`)

Dựng khung đề cương một mục chỉ dẫn kỹ thuật theo cấu trúc chuẩn để kỹ sư dễ chỉnh sửa hoàn thiện thay vì bắt đầu từ trang trắng, đồng thời đảm bảo không bịa thông số hay tiêu chuẩn.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (không tự bịa tên sản phẩm, số hiệu tiêu chuẩn hay trị số thử nghiệm):

- **Hạng mục / hệ thống** cần viết chỉ dẫn và bộ môn phụ trách.
- **Loại công trình và địa điểm.**
- **Vật liệu / sản phẩm** đã chọn hoặc còn để mở.
- **Yêu cầu tính năng:** Chống cháy, cách âm, cách nhiệt, chịu lực, độ bền...
- **Tiêu chuẩn / phép thử** thiết kế đã chỉ định (nếu có).
- **Yêu cầu thi công và nghiệm thu.**
- **Phần loại trừ** đã nêu ở mục khác.

## 2. Quy trình lập đề cương

1. Dựng cấu trúc 3 phần rõ ràng (hoặc theo hệ đánh số riêng của dự án):
   - **Phần 1 – Quy định chung:** Phạm vi, tài liệu viện dẫn, hồ sơ trình duyệt, bảo quản, điều kiện môi trường, bảo hành.
   - **Phần 2 – Vật liệu / Sản phẩm:** Chủng loại, phụ kiện, thông số kỹ thuật, gia công chế tạo.
   - **Phần 3 – Thi công & Nghiệm thu:** Chuẩn bị bề mặt, lắp đặt, thí nghiệm hiện trường, bảo vệ thành phẩm, tiêu chí nghiệm thu.
2. Dưới mỗi điều khoản, viết 1 dòng ngắn nêu rõ **điều khoản đó phải quyết định nội dung gì**.
3. Gắn nhãn phân loại rõ ràng:
   - `[thiết kế chốt]` — yêu cầu kỹ thuật phải do đơn vị thiết kế quyết định.
   - `[đối chiếu QCVN/TCVN]` — mục phải kiểm chứng lại theo quy chuẩn/tiêu chuẩn Việt Nam hiện hành (tra qua skill `xd-thu-vien-phap-ly`).
   - `[phối hợp bộ môn]` — điểm giao cắt với mục chỉ dẫn khác (ghi rõ tên mục).
4. Chỗ chưa có tên vật liệu, tiêu chuẩn hoặc trị số thì để trống dạng `[số hiệu tiêu chuẩn]` / `[giá trị yêu cầu]`, tuyệt đối không tự điền.
5. Cuối đề cương, liệt kê danh mục hồ sơ trình duyệt cần yêu cầu cho mục này (có thể nối tiếp sang skill `xd-so-theo-doi-trinh-duyet`).

## 3. Lưu ý nghiệp vụ & xuất bản

- Chỉ dẫn kỹ thuật là tài liệu hợp đồng; mọi tiêu chuẩn và chỉ tiêu phải do kỹ sư chủ trì kiểm chứng trước khi phát hành.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `specification-section-draft`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
