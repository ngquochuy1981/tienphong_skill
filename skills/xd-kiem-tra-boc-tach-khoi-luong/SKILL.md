---
name: xd-kiem-tra-boc-tach-khoi-luong
description: >-
  Dùng khi cần lập checklist kiểm tra, soát lỗi bảng bóc tách khối lượng (BOQ / tiên lượng)
  theo từng hạng mục công việc: kiểm soát phiên bản bản vẽ, lỗi tính trùng, đầu việc dễ bị
  sót, quy tắc đo bóc và sai sót số học/hệ số hao hụt, có cột ghi nguồn tờ bản vẽ để đối
  chiếu.
---

# Checklist kiểm tra bóc tách khối lượng (`xd-kiem-tra-boc-tach-khoi-luong`)

Xây dựng bảng kiểm tra bài bản để rà soát bảng bóc tách khối lượng (do người làm, phần mềm bóc khối lượng hoặc AI xuất ra), giúp phát hiện sớm tính trùng, bỏ sót và dùng nhầm bản vẽ cũ.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (không tự bịa khối lượng):

- **Hạng mục / bộ môn:** Kết cấu, kiến trúc, hoàn thiện, đất, cơ điện (MEP)...
- **Loại công trình.**
- **Bảng khối lượng cần soát:** File tổng hợp hoặc bảng chi tiết.
- **Nguồn đo bóc:** Bản vẽ và phiên bản (`Rev`) đã dùng; cách đo (thủ công, CAD, BIM/Revit, phần mềm).
- **Phạm vi loại trừ có chủ đích** (nếu người lập đã ghi rõ).

## 2. Quy trình lập checklist

1. Lập các nhóm kiểm tra sát đúng hạng mục người dùng nêu:
   - Kiểm soát phiên bản bản vẽ (có dùng bản cũ bị thay thế không?).
   - Các vị trí **dễ bị tính trùng** đặc thù của bộ môn đó (ví dụ: giao cột-dầm-sàn, diện tích cửa trừ vào tường xây/trát, phụ kiện nối...).
   - Các hạng mục **dễ bị bỏ sót** với loại công trình đó.
   - Quy tắc đo bóc cần đối chiếu với chỉ dẫn kỹ thuật / định mức đo bóc hiện hành.
   - Lỗi số học, làm tròn, đơn vị tính (`m2`/`m3`/`md`/`tấn`/`kg`) và hệ số hao hụt.
2. Nếu khối lượng xuất từ mô hình BIM/IFC hoặc công cụ tự động, bổ sung thêm mục kiểm tra: cấu kiện bị vẽ chồng 2 lần, cấu kiện chưa dựng hình (bê tông lót, mạch ngừng, phụ kiện nhỏ) và quy ước tính khối lượng của phần mềm.
3. Trình bày dạng bảng tích kiểm gồm các cột: `STT` | `Nội dung kiểm tra` | `Bản vẽ / nguồn đối chiếu` | `Kết quả` (`Đạt` / `Lỗi` / `Cần xem lại`) | `Người kiểm tra`.
4. Nếu người dùng cung cấp sẵn số liệu khối lượng, kiểm tra thêm các tỷ lệ kinh nghiệm nhanh (ví dụ diện tích tường trên diện tích sàn, hàm lượng thép/m³ bê tông) và đánh dấu dòng lệch bất thường để kiểm tra lại.

## 3. Lưu ý nghiệp vụ & xuất bản

- Kết hợp với skill `xd-soat-loi-du-toan` khi bảng khối lượng đã có kèm đơn giá.
- Checklist chỉ hỗ trợ quy trình rà soát; kỹ sư bóc tách vẫn chịu trách nhiệm cuối cùng về con số khối lượng.
- Lưu bản thảo tại `03-ket-qua-md\`, xuất ra `.xlsx`/`.docx` vào `04-bao-cao\`.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `takeoff-review-checklist`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
