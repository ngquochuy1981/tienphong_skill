# Hướng dẫn cài đặt, sử dụng và nâng cấp công cụ trợ lý giám sát

Dành cho kỹ sư tư vấn giám sát. Máy Windows, dùng Antigravity. Không cần biết lập trình.

Cách dùng chính: **anh nói bằng tiếng Việt, AI làm**. Trong tài liệu này, câu trong khung xám là câu anh chép và dán vào khung chat của Antigravity.

---

## Phần 1. Cài đặt (làm một lần, khoảng 30 phút, cần mạng)

### Bước 1. Cài các phần mềm

| Phần mềm | Tải ở đâu | Lưu ý khi cài |
|---|---|---|
| Antigravity | https://antigravity.google | Đăng nhập bằng tài khoản Google |
| Python | https://www.python.org/downloads/ | **Phải tích ô "Add python.exe to PATH"** ở màn hình đầu |
| Git | https://git-scm.com/download/win | Bấm Next đến hết |
| Microsoft Word, Excel | Máy thường đã có | Dùng để mở và in báo cáo |

Cài xong thì khởi động lại máy.

### Bước 2. Tải công cụ về

Mở Antigravity, dán câu sau:

```
Tải repo https://github.com/ngquochuy1981/tienphong_skill về thư mục
%USERPROFILE%\.gemini\config\plugins\xd-core-engines bằng git clone.
Làm xong báo lại.
```

Khi Antigravity hỏi có cho phép chạy lệnh không, anh đọc qua rồi đồng ý.

### Bước 3. Cài đặt công cụ

1. Mở File Explorer, dán `%USERPROFILE%\.gemini\config\plugins\xd-core-engines` vào thanh địa chỉ, nhấn Enter.
2. Bấm đúp file **CAI-DAT-WINDOWS.bat**. Nếu Windows cảnh báo, chọn "More info" rồi "Run anyway". Nếu hỏi quyền quản trị, chọn Yes.
3. Chờ đến khi hiện chữ "Xong".
4. Tắt hẳn Antigravity rồi mở lại.

### Bước 4. Kiểm tra

```
Kiểm tra công cụ xd-core-engines đã cài đúng chưa (chạy lệnh kiem-tra).
Giải thích cho tôi bằng lời thường: cái gì đạt, cái gì thiếu, tôi cần làm gì.
```

Nếu có lỗi, chụp màn hình gửi người hỗ trợ.

---

## Phần 2. Chuẩn bị dữ liệu công trình (một lần cho mỗi công trình)

Dữ liệu của anh nằm ở `C:\Users\<tên máy>\TVGS-XayDung`, tách riêng khỏi công cụ. Cập nhật công cụ không làm mất dữ liệu.

### Bước 1. Tạo công trình

```
Tạo thư mục cho công trình "<tên công trình>". Sau đó hỏi tôi từng câu để
điền hồ sơ cá nhân và phiếu thông tin công trình, kể cả ngày báo cáo tuần
đầu tiên. Cái nào tôi chưa biết thì để trống.
```

### Bước 2. Chép file vào đúng chỗ

| File của anh | Chép vào | Tên file phải có chữ |
|---|---|---|
| Danh mục công việc nghiệm thu (Excel, có sheet DANH MUC) | `TVGS-XayDung\mau\tien-do\` | Danh Mục |
| Báo cáo tuần mẫu (Word) | `TVGS-XayDung\mau\bao-cao-dinh-ky\` | Báo cáo tuần |
| Phụ lục báo cáo mẫu (Excel) | `TVGS-XayDung\mau\bao-cao-dinh-ky\` | Phụ lục |
| Mẫu nhật ký (Word) | `TVGS-XayDung\mau\nhat-ky\` | Nhật ký |
| Bảng nhật ký hằng ngày (Excel) | `TVGS-XayDung\cong-trinh\<công trình>\01-dau-vao\` | Nhật ký |

Mỗi chỗ chỉ để **một** file đúng loại.

---

## Phần 3. Dùng hằng ngày

### Buổi sáng

```
Hôm nay tôi cần làm gì?
```

AI báo: ngày chưa ghi nhật ký, tuần chưa có báo cáo, việc sắp nghiệm thu.

### Ghi nhật ký

Mở file Excel nhật ký, mỗi ngày một dòng, lưu rồi đóng file. Hoặc nói với AI:

```
Ghi vào file Excel nhật ký ngày hôm nay: sáng nắng 30 độ, chiều mưa nhẹ 27 độ,
ban chỉ huy 5, công nhân 18, công việc: ... , nghiệm thu: ... .
Trước khi lưu, đọc lại cho tôi xem. Không tự thêm điều tôi không nói.
```

Nhờ AI ghi thì sau đó mở file Excel xem lại định dạng và nội dung.

### Làm báo cáo tuần

1. Nói: `Làm báo cáo tuần vừa rồi. Dùng phụ lục tuần trước để cộng lũy kế.`
2. AI tạo **phiếu nhập** (Excel). Anh mở, điền các ô vàng, **lưu và đóng file**.
3. Nói: `Tôi điền xong phiếu rồi, lập báo cáo đi.`
4. Nhận báo cáo Word, phụ lục Excel và nhật ký tuần trong thư mục `04-bao-cao`.
5. Đọc danh sách "cần bổ sung", sửa phiếu rồi bảo AI lập lại nếu cần.

Ở phần đánh giá, gõ `như mẫu` nếu câu của báo cáo mẫu vẫn đúng cho tuần này.

### Việc khác

- `Xuất nhật ký tháng 6.`
- `Ngày mai nghiệm thu những gì?`
- `Đọc các file trong đầu vào và tóm tắt biên bản mới.`
- `Quy định về nghiệm thu công việc thế nào? Trích điều khoản.` (chỉ trả lời được khi văn bản đã nạp vào thư viện)
- `Soạn văn bản trả lời nhà thầu về việc ...`
- Các nhóm skill mở rộng (cứ mô tả việc bằng lời thường, AI tự chọn đúng skill trong `41` skill của bộ `xd-core-engines`):
  - **Chất lượng, kỹ thuật & hiện trường:** lập ITP (`xd-ke-hoach-kiem-tra-itp`), thẩm tra trình duyệt vật liệu/shop drawing (`xd-tham-tra-trinh-duyet`), sổ theo dõi trình duyệt (`xd-so-theo-doi-trinh-duyet`), soạn RFI (`xd-phieu-lam-ro-rfi`), kiểm soát phiên bản bản vẽ (`xd-kiem-soat-ban-ve`), biện pháp thi công (`xd-bien-phap-thi-cong`), danh mục tồn tại từ ảnh (`xd-danh-muc-ton-tai`), biên bản họp giao ban (`xd-bien-ban-hop`).
  - **Tiến độ, bàn giao & bảo hành:** rà soát kế hoạch ngắn hạn 3–6 tuần (`xd-ra-soat-ke-hoach-ngan-han`), 3 phương án trình tự thi công (`xd-phuong-an-trinh-tu-thi-cong`), phân tích chậm tiến độ / EOT (`xd-phan-tich-cham-tien-do`), checklist bàn giao & O&M (`xd-ho-so-ban-giao-hoan-thanh`), xử lý lỗi bảo hành (`xd-xu-ly-bao-hanh`).
  - **Thanh toán, dự toán & hợp đồng:** rà soát thanh toán đợt (`xd-ra-soat-thanh-toan`), soát lỗi dự toán/BOQ (`xd-soat-loi-du-toan`), checklist kiểm tra bóc tách khối lượng (`xd-kiem-tra-boc-tach-khoi-luong`), thuyết minh phát sinh (`xd-thuyet-minh-phat-sinh`), công văn thông báo hợp đồng (`xd-cong-van-thong-bao`), so sánh báo giá thầu phụ (`xd-so-sanh-bao-gia-thau-phu`), kiểm tra độ nhạy năng suất (`xd-kiem-tra-do-nhay-nang-suat`), tối ưu chi phí VE (`xd-toi-uu-chi-phi-ve`).
  - **Thiết kế, phối hợp & BIM:** rà soát khả năng thi công (`xd-ra-soat-kha-nang-thi-cong`), tóm tắt nhiệm vụ thiết kế (`xd-nhiem-vu-thiet-ke`), chương trình họp thiết kế (`xd-chuong-trinh-hop-thiet-ke`), soát logic đường truyền lực (`xd-soat-duong-truyen-luc`), phân loại va chạm MEP (`xd-xu-ly-va-cham-mep`), trích xuất dữ liệu BIM `.ifc` (`xd-trich-du-lieu-bim-ifc`), đề cương chỉ dẫn kỹ thuật (`xd-de-cuong-chi-dan-ky-thuat`).

### Tiết kiệm chi phí

- Mỗi việc mở một cuộc chat mới.
- Việc lặp lại (nhật ký, báo cáo tuần) dùng model nhanh, rẻ. Phân tích pháp lý mới dùng model mạnh.
- Không dán cả file lớn vào chat. Chép file vào thư mục rồi bảo AI đọc phần cần.

### Trước khi ký

- Đọc lại toàn bộ báo cáo. Anh là người chịu trách nhiệm, không phải AI.
- Kiểm tra số báo cáo, ngày tháng, khối lượng, kết quả nghiệm thu, ảnh.
- Hồ sơ công trình quân sự hoặc có yêu cầu bảo mật: xác nhận được phép đưa lên công cụ AI trước khi dùng.

---

## Phần 4. Nâng cấp công cụ cho đúng công việc

### 4.1. Nhận bản mới từ người quản lý

```
Cập nhật công cụ xd-core-engines bằng git pull. Trước đó lưu (commit) các thay
đổi tôi đang có trên máy. Nếu xung đột thì dừng lại, giải thích cho tôi, không
tự xóa phần nào. Xong thì chạy kiểm tra.
```

Sau đó khởi động lại Antigravity. Nếu AI báo thiếu thư viện, bấm đúp lại CAI-DAT-WINDOWS.bat.

### 4.2. Tự sửa công cụ khi công việc thay đổi

Mở Antigravity, chọn **Open Folder** đến thư mục công cụ (đường dẫn ở Bước 3, Phần 1). Dán câu sau và điền phần trong dấu < >:

```
Tôi không biết lập trình. Tôi muốn công cụ làm thêm/khác: <mô tả việc, đưa file mẫu>.
Hãy làm theo thứ tự:
1. Hỏi tôi những chỗ chưa rõ.
2. Nói bằng lời thường bạn sẽ đổi gì, chờ tôi đồng ý mới làm.
3. Commit bản hiện tại để còn quay lại được.
4. Sửa, rồi chạy thử trên BẢN SAO dữ liệu, không đụng file gốc của tôi.
5. Cho tôi xem file kết quả để so với mẫu.
6. Tôi nói "đạt" thì mới commit và cập nhật hướng dẫn.
Không đưa dữ liệu công trình vào repo. Không tự điền số liệu, đánh giá.
```

Ví dụ yêu cầu rõ ràng:

- "Báo cáo tuần thêm mục thời tiết tổng hợp, lấy từ file nhật ký. Vị trí: sau mục 4."
- "Làm báo cáo tháng theo file mẫu này."
- "Công trình mới dùng mẫu phụ lục khác, đây là file mẫu."

Mỗi lần chỉ yêu cầu **một việc**.

### 4.3. Sửa hỏng thì quay lại

```
Công cụ đang bị lỗi sau lần sửa vừa rồi. Cho tôi xem lịch sử các lần lưu bằng
lời thường, rồi đưa công cụ về bản lúc còn chạy tốt. Hỏi tôi trước khi làm.
```

### 4.4. Gửi cải tiến cho người quản lý

Công cụ ai cũng xem được trên mạng, nên **không bao giờ đưa dữ liệu công trình, file mẫu của dự án hay thông tin cá nhân lên đó**.

Muốn gửi cải tiến, anh tạo tài khoản https://github.com, nhờ người quản lý cấp quyền, rồi nói:

```
Đẩy các thay đổi lên một nhánh mới trên GitHub (không đẩy vào main), kiểm tra
không có dữ liệu công trình, rồi viết tóm tắt ngắn để tôi gửi người quản lý.
```

---

## Phần 5. Khi gặp trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Báo không ghi được file | Đóng file đang mở trong Word, Excel rồi làm lại |
| AI không biết công cụ, trả lời chung chung | Khởi động lại Antigravity; hỏi "Bạn có skill xd-viec-hang-ngay không?" |
| Báo không có Python | Cài lại Python, tích "Add python.exe to PATH" |
| "Không thấy mẫu…" | Xem lại bảng ở Phần 2: đúng thư mục, đúng tên |
| "Có nhiều mẫu…" | Chuyển bớt file cũ ra khỏi thư mục đó |
| "Phiếu đã có, không ghi đè" | Phiếu tuần đó đã tạo; mở ra điền tiếp |
| Lỗi khác | Chụp màn hình, dán vào chat và hỏi "Lỗi này nghĩa là gì, tôi cần làm gì?" |

## Lưu ý

- Công cụ chưa được chạy thử đầy đủ trên Windows. Lần đầu nên làm cùng người hỗ trợ.
- Báo cáo tuần được viết theo bố cục mẫu của dự án đầu tiên. Mẫu bố cục khác thì phải nâng cấp theo mục 4.2.
- Nên sao lưu thư mục `TVGS-XayDung` hằng tuần.
