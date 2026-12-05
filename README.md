# XD Core Engines – trợ lý tài liệu cho tư vấn giám sát xây dựng

Plugin cho Antigravity trên Windows, phục vụ công việc tư vấn giám sát thi công. Mọi việc đi theo một luồng:

```
File đầu vào                Markdown              AI xử lý             Báo cáo
PDF, Word, Excel, ảnh  →    (.md)            →    kết quả .md     →    Word, PDF, Excel
```

Plugin gồm ba phần:

1. **Bộ đọc/ghi tài liệu** (`core_engines`): đọc Word, Excel, PDF (kể cả PDF scan), PowerPoint, ảnh chụp sang Markdown; xuất Markdown ra Word, PDF, Excel đúng cách trình bày văn bản tiếng Việt.
2. **Thư viện pháp lý xây dựng**: danh mục luật, nghị định, thông tư, QCVN, TCVN; công cụ nạp file, rà soát văn bản còn thiếu và tìm điều khoản theo từ khóa.
3. **Các skill nghiệp vụ**: báo cáo giám sát thi công, nhật ký công trình, tiến độ, an toàn lao động, hồ sơ pháp lý.

## Cài đặt trên Windows

Người không chuyên: làm theo [HUONG-DAN.md](HUONG-DAN.md).

1. Cài **Python 3.9 trở lên** từ https://www.python.org/downloads/ (nhớ tích "Add python.exe to PATH").
2. Chép cả thư mục plugin này vào `%USERPROFILE%\.gemini\config\plugins\xd-core-engines`.
3. Bấm đúp **`CAI-DAT-WINDOWS.bat`**. Script sẽ cài thư viện Python, cài OCR tiếng Việt (Tesseract), tạo thư mục dữ liệu và chạy kiểm tra.
4. Khởi động lại Antigravity.

Kiểm tra lại bất cứ lúc nào: `python -m core_engines kiem-tra`

Nên có Microsoft Word trên máy để xuất PDF giống hệt bản Word. Không có Word thì công cụ vẫn tự dựng được PDF, bố cục đơn giản hơn.

## Thư mục dữ liệu

Tạo tự động tại `%USERPROFILE%\TVGS-XayDung` (đổi vị trí bằng biến môi trường `TVGS_DATA`):

```
TVGS-XayDung\
  ho_so.yaml               thông tin cá nhân, đơn vị, chứng chỉ – điền một lần
  mau\                     mẫu báo cáo Word/Excel đang dùng ở Viện, ở dự án (xem mau\DOC_TRUOC.md)
  thu-vien-phap-ly\
    DANH_MUC.csv           danh mục văn bản cần có – mở bằng Excel, tự sửa/bổ sung được
    goc\                   file văn bản tải về, chia theo nhóm
    md\                    bản Markdown để AI tra cứu (tự sinh)
    RA_SOAT.md             kết quả rà soát thư viện
  cong-trinh\<tên>\
    00-thong-tin\          phiếu thông tin công trình
    01-dau-vao\            file gốc: nhật ký, biên bản, bảng khối lượng, ảnh…
    02-md\                 bản Markdown của đầu vào
    03-ket-qua-md\         bản thảo báo cáo do AI viết
    04-bao-cao\            báo cáo hoàn chỉnh Word / PDF / Excel
```

## Việc cần làm sau khi cài

1. Điền `ho_so.yaml`.
2. Chép mẫu báo cáo đang dùng vào các thư mục con của `mau\`.
3. Mở `thu-vien-phap-ly\DANH_MUC.csv`, tải các văn bản ưu tiên 1 từ nguồn chính thức (vbpl.vn, Công báo, moc.gov.vn), đặt vào `goc\<nhóm>\` với tên file có số hiệu, ví dụ `207_2026_ND-CP.pdf`. Sau đó nói với AI: *"nạp văn bản mới và rà soát thư viện"*.
4. Tạo công trình đầu tiên: nói với AI *"tạo thư mục cho công trình …"*, rồi điền phiếu thông tin.

**Về danh mục văn bản:** danh mục ban đầu là gợi ý, lập tháng 12/2026 từ thông tin công bố và chưa đối chiếu Công báo. Từ 01/7/2026, Luật Xây dựng số 135/2025/QH15 cùng loạt nghị định, thông tư mới thay cho các văn bản cũ (Luật 50/2014/QH13, Nghị định 06/2021/NĐ-CP…). Khi tải từng văn bản, hãy xác nhận số hiệu, ngày hiệu lực và ghi ngày đối chiếu vào cột `da_doi_chieu`.

## Cách dùng hằng ngày

Nói với AI trong Antigravity bằng tiếng Việt thông thường, ví dụ:

- "Chuyển các file trong đầu vào của công trình Nhà A1 sang Markdown."
- "Lập báo cáo giám sát tháng 11 cho công trình Nhà A1 theo mẫu của Viện."
- "Ghi nhật ký giám sát hôm nay: trời nắng, nhà thầu đổ bê tông sàn tầng 3…"
- "So sánh tiến độ thực tế đến 30/11 với tiến độ được duyệt, xuất bảng Excel."
- "Xem 12 ảnh trong thư mục anh-2026-12-04 và lập biên bản kiểm tra an toàn."
- "Nhà thầu hỏi về điều kiện nghiệm thu giai đoạn, soạn văn bản trả lời có trích điều khoản."

AI chỉ viện dẫn điều khoản có trong thư viện; văn bản nào chưa có, AI sẽ báo để tải thêm. Số liệu đọc từ bản scan và ảnh chụp cần được kiểm lại trước khi ký.

## Dòng lệnh

```bat
python -m core_engines read "<file>" -o "<file.md>"          :: đọc một file sang Markdown
python -m core_engines convert "<thư mục>"                   :: chuyển cả thư mục
python -m core_engines md2docx "<bao_cao.md>"                :: Markdown -> Word
python -m core_engines md2pdf "<bao_cao.md>" --kem-docx      :: Markdown -> PDF
python -m core_engines md2xlsx "<bang.md>"                   :: bảng Markdown -> Excel
python -m core_engines topdf "<file.docx>"                   :: Word/Excel -> PDF
python -m core_engines render "<mẫu>" "<data.json>" "<ra>"   :: điền mẫu có {{biến}}
python -m core_engines ocr "<ảnh hoặc pdf>"                  :: OCR tiếng Việt
python -m core_engines luat ra-soat | nap | danh-muc         :: quản lý thư viện pháp lý
python -m core_engines luat tim "<từ khóa>"                  :: tìm điều khoản
python -m core_engines luat dieu "<số hiệu>" <điều>          :: nguyên văn một điều
python -m core_engines congtrinh tao "<tên công trình>"      :: tạo thư mục công trình
python -m core_engines mau                                   :: liệt kê mẫu báo cáo
python -m core_engines kiem-tra                              :: kiểm tra cài đặt
```

## Dùng hằng ngày không cần nhớ lệnh

Trong Antigravity chỉ cần nói: "Hôm nay tôi cần làm gì?", "Làm báo cáo tuần vừa rồi", "Xuất nhật ký tháng 6".

Công trình có mẫu khác mẫu chung thì đặt vào `<công trình>\00-thong-tin\mau\<loại>\`. Điền `ngay_bao_cao_tuan_dau_tien` trong `thong_tin_cong_trinh.yaml`.

## Báo cáo tuần

```bat
python -m core_engines tuan phieu "<thư mục công trình>" --tu 01/06/2026
:: nhập các ô vàng trong 01-dau-vao\phieu-tuan_2026-06-01.xlsx, lưu và đóng file
python -m core_engines tuan lap "<thư mục công trình>\01-dau-vao\phieu-tuan_2026-06-01.xlsx"
```

Kết quả nằm ở `04-bao-cao\`: báo cáo `.docx`, phụ lục `.xlsx`, nhật ký TVGS `.docx` của tuần (lấy từ file Excel nhật ký trong `01-dau-vao\`) và danh sách điểm cần bổ sung. Từ tuần thứ hai thêm `--ky-truoc "<phụ lục tuần trước>.xlsx"` vào lệnh `phieu`. Lệnh này viết theo đúng bố cục mẫu của dự án hiện tại; đổi mẫu thì phải chỉnh lại.

## Nhật ký TVGS

```bat
python -m core_engines nhatky "<thư mục công trình>" --tu 01/06/2026 --den 30/06/2026
```

Lấy từng dòng của file Excel nhật ký (trong `01-dau-vao\`, tên có chữ "Nhật ký") in ra Word theo mẫu trong `mau\nhat-ky\`, mỗi ngày một trang. Ô ATLĐ/VSMT lấy từ cột `ATLĐ`, `VSMT` của file Excel nếu có, không có thì để trống. Ngày nhiều nội dung được sang trang thứ hai; ngày ước tính dài quá 2 trang thì tự giảm cỡ chữ và báo lại.

## Cấu trúc plugin

```
lib\core_engines\      mã nguồn Python (engine Word, Excel, PDF, PowerPoint, ảnh; OCR; xuất bản; thư viện luật)
skills\                xd-docx, xd-excel, xd-pdf, xd-pptx, xd-hinh-anh, xd-thu-vien-phap-ly,
                       xd-bao-cao-thi-cong, xd-nhat-ky-cong-trinh, xd-tien-do, xd-an-toan-lao-dong,
                       xd-ho-so-phap-ly, humanizer
rules\AGENTS.md        quy tắc AI phải tuân theo
config\                bản mẫu hồ sơ người dùng, phiếu thông tin công trình
data\                  danh mục văn bản pháp luật gợi ý
scripts\cai_dat.py     script cài đặt
```

Cập nhật skill Humanizer từ bản gốc `blader/humanizer`: `python scripts\cap_nhat_humanizer.py`.
