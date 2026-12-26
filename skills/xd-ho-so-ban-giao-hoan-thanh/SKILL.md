---
name: xd-ho-so-ban-giao-hoan-thanh
description: >-
  Dùng khi cần lập checklist hồ sơ hoàn thành công trình, bàn giao đưa vào sử dụng và
  tài liệu vận hành – bảo trì (O&M): bản vẽ hoàn công, chứng chỉ thí nghiệm/kiểm định,
  bảo hành, vật tư dự phòng, đào tạo vận hành, chìa khóa, văn bản chấp thuận cơ quan
  chuyên môn (PCCC, môi trường...) và quyết toán/giữ lại bảo hành.
---

# Checklist hồ sơ hoàn thành và bàn giao (`xd-ho-so-ban-giao-hoan-thanh`)

Tổng hợp đầy đủ danh mục hồ sơ phải bàn giao trước khi kết thúc thi công, phân rõ đơn vị nộp, trạng thái và các mục **bắt buộc phải có** để không bị kẹt nghiệm thu đưa vào sử dụng.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có:

- **Thông tin công trình và mốc thời gian dự kiến bàn giao.**
- **Chỉ dẫn kỹ thuật / thuyết minh:** Các yêu cầu về hoàn công, O&M, bảo hành, chạy thử, đào tạo.
- **Hợp đồng:** Điều kiện nghiệm thu hoàn thành, thời hạn bảo hành, giải tỏa tiền giữ lại và quyết toán.
- **Danh sách gói thầu / nhà thầu phụ / nhà cung cấp** đang giữ hồ sơ.
- **Yêu cầu riêng của chủ đầu tư:** Cấu trúc tập O&M, file mềm, danh mục tài sản bàn giao (nếu có).
- **Tình trạng hiện tại:** Những hồ sơ đã thu đủ.

## 2. Quy trình lập checklist

1. Rà toàn bộ chỉ dẫn kỹ thuật, hợp đồng và quy định pháp luật (tra qua `xd-thu-vien-phap-ly` và `xd-ho-so-phap-ly`) để gom đủ các nhóm hồ sơ:
   - Bản vẽ hoàn công.
   - Hồ sơ quản lý chất lượng, biên bản nghiệm thu, chứng chỉ vật liệu (CO/CQ) và kết quả thí nghiệm LAS-XD.
   - Biên bản thử nghiệm, chạy thử đơn động/liên động (T&C) và kiểm định thiết bị.
   - Văn bản chấp thuận của cơ quan nhà nước (PCCC, môi trường, kiểm tra công tác nghiệm thu...).
   - Tài liệu hướng dẫn vận hành – bảo trì (O&M) và biên bản đào tạo người sử dụng.
   - Giấy bảo hành, danh sách vật tư dự phòng, chìa khóa/thẻ ra vào.
   - Hồ sơ thanh quyết toán và bảo lãnh/giữ lại bảo hành.
2. Mỗi dòng gồm: `STT` | `Hồ sơ bàn giao` | `Nguồn yêu cầu` | `Đơn vị nộp` | `Người kiểm tra` | `Thời hạn (trước/khi/sau bàn giao)` | `Trạng thái`.
3. Tách riêng nhóm **mục chặn bàn giao** (thiếu thì không được ký biên bản hoàn thành hoặc vi phạm pháp luật) khỏi nhóm có thể bổ sung sau.
4. Gắn liên kết giữa giấy bảo hành với biên bản chạy thử/lắp đặt để sớm phát hiện chỗ bị thiếu chứng từ nền.
5. Nhóm lại theo **từng nhà thầu/đơn vị** kèm số lượng mục còn mở để tiện gửi đôn đốc.
6. Ghi chú các mốc thời gian bắt đầu tính từ ngày bàn giao: thời gian bảo hành, ngày hết hạn giữ lại tiền bảo hành và chuyển giao bảo hiểm.

## 3. Lưu ý nghiệp vụ & xuất bản

- Điều kiện bàn giao cuối cùng tuân theo hợp đồng và quy định pháp luật hiện hành về quản lý chất lượng công trình.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx`/`.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `closeout-and-om-checklist`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
