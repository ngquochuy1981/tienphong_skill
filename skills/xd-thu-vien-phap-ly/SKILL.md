---
name: xd-thu-vien-phap-ly
description: >-
  Dùng khi người dùng hỏi quy định pháp luật, tiêu chuẩn, quy chuẩn về xây dựng (luật,
  nghị định, thông tư, QCVN, TCVN); cần căn cứ pháp lý cho báo cáo, biên bản, văn bản;
  muốn nạp văn bản mới vào thư viện, rà soát thư viện còn thiếu gì, hoặc kiểm tra một
  văn bản còn hiệu lực không.
---

# Thư viện pháp lý xây dựng (`xd-thu-vien-phap-ly`)

Thư viện nằm trong thư mục dữ liệu: `TVGS-XayDung\thu-vien-phap-ly\`

```
DANH_MUC.csv     danh mục văn bản cần có: số hiệu, tên, hiệu lực, tình trạng, ưu tiên, ghi chú
goc\<nhóm>\      file gốc người dùng tải về (01-luat, 02-nghi-dinh, 03-thong-tu,
                 04-quy-chuan, 05-tieu-chuan, 06-dia-phuong, 07-khac)
md\              bản Markdown để tra cứu, mỗi văn bản một file, tên theo số hiệu
RA_SOAT.md       kết quả rà soát lần gần nhất
```

## 1. Lệnh

```bat
python -m core_engines luat ra-soat                          :: còn thiếu văn bản nào, file nào cần kiểm tra
python -m core_engines luat nap                              :: chuyển file mới trong goc\ sang md\ rồi rà soát
python -m core_engines luat danh-muc                         :: in danh mục kèm cột "có file"
python -m core_engines luat tim "nhật ký thi công"           :: tìm điều khoản theo từ khóa (không cần gõ dấu)
python -m core_engines luat tim "nghiệm thu" --so-hieu 207/2026/NĐ-CP
python -m core_engines luat dieu 207/2026/NĐ-CP 12           :: nguyên văn Điều 12
python -m core_engines luat dieu 207/2026/NĐ-CP Phụ lục IV   :: nguyên văn một phụ lục
```

Kết quả `tim` cho biết file và số dòng; cần đọc rộng hơn thì mở thẳng file `.md` đó quanh dòng được chỉ.

## 2. Trả lời câu hỏi pháp lý

1. Xác định công trình thuộc diện nào: quy định hiện hành hay chuyển tiếp (xem `phap_ly_ap_dung` trong phiếu thông tin công trình; trống thì hỏi ngày khởi công, ngày ký hợp đồng).
2. `luat tim` với 2–3 cách diễn đạt khác nhau. Đọc nguyên văn điều tìm được bằng `luat dieu`, đọc cả các khoản xung quanh và điều khoản chuyển tiếp ở cuối văn bản.
3. Trả lời theo khuôn:
   - **Kết luận**: câu trả lời trực tiếp.
   - **Căn cứ**: số hiệu, tên văn bản, điều, khoản, điểm; trích nguyên văn đoạn liên quan trong ngoặc kép.
   - **Lưu ý**: hiệu lực, trường hợp chuyển tiếp, điểm còn phải hiểu theo hướng dẫn của cơ quan có thẩm quyền.
   - **Việc cần làm**: bước tiếp theo cho người dùng (nếu có).

Bắt buộc:

- Chỉ viện dẫn điều khoản đã đọc được trong thư viện ở lần làm việc này. Không viện dẫn theo trí nhớ, kể cả khi "chắc chắn".
- `tim` không ra kết quả hoặc văn bản chưa có trong `md\`: nói rõ "thư viện chưa có văn bản …", nêu tên văn bản nhiều khả năng điều chỉnh (dựa vào `DANH_MUC.csv`) và đề nghị người dùng tải về. Không điền số điều.
- Kết quả có nhãn `HẾT HIỆU LỰC`: chỉ dùng khi đã xác định công trình thuộc diện chuyển tiếp, và phải nói rõ điều đó trong câu trả lời.
- Văn bản có `so_trang_ocr` khác 0 ở đầu file là bản đọc từ scan: trích dẫn phải kèm câu "trích từ bản scan, cần đối chiếu bản gốc".
- Tiêu chuẩn (TCVN) chỉ bắt buộc với công trình khi nằm trong danh mục tiêu chuẩn áp dụng đã được chủ đầu tư chấp thuận; kiểm tra `tieu_chuan_ap_dung_duoc_duyet` trong phiếu thông tin công trình trước khi dùng làm căn cứ nghiệm thu.

## 3. Nạp và rà soát thư viện

Khi người dùng nói đã tải thêm văn bản:

1. Nhắc đặt file vào đúng thư mục nhóm trong `goc\`, tên file nên chứa số hiệu, ví dụ `207_2026_ND-CP quan ly chat luong.pdf`, `QCVN 18_2021_BXD.pdf`. Nên tải bản Word hoặc PDF có lớp chữ; bản scan chỉ dùng khi không còn lựa chọn.
2. Chạy `luat nap`. Công cụ tự nhận số hiệu từ tên file hoặc từ phần đầu văn bản, gắn với dòng tương ứng trong danh mục. File đã nạp thì lần sau không đọc/OCR lại; thêm hoặc sửa dòng trong `DANH_MUC.csv` rồi chạy lại `luat nap` để cập nhật tên và tình trạng.
3. Đọc `RA_SOAT.md` và báo lại cho người dùng bốn việc:
   - văn bản ưu tiên 1 còn thiếu;
   - file đã nạp nhưng chưa có trong danh mục (đề nghị thêm dòng vào `DANH_MUC.csv`);
   - file quá ngắn hoặc phải OCR (đề nghị tìm bản tốt hơn);
   - dòng danh mục có tình trạng "cần kiểm tra" mà nay đã có file: mở phần đầu và phần "Hiệu lực thi hành" của văn bản để xác nhận số hiệu, ngày ban hành, ngày hiệu lực, văn bản bị thay thế; đề xuất nội dung sửa cho các cột tương ứng.
4. Chỉ sửa `DANH_MUC.csv` khi người dùng đồng ý. Cột `da_doi_chieu` do người dùng tự ghi ngày sau khi đã đối chiếu với nguồn chính thức; AI không tự điền cột này.

## 4. Về độ tin cậy của danh mục

`DANH_MUC.csv` ban đầu là danh mục gợi ý, lập vào tháng 12/2026 từ thông tin công bố, **chưa đối chiếu với Công báo**. Số hiệu, ngày hiệu lực của các văn bản ban hành năm 2026 cần được người dùng xác nhận khi tải bản chính thức. Nguồn tải chính thức: Cơ sở dữ liệu quốc gia về văn bản pháp luật (vbpl.vn), Công báo Chính phủ, Cổng thông tin Bộ Xây dựng (moc.gov.vn); tiêu chuẩn mua tại Viện Tiêu chuẩn Chất lượng Việt Nam (tcvn.gov.vn).

Pháp luật thay đổi thường xuyên. Mỗi quý, hoặc khi người dùng nghe tin có văn bản mới, đề nghị rà soát lại nhóm nghị định và thông tư.
