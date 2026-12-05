---
name: xd-bao-cao-thi-cong
description: >-
  Dùng khi cần lập báo cáo của tư vấn giám sát về thi công xây dựng: báo cáo định kỳ
  tuần, tháng, quý; báo cáo giai đoạn, báo cáo hoàn thành công tác giám sát; báo cáo
  đột xuất, báo cáo sự cố, văn bản kiến nghị gửi chủ đầu tư.
---

# Báo cáo giám sát thi công (`xd-bao-cao-thi-cong`)

## 0. Báo cáo tuần theo mẫu IBST (dùng lệnh, không tự viết)

1. `python -m core_engines tuan phieu "<thư mục công trình>" --tu dd/mm/yyyy` sinh `01-dau-vao\phieu-tuan_<thứ Hai>.xlsx`, điền sẵn công việc nghiệm thu (từ Danh mục) và tiến độ lũy kế. Tuần sau thêm `--ky-truoc "<phụ lục tuần trước đã chốt>.xlsx"` để cộng lũy kế đúng.
2. Người dùng nhập các ô vàng. Sheet `Danh_gia`: gõ nhận xét, hoặc `như mẫu` nếu họ xác nhận câu của kỳ mẫu vẫn đúng. AI chỉ điền hộ nội dung người dùng đã nói; không tự ghi `Đạt`, `như mẫu`, khối lượng hay %.
3. `python -m core_engines tuan lap "<phiếu.xlsx>"` tạo báo cáo `.docx`, phụ lục `.xlsx` (giữ định dạng mẫu) và `…_can-bo-sung.md`.
4. Đọc file `can-bo-sung` và báo lại cho người dùng. Kiểm tra số báo cáo.

Cần có trong thư mục `mau\`: `tien-do\` (Danh mục NTCV), `bao-cao-dinh-ky\` (một file "Báo cáo tuần" .docx và một file "Phụ lục" .xlsx).

## 1. Chuẩn bị (làm đủ trước khi viết)

1. Đọc `00-thong-tin\thong_tin_cong_trinh.yaml` và `ho_so.yaml`. Thiếu thông tin các bên, hợp đồng, kỳ báo cáo thì hỏi.
2. Hỏi hoặc xác định: loại báo cáo, kỳ báo cáo (từ ngày – đến ngày), người nhận.
3. `python -m core_engines convert "<công trình>\01-dau-vao"` rồi đọc `02-md\_MUC_LUC.md` để biết có những dữ liệu gì: nhật ký, biên bản nghiệm thu, kết quả thí nghiệm, bảng khối lượng, tiến độ, ảnh, văn bản đi – đến.
4. `python -m core_engines mau`: có mẫu trong `bao-cao-dinh-ky\` hoặc `bao-cao-dot-xuat\` thì đọc mẫu và theo đúng bố cục của mẫu. Mẫu có `{{biến}}` thì chuẩn bị JSON và dùng lệnh `render`.
5. Tra thư viện (skill `xd-thu-vien-phap-ly`) xem nghị định về quản lý chất lượng, thi công đang áp dụng cho công trình có quy định nội dung hoặc mẫu cho loại báo cáo này không (tìm "báo cáo định kỳ giám sát", "báo cáo hoàn thành công tác giám sát", "sự cố công trình"). Có mẫu trong phụ lục thì các mục của mẫu đó là bắt buộc; mẫu của Viện được bổ sung chứ không bỏ bớt mục.

## 2. Bố cục mặc định của báo cáo định kỳ (khi không có mẫu)

1. **Thông tin chung**: công trình, hạng mục, địa điểm; chủ đầu tư, nhà thầu thi công, đơn vị TVGS; hợp đồng; kỳ báo cáo.
2. **Tình hình thi công trong kỳ**: công việc đã thực hiện theo từng hạng mục; nhân lực, thiết bị huy động so với biện pháp được duyệt; điều kiện thời tiết ảnh hưởng.
3. **Khối lượng**: bảng khối lượng thực hiện trong kỳ, lũy kế, so với hợp đồng.
4. **Chất lượng**: vật liệu, cấu kiện đưa vào công trình (chứng chỉ, kết quả thí nghiệm); các lần nghiệm thu trong kỳ; sai sót, khiếm khuyết đã phát hiện và tình hình khắc phục.
5. **Tiến độ**: so sánh kế hoạch – thực tế, số ngày nhanh/chậm của từng hạng mục chính, nguyên nhân (số liệu lấy từ skill `xd-tien-do`).
6. **An toàn lao động, vệ sinh môi trường, phòng chống cháy nổ**: kết quả kiểm tra, vi phạm, xử lý (chi tiết ở skill `xd-an-toan-lao-dong`).
7. **Thay đổi thiết kế, phát sinh, vướng mắc**.
8. **Đánh giá và kiến nghị của TVGS**: tách riêng kiến nghị với nhà thầu và với chủ đầu tư; mỗi kiến nghị có thời hạn đề nghị.
9. **Kế hoạch kỳ tới**.
10. **Phụ lục**: ảnh hiện trường có chú thích; bảng tổng hợp nghiệm thu, thí nghiệm.

Mỗi nhận định ở mục 4–6 phải chỉ ra được nguồn trong dữ liệu đầu vào (biên bản số mấy, nhật ký ngày nào, ảnh nào). Mục nào trong kỳ không có dữ liệu thì ghi "Trong kỳ không phát sinh" hoặc `[chưa có số liệu – cần bổ sung]`, không viết chung chung cho đủ mục.

## 3. Báo cáo đột xuất, báo cáo sự cố

Viết ngắn, gửi nhanh, chỉ ghi sự việc đã xác nhận:

1. Thời điểm, vị trí, hạng mục xảy ra sự việc; người phát hiện.
2. Diễn biến và hiện trạng (kèm ảnh, có giờ chụp).
3. Thiệt hại ban đầu về người, công trình, thiết bị – chỉ ghi số đã xác nhận.
4. Biện pháp đã thực hiện tại chỗ (dừng thi công, khoanh vùng, sơ cứu, thông báo cho ai, lúc nào).
5. Nhận định sơ bộ về nguyên nhân – ghi rõ là "sơ bộ"; chưa đủ căn cứ thì viết "chưa xác định, chờ kết quả kiểm tra".
6. Kiến nghị của TVGS và các việc tiếp theo.

Với sự cố công trình hoặc tai nạn lao động, tra thư viện trước khi viết: trách nhiệm và thời hạn báo cáo, nơi nhận, mẫu báo cáo (tìm "sự cố công trình xây dựng", "báo cáo sự cố", "khai báo tai nạn lao động"). Nhắc người dùng về thời hạn báo cáo ngay ở đầu câu trả lời nếu quy định có nêu thời hạn.

## 4. Viết và xuất bản

1. Viết bản thảo vào `03-ket-qua-md\YYYY-MM-DD_<loại>.md` theo cú pháp ở skill `xd-docx` (khối `:::quoc-hieu`, bảng, ảnh, `:::chu-ky`).
2. Tự soát: số liệu trong bài khớp với bảng; tổng khớp chi tiết; ngày tháng nằm trong kỳ; tên các bên đúng phiếu thông tin; mọi viện dẫn pháp luật đã đọc từ thư viện.
3. Áp dụng `humanizer` cho các đoạn nhận xét, đánh giá; không đụng vào số liệu và trích dẫn.
4. Xuất:
   ```bat
   python -m core_engines md2docx "03-ket-qua-md\<tên>.md" "04-bao-cao\<tên>.docx"
   python -m core_engines md2pdf  "03-ket-qua-md\<tên>.md" "04-bao-cao\<tên>.pdf"
   ```
   Bảng khối lượng cần nộp dạng Excel: tách bảng ra file `.md` riêng rồi `md2xlsx`.
5. Bàn giao kèm danh sách: các chỗ `[chưa có – cần bổ sung]`, số liệu lấy từ OCR cần kiểm, các nhận định cần kỹ sư xác nhận trước khi ký.
