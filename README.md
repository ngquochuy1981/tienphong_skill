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

## Bắt đầu

**Người không chuyên: làm theo [HUONG-DAN.md](HUONG-DAN.md)** (cài đặt, dùng hằng ngày, nâng cấp bằng cách nói với AI).

Cài nhanh trên Windows:

1. Cài **Python 3.10+** (tích "Add python.exe to PATH") và **Git**.
2. `git clone https://github.com/ngquochuy1981/tienphong_skill.git "%USERPROFILE%\.gemini\config\plugins\xd-core-engines"`
3. Bấm đúp **`CAI-DAT-WINDOWS.bat`**, rồi khởi động lại Antigravity.

Kiểm tra lại bất cứ lúc nào: `python -m core_engines kiem-tra`. Nên có Microsoft Word để xuất PDF giống bản Word.

## Dùng hằng ngày

Nói với AI bằng tiếng Việt thông thường:

- "Hôm nay tôi cần làm gì?"
- "Làm báo cáo tuần vừa rồi."
- "Xuất nhật ký tháng 6."
- "Ngày mai nghiệm thu những gì?"
- "Rà soát hồ sơ pháp lý của công trình, còn thiếu gì?"
- "Quy định về nhật ký thi công thế nào? Trích điều khoản."

AI chỉ viện dẫn điều khoản có trong thư viện; không tự điền số liệu, kết quả nghiệm thu, đánh giá. Số liệu đọc từ bản scan và ảnh cần được kiểm lại trước khi ký.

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
    sao-luu\               bản sao Excel nhật ký trước mỗi lần điền thời tiết
```

## Việc cần làm sau khi cài

1. Điền `ho_so.yaml` (họ tên, đơn vị, địa danh; mặc định để trống).
2. Chép mẫu báo cáo đang dùng vào các thư mục con của `mau\`.
3. Mở `thu-vien-phap-ly\DANH_MUC.csv`, tải các văn bản ưu tiên 1 từ nguồn chính thức (vbpl.vn, Công báo, moc.gov.vn), đặt vào `goc\<nhóm>\` với tên file có số hiệu, ví dụ `207_2026_ND-CP.pdf`. Sau đó nói với AI: *"nạp văn bản mới và rà soát thư viện"*.
4. Tạo công trình đầu tiên: nói với AI *"tạo thư mục cho công trình …"*, rồi điền phiếu thông tin.

**Về danh mục văn bản:** danh mục ban đầu là gợi ý, lập tháng 12/2026 từ thông tin công bố và chưa đối chiếu Công báo. Từ 01/7/2026, Luật Xây dựng số 135/2025/QH15 cùng loạt nghị định, thông tư mới thay cho các văn bản cũ (Luật 50/2014/QH13, Nghị định 06/2021/NĐ-CP…). Khi tải từng văn bản, hãy xác nhận số hiệu, ngày hiệu lực và ghi ngày đối chiếu vào cột `da_doi_chieu`.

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
python -m core_engines homnay                                :: việc còn thiếu, lịch nghiệm thu 3 ngày tới
python -m core_engines tuan phieu | lap                      :: báo cáo tuần (xem dưới)
python -m core_engines nhatky "<công trình>" --tu … --den …  :: nhật ký TVGS
python -m core_engines thoitiet "<công trình>" --tu … --den … [--dien-excel] :: thời tiết 3 buổi theo địa chỉ công trình
python -m core_engines chuan-hoa-bao-cao "<thư mục>" --chi-kiem-tra :: rà lỗi báo cáo, phụ lục (bỏ cờ này thì ghi bản đã sửa _v2; --ghi-de mới sửa thẳng vào file)
python -m core_engines duyet-anh "<thư mục ảnh>" "<excel>"     :: quét ảnh không OCR & xuất trang duyệt nhãn
python -m core_engines anh-bao-cao "<thư mục ảnh>" "<excel>"   :: xuất HTML trung gian & dán ảnh full ô vào PL05 (_V1, _V2…)
python -m core_engines kho-chu-thich [--nhap "<json>"]         :: xuất trang HTML quản lý kho chú thích dùng chung
python -m core_engines kiem-tra                              :: kiểm tra cài đặt
```

## Mẫu và cấu hình theo công trình

Mẫu chung đặt ở `TVGS-XayDung\mau\<loại>\`. Công trình dùng mẫu khác thì đặt vào `<công trình>\00-thong-tin\mau\<loại>\`. Điền `ngay_bao_cao_tuan_dau_tien` trong `thong_tin_cong_trinh.yaml`.

Hồ sơ pháp lý: khung đầu mục dùng chung được chép vào `mau\ho-so-phap-ly\khung_ho_so_phap_ly.csv`. Khung này chưa đối chiếu với quy định, cần chỉnh theo từng công trình.

## Báo cáo tuần

```bat
python -m core_engines tuan phieu "<thư mục công trình>" --tu 01/06/2026
:: nhập các ô vàng trong 01-dau-vao\phieu-tuan_2026-06-01.xlsx, lưu và đóng file
python -m core_engines tuan lap "<thư mục công trình>\01-dau-vao\phieu-tuan_2026-06-01.xlsx"
```

Kết quả nằm ở `04-bao-cao\`: báo cáo `.docx`, phụ lục `.xlsx`, nhật ký TVGS `.docx` của tuần (lấy từ file Excel nhật ký trong `01-dau-vao\`) và danh sách điểm cần bổ sung. Từ tuần thứ hai thêm `--ky-truoc "<phụ lục tuần trước>.xlsx"` vào lệnh `phieu`. Mẫu có bố cục khác thì chép `config\bo_cuc_bao_cao_tuan.mau.yaml` vào cạnh mẫu Word, đặt tên `bo_cuc_bao_cao_tuan.yaml` rồi sửa vị trí các đoạn, các bảng.

## Nhật ký TVGS

```bat
python -m core_engines nhatky "<thư mục công trình>" --tu 01/06/2026 --den 30/06/2026
```

Lấy từng dòng của file Excel nhật ký (trong `01-dau-vao\`, tên có chữ "Nhật ký") in ra Word theo mẫu trong `mau\nhat-ky\`, mỗi ngày một trang. Ô ATLĐ/VSMT lấy từ cột `ATLĐ`, `VSMT` của file Excel nếu có, không có thì để trống. Ngày nhiều nội dung được sang trang thứ hai; ngày ước tính dài quá 2 trang thì tự giảm cỡ chữ và báo lại.

## Phạm vi và lưu ý

- Chưa kiểm thử đầy đủ trên Windows và trong Antigravity.
- Lệnh báo cáo tuần bám bố cục mẫu của dự án đầu tiên; mẫu bố cục khác phải khai lại trong `bo_cuc_bao_cao_tuan.yaml` (xem mục Báo cáo tuần).
- Repo công khai: **không đưa dữ liệu công trình, file mẫu, thông tin cá nhân vào repo.**
- Không kèm một số script PDF/Word của bên thứ ba do giấy phép không cho phân phối; các lệnh ở trên không dùng đến chúng.

## Cấu trúc plugin

```
lib\core_engines\      mã nguồn Python (engine Word, Excel, PDF, PowerPoint, ảnh; OCR; xuất bản; thư viện luật)
skills\                41 skill:
                       - Cốt lõi (13): xd-docx, xd-excel, xd-pdf, xd-pptx, xd-hinh-anh, xd-thu-vien-phap-ly,
                         xd-bao-cao-thi-cong, xd-nhat-ky-cong-trinh, xd-tien-do, xd-an-toan-lao-dong,
                         xd-ho-so-phap-ly, xd-viec-hang-ngay, humanizer
                       - Bổ sung Nhóm A – TVGS/QA-QC/Thanh toán/Hợp đồng (16):
                         xd-ke-hoach-kiem-tra-itp, xd-tham-tra-trinh-duyet, xd-phieu-lam-ro-rfi,
                         xd-kiem-soat-ban-ve, xd-bien-ban-hop, xd-danh-muc-ton-tai,
                         xd-ra-soat-thanh-toan, xd-soat-loi-du-toan, xd-bien-phap-thi-cong,
                         xd-ra-soat-ke-hoach-ngan-han, xd-ho-so-ban-giao-hoan-thanh, xd-xu-ly-bao-hanh,
                         xd-kiem-tra-boc-tach-khoi-luong, xd-thuyet-minh-phat-sinh, xd-cong-van-thong-bao,
                         xd-phan-tich-cham-tien-do
                       - Bổ sung Nhóm C – Đấu thầu/VE/Thiết kế/BIM (12):
                         xd-so-sanh-bao-gia-thau-phu, xd-kiem-tra-do-nhay-nang-suat, xd-toi-uu-chi-phi-ve,
                         xd-ra-soat-kha-nang-thi-cong, xd-nhiem-vu-thiet-ke, xd-chuong-trinh-hop-thiet-ke,
                         xd-soat-duong-truyen-luc, xd-xu-ly-va-cham-mep, xd-trich-du-lieu-bim-ifc,
                         xd-phuong-an-trinh-tu-thi-cong, xd-de-cuong-chi-dan-ky-thuat, xd-so-theo-doi-trinh-duyet
rules\AGENTS.md        quy tắc AI phải tuân theo và bảng định tuyến 41 skill
config\                bản mẫu hồ sơ người dùng, phiếu thông tin công trình
data\                  danh mục văn bản pháp luật gợi ý, khung hồ sơ pháp lý
scripts\cai_dat.py     script cài đặt
requirements.txt       phiên bản thư viện Python đã ghim
pyproject.toml         khai báo gói, cấu hình pytest và ruff (cho người sửa mã)
tests\                 bộ kiểm thử
.github\workflows\     CI: chạy kiểm tra trên Windows và Ubuntu, Python 3.10 và 3.12
```

## Sửa mã

Người dùng thường không cần phần này. Trong thư mục gốc của repo:

```bat
python -m pip install -e ".[windows,charts,dev]" -c requirements.txt
python -m ruff check
python -m pytest
```

Phải có `-e`. `tests\test_dong_bo.py` báo lỗi khi `skills\`, `rules\AGENTS.md`, `README.md` và lệnh `core_engines` không khớp nhau: thêm skill hoặc lệnh thì cập nhật cả tài liệu.

*Ghi nguồn 28 skill bổ sung:* Việt hóa và điều chỉnh cho TVGS Việt Nam từ [Constructelligence (`constructelligence-lab/construction-agent-skills`)](https://github.com/constructelligence-lab/construction-agent-skills), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Phiên bản thư viện Python được ghim trong `requirements.txt`; script cài đặt chỉ cài gói còn thiếu, không đổi gói đã có. Dữ liệu OCR (`vie`, `eng`) tải theo một commit cố định và phải khớp SHA-256.

Skill Humanizer cũng được ghim theo một commit của `blader/humanizer`. `python scripts\cap_nhat_humanizer.py` khôi phục đúng bản đó; thêm `--commit <mã 40 ký tự>` để xem bản khác thay đổi gì trước khi nâng (cách nâng ghi ở đầu script).
