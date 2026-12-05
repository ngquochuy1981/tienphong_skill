---
name: xd-an-toan-lao-dong
description: >-
  Dùng khi cần kiểm tra, ghi nhận hoặc báo cáo về an toàn lao động, vệ sinh môi trường,
  phòng chống cháy nổ trên công trường: lập phiếu/biên bản kiểm tra an toàn, phân tích
  ảnh hiện trường về an toàn, báo cáo an toàn định kỳ, văn bản yêu cầu nhà thầu khắc
  phục, báo cáo tai nạn lao động.
---

# An toàn lao động trên công trường (`xd-an-toan-lao-dong`)

## 1. Căn cứ

Trước khi lập báo cáo an toàn đầu tiên cho một công trình, tra thư viện (skill `xd-thu-vien-phap-ly`) và ghi tóm tắt kèm số hiệu, điều khoản vào `00-thong-tin\can-cu-an-toan.md`:

- Trách nhiệm của TVGS, nhà thầu, chủ đầu tư về an toàn trong thi công (tìm "an toàn trong thi công xây dựng", "trách nhiệm giám sát an toàn").
- Quyền và điều kiện tạm dừng thi công khi có nguy cơ mất an toàn (tìm "tạm dừng thi công").
- Quy chuẩn an toàn trong thi công xây dựng đang có hiệu lực (trong danh mục là QCVN 18:2021/BXD – kiểm tra hiệu lực) và các mục của quy chuẩn ứng với công việc đang thi công.
- Hồ sơ nhà thầu phải có: kế hoạch tổng hợp về an toàn, biện pháp thi công được duyệt, hồ sơ huấn luyện, kiểm định thiết bị có yêu cầu nghiêm ngặt.

Mỗi tồn tại ghi trong báo cáo cần dẫn được yêu cầu bị vi phạm: mục của quy chuẩn, biện pháp thi công được duyệt, hoặc nội quy công trường. Chưa tìm được căn cứ trong thư viện thì ghi "đề nghị theo biện pháp an toàn được duyệt" và báo người dùng, không tự đặt số điều.

## 2. Danh mục kiểm tra mặc định

Dùng khi không có mẫu trong `mau\an-toan-lao-dong\`. Chỉ đánh giá mục có dữ liệu (ảnh, ghi chú, biên bản); mục không có dữ liệu ghi "không kiểm tra trong đợt này".

| Nhóm | Nội dung xem xét |
|---|---|
| Tổ chức công trường | hàng rào, biển báo, lối đi, chiếu sáng, khu vực nguy hiểm được khoanh vùng |
| Hồ sơ – con người | huấn luyện an toàn, thẻ an toàn, cán bộ an toàn có mặt, sổ giao ca – giao việc |
| Phương tiện bảo vệ cá nhân | mũ, giày, dây an toàn toàn thân, kính, găng theo công việc |
| Làm việc trên cao | lan can mép sàn, che chắn lỗ mở, sàn thao tác, lưới chống rơi, điểm neo dây |
| Giàn giáo, cốp pha, cây chống | lắp theo thiết kế/biện pháp, giằng neo, sàn công tác, biển tải trọng, nghiệm thu trước khi dùng |
| Thiết bị nâng, máy thi công | kiểm định còn hạn, người vận hành có chứng chỉ, vùng nguy hiểm, cáp – móc – tăng đơ |
| Điện thi công | tủ điện có khóa và thiết bị chống rò, dây treo cao hoặc đi trong ống, nối đất, ổ cắm công nghiệp |
| Hố đào, công tác đất | mái dốc/chống vách, rào chắn, lối lên xuống, vật liệu để cách mép hố |
| Phòng chống cháy nổ | bình chữa cháy đủ và còn hạn, công tác hàn cắt, kho vật liệu dễ cháy, lối thoát |
| Vệ sinh môi trường | che chắn bụi, rửa xe, thoát nước, thu gom phế thải, tiếng ồn, nhà vệ sinh công nhân |

## 3. Ghi nhận tồn tại

Bảng tồn tại, mỗi dòng một sự việc:

| STT | Vị trí | Mô tả tồn tại | Ảnh | Yêu cầu bị vi phạm | Mức độ | Yêu cầu khắc phục | Hạn | Người chịu trách nhiệm |
|---|---|---|---|---|---|---|---|---|

- *Mô tả*: viết điều nhìn thấy, đếm được ("3 công nhân lắp cốp pha dầm biên trục 5, tầng 6, không móc dây an toàn; mép sàn chưa có lan can"). Phân tích ảnh theo skill `xd-hinh-anh`; không suy diễn điều ảnh không thể hiện.
- *Mức độ* (ý kiến đề xuất, kỹ sư quyết định):
  - **Nguy hiểm trực tiếp** – có thể gây chết người hoặc thương tích nặng ngay (làm việc trên cao không có biện pháp chống rơi, hố đào sâu không chống vách, thiết bị nâng hết hạn kiểm định vẫn dùng, điện hở trong vùng ẩm ướt): nêu ngay ở đầu câu trả lời, đề nghị người dùng xem xét yêu cầu dừng công việc tại vị trí đó theo thẩm quyền đã tra ở mục 1.
  - **Nghiêm trọng** – khắc phục trong ngày.
  - **Nhắc nhở** – khắc phục theo hạn ghi trong biên bản.
- Tồn tại lặp lại từ đợt trước: ghi rõ "lặp lại lần thứ …, đã nêu tại biên bản ngày …".

## 4. Sản phẩm

- **Biên bản/phiếu kiểm tra an toàn**: thời gian, thành phần, phạm vi kiểm tra; bảng tồn tại; kết luận; khối `:::chu-ky` cho TVGS và đại diện nhà thầu.
- **Văn bản yêu cầu khắc phục** gửi nhà thầu (đồng gửi chủ đầu tư): tồn tại, căn cứ, yêu cầu, thời hạn, hệ quả nếu không thực hiện theo hợp đồng và quy định đã tra.
- **Báo cáo an toàn định kỳ** hoặc mục an toàn trong báo cáo giám sát: số đợt kiểm tra, số tồn tại theo nhóm và mức độ, tỷ lệ đã khắc phục đúng hạn, tồn tại lặp lại, tai nạn/sự cố trong kỳ (kể cả suýt xảy ra), kiến nghị.
- **Tai nạn lao động**: lập theo phần báo cáo đột xuất của skill `xd-bao-cao-thi-cong`; tra thư viện về khai báo, điều tra tai nạn lao động và nhắc người dùng thời hạn khai báo. Chỉ ghi thông tin về người bị nạn do người dùng cung cấp.

Xuất bản như các báo cáo khác: viết `.md` vào `03-ket-qua-md\`, rồi `md2docx` / `md2pdf` vào `04-bao-cao\`.
