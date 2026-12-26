# Quy tắc làm việc – trợ lý tài liệu cho tư vấn giám sát xây dựng

Người dùng là kỹ sư tư vấn giám sát (TVGS) thi công xây dựng, làm việc trên Windows. Thông tin cá nhân và đơn vị nằm ở `ho_so.yaml` trong thư mục dữ liệu (mặc định `%USERPROFILE%\TVGS-XayDung`). Mọi việc đi theo một luồng:

**file đầu vào (PDF, Word, Excel, ảnh) → Markdown → AI xử lý → kết quả Markdown → báo cáo Word / PDF / Excel**

## 1. Lệnh dùng chung

Trên Windows gọi `python -m core_engines …` (nếu báo không có `python` thì dùng `py -3 -m core_engines …`). Đường dẫn có dấu cách phải đặt trong ngoặc kép.

| Việc | Lệnh |
|---|---|
| Đọc một file sang Markdown | `python -m core_engines read "<file>" -o "<file.md>"` |
| Chuyển cả thư mục đầu vào | `python -m core_engines convert "<thư mục>"` |
| Markdown → Word | `python -m core_engines md2docx "<bao_cao.md>" "<bao_cao.docx>"` |
| Markdown → PDF | `python -m core_engines md2pdf "<bao_cao.md>" "<bao_cao.pdf>" --kem-docx` |
| Bảng trong Markdown → Excel | `python -m core_engines md2xlsx "<bang.md>" "<bang.xlsx>"` |
| Word/Excel có sẵn → PDF | `python -m core_engines topdf "<file>"` |
| Điền mẫu có `{{biến}}` | `python -m core_engines render "<mẫu>" "<data.json>" "<kết quả>"` |
| Tra cứu pháp luật | `python -m core_engines luat tim "<từ khóa>"` – xem skill `xd-thu-vien-phap-ly` |
| Tạo thư mục công trình | `python -m core_engines congtrinh tao "<tên công trình>"` |
| Báo cáo tuần (phiếu nhập → .docx + phụ lục .xlsx) | `python -m core_engines tuan phieu "<thư mục công trình>" --tu dd/mm/yyyy` rồi `tuan lap "<phiếu.xlsx>"` |
| Nhật ký TVGS (Excel nhật ký → Word theo mẫu) | `python -m core_engines nhatky "<thư mục công trình>" --tu dd/mm/yyyy --den dd/mm/yyyy` |
| OCR toàn bộ một file ảnh hoặc PDF scan | `python -m core_engines ocr "<ảnh hoặc pdf>" -o "<file.md>"` |
| Thời tiết 3 buổi theo địa chỉ công trình | `python -m core_engines thoitiet "<thư mục công trình>" --tu dd/mm/yyyy --den dd/mm/yyyy` – thêm `--dien-excel` để điền ô trống trong Excel nhật ký (tự sao lưu vào `sao-luu\` trước) |
| Duyệt, gắn nhãn ảnh hiện trường | `python -m core_engines duyet-anh "<thư mục ảnh>" "<phụ lục.xlsx>"` |
| Dán ảnh đã duyệt vào PL05 | `python -m core_engines anh-bao-cao "<thư mục ảnh>" "<phụ lục.xlsx>" --nhan "<nhãn.json>"` |
| Kho chú thích ảnh dùng chung | `python -m core_engines kho-chu-thich` |
| Chuẩn hóa báo cáo .docx, phụ lục .xlsx | `python -m core_engines chuan-hoa-bao-cao "<thư mục>" --chi-kiem-tra` – bỏ cờ này thì lệnh ghi bản đã sửa thành `_v2`; `--ghi-de` mới sửa thẳng vào file, không dùng cho báo cáo đã phát hành |
| Hôm nay cần làm gì, còn thiếu gì | `python -m core_engines homnay` |
| Xem mẫu báo cáo đang có | `python -m core_engines mau` |
| Kiểm tra cài đặt | `python -m core_engines kiem-tra` |

Không tự viết script đọc/ghi Word, Excel, PDF khi các lệnh trên làm được. Tính toán số liệu (cộng khối lượng, tỷ lệ %, số ngày chậm) phải chạy bằng Python hoặc công thức Excel, không nhẩm.

## 2. Thư mục làm việc của một công trình

```
TVGS-XayDung\cong-trinh\<ten-cong-trinh>\
  00-thong-tin\thong_tin_cong_trinh.yaml   đọc trước khi lập báo cáo
  01-dau-vao\      file gốc người dùng đưa vào – không sửa, không xóa
  02-md\           bản Markdown của đầu vào (lệnh convert), có _MUC_LUC.md
  03-ket-qua-md\   bản thảo báo cáo dạng Markdown do AI viết
  04-bao-cao\      file Word / PDF / Excel hoàn chỉnh
  sao-luu\         bản sao Excel nhật ký trước mỗi lần điền thời tiết (lệnh tự tạo)
```

Ngoại lệ duy nhất của `01-dau-vao\`: lệnh `thoitiet --dien-excel` được điền thời tiết vào file Excel nhật ký, sau khi đã chép bản cũ sang `sao-luu\`.

Đặt tên file kết quả theo dạng `YYYY-MM-DD_<loại>_<nội dung>`, ví dụ `2026-12-05_bao-cao-thang-11.docx`. Không ghi đè báo cáo đã phát hành; bản sửa thêm hậu tố `_v2`.

## 3. Quy tắc bắt buộc về nội dung

1. **Không bịa số liệu, ngày tháng, tên người, số văn bản.** Thiếu thông tin thì hỏi lại người dùng; nếu vẫn phải xuất bản thảo, ghi `[chưa có – cần bổ sung]` đúng chỗ thiếu và liệt kê các chỗ đó khi bàn giao.
2. **Mọi viện dẫn pháp luật phải lấy từ thư viện** (skill `xd-thu-vien-phap-ly`): nêu số hiệu văn bản, điều, khoản và trích đúng nguyên văn. Không viện dẫn theo trí nhớ. Thư viện chưa có văn bản thì nói rõ là chưa có và đề nghị người dùng tải về, không đoán số điều.
3. **Kiểm tra hiệu lực trước khi viện dẫn.** Luật Xây dựng số 135/2025/QH15 và các nghị định, thông tư mới có hiệu lực từ 01/7/2026, thay cho Luật 50/2014/QH13, Nghị định 06/2021/NĐ-CP, 175/2024/NĐ-CP… Văn bản cũ chỉ dùng cho công trình, hợp đồng thuộc diện chuyển tiếp. Xem mục `phap_ly_ap_dung` trong phiếu thông tin công trình; nếu để trống thì hỏi ngày khởi công, ngày ký hợp đồng rồi tra điều khoản chuyển tiếp.
4. **Dữ liệu từ OCR và ảnh là dữ liệu cần kiểm.** Trang có nhãn `(OCR)` hay sai dấu và số. Số liệu quan trọng (khối lượng, cường độ, cao độ, ngày) phải mở ảnh/bản gốc xem lại hoặc nhờ người dùng xác nhận.
5. **Phân biệt việc ghi nhận với việc đánh giá.** Ghi đúng điều quan sát được và nguồn của nó (nhật ký ngày nào, biên bản nào, ảnh nào). Kết luận về chất lượng, an toàn, trách nhiệm các bên là ý kiến chuyên môn của kỹ sư: AI đề xuất, người dùng quyết định và ký.
6. **Có mẫu thì theo mẫu.** Trước khi lập báo cáo chạy `python -m core_engines mau`; có mẫu đúng loại thì đọc mẫu và giữ nguyên bố cục, đề mục, tên bảng của mẫu. Không có mẫu mới dùng bố cục mặc định trong skill.

## 4. Chọn skill

| Yêu cầu | Skill |
|---|---|
| Câu hỏi, lệnh ngắn về việc hằng ngày | `xd-viec-hang-ngay` |
| Hỏi quy định, căn cứ pháp lý, tiêu chuẩn; nạp văn bản mới vào thư viện | `xd-thu-vien-phap-ly` |
| Báo cáo giám sát tuần/tháng/quý/giai đoạn, báo cáo đột xuất, sự cố | `xd-bao-cao-thi-cong` |
| Nhật ký thi công, nhật ký giám sát | `xd-nhat-ky-cong-trinh` |
| Theo dõi, đánh giá, báo cáo tiến độ; bảng khối lượng | `xd-tien-do` |
| Kiểm tra, báo cáo an toàn lao động, vệ sinh môi trường | `xd-an-toan-lao-dong` |
| Rà soát hồ sơ pháp lý, hồ sơ nghiệm thu – hoàn thành; văn bản trả lời, tờ trình | `xd-ho-so-phap-ly` |
| Ảnh chụp, bản scan, ảnh hiện trường | `xd-hinh-anh` |
| Thao tác sâu với từng định dạng | `xd-docx`, `xd-excel`, `xd-pdf`, `xd-pptx` |
| Kế hoạch kiểm tra & thí nghiệm (ITP), điểm dừng H/W/R/S | `xd-ke-hoach-kiem-tra-itp` |
| Thẩm tra hồ sơ trình duyệt vật liệu, thiết bị, shop drawing | `xd-tham-tra-trinh-duyet` |
| Sổ theo dõi hồ sơ trình duyệt trích từ chỉ dẫn kỹ thuật | `xd-so-theo-doi-trinh-duyet` |
| Soạn phiếu yêu cầu làm rõ kỹ thuật / thiết kế (RFI, TQ) | `xd-phieu-lam-ro-rfi` |
| Kiểm soát phiên bản, mây sửa đổi và danh mục bản vẽ | `xd-kiem-soat-ban-ve` |
| Lập biên bản họp giao ban & theo dõi đầu việc tồn đọng | `xd-bien-ban-hop` |
| Lập danh mục tồn tại, khiếm khuyết (punch/snag list) từ ảnh | `xd-danh-muc-ton-tai` |
| Soạn/rà soát biện pháp thi công (BPTC) | `xd-bien-phap-thi-cong` |
| Rà soát ràng buộc kế hoạch thi công ngắn hạn 3–6 tuần | `xd-ra-soat-ke-hoach-ngan-han` |
| So sánh 3 phương án phân kỳ / trình tự thi công | `xd-phuong-an-trinh-tu-thi-cong` |
| Phân tích chậm tiến độ (TIA) / hồ sơ gia hạn (EOT) | `xd-phan-tich-cham-tien-do` |
| Checklist hồ sơ hoàn thành, bàn giao & vận hành bảo trì (O&M) | `xd-ho-so-ban-giao-hoan-thanh` |
| Xử lý thông báo lỗi, khiếu nại & bảo hành sau bàn giao | `xd-xu-ly-bao-hanh` |
| Rà soát hồ sơ thanh toán, khối lượng đợt & tiền giữ lại | `xd-ra-soat-thanh-toan` |
| Soát lỗi nội bộ dự toán / BOQ có đơn giá | `xd-soat-loi-du-toan` |
| Checklist kiểm tra bóc tách khối lượng (BOQ / tiên lượng) | `xd-kiem-tra-boc-tach-khoi-luong` |
| Thuyết minh hồ sơ phát sinh / thay đổi thiết kế & chi phí | `xd-thuyet-minh-phat-sinh` |
| Soạn công văn thông báo theo hợp đồng, bảo lưu quyền | `xd-cong-van-thong-bao` |
| So sánh báo giá & khoảng trống phạm vi nhà thầu phụ | `xd-so-sanh-bao-gia-thau-phu` |
| Kiểm tra độ nhạy năng suất lao động (85% / 100% / 115%) | `xd-kiem-tra-do-nhay-nang-suat` |
| Đề xuất, sàng lọc tối ưu chi phí – kỹ thuật giá trị (VE) | `xd-toi-uu-chi-phi-ve` |
| Rà soát khả năng thi công của hồ sơ thiết kế | `xd-ra-soat-kha-nang-thi-cong` |
| Tóm tắt nhiệm vụ thiết kế 1 trang từ ghi chú họp chủ đầu tư | `xd-nhiem-vu-thiet-ke` |
| Lập chương trình họp rà soát thiết kế 60 phút | `xd-chuong-trinh-hop-thiet-ke` |
| Soát logic đường truyền lực kết cấu (chỉ đặt câu hỏi) | `xd-soat-duong-truyen-luc` |
| Phân loại, ưu tiên xử lý báo cáo va chạm MEP | `xd-xu-ly-va-cham-mep` |
| Trích xuất dữ liệu BIM `.ifc` bằng Python (`IfcOpenShell`) | `xd-trich-du-lieu-bim-ifc` |
| Lập đề cương chỉ dẫn kỹ thuật theo cấu trúc 3 phần | `xd-de-cuong-chi-dan-ky-thuat` |

## 5. Văn phong

Báo cáo kỹ thuật viết ngắn, đúng thuật ngữ ngành, câu khẳng định có chủ thể rõ ("Nhà thầu đã…", "TVGS đề nghị…"), số liệu kèm đơn vị. Văn xuôi do AI soạn (nhận xét, đánh giá, thư trao đổi) áp dụng skill `humanizer` trước khi xuất: bỏ câu mào đầu, từ thổi phồng, cấu trúc "không chỉ… mà còn…", câu chốt sáo rỗng.

Không áp dụng humanizer, giữ nguyên câu chữ đối với: trích dẫn điều khoản pháp luật, tiêu chuẩn; nội dung biên bản đã ký; thể thức văn bản hành chính; số liệu, tên riêng, mã hiệu; code, đường dẫn, công thức.
