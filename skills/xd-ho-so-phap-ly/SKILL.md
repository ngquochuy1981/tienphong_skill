---
name: xd-ho-so-phap-ly
description: >-
  Dùng khi cần rà soát, hoàn thiện hồ sơ pháp lý và hồ sơ quản lý chất lượng của công
  trình; lập báo cáo, biên bản theo mẫu quy định trong nghị định, thông tư; soạn văn
  bản tư vấn, trả lời chủ đầu tư, nhà thầu, cơ quan quản lý; chuẩn bị hồ sơ nghiệm thu,
  hồ sơ hoàn thành công trình.
---

# Hồ sơ pháp lý công trình (`xd-ho-so-phap-ly`)

Mọi căn cứ pháp lý trong skill này lấy qua skill `xd-thu-vien-phap-ly`. Bước đầu tiên của mọi việc là xác định công trình áp dụng quy định hiện hành hay quy định chuyển tiếp (mục `phap_ly_ap_dung` của phiếu thông tin công trình).

## 1. Rà soát hồ sơ

**Lập danh mục chuẩn cho công trình (làm một lần, lưu `00-thong-tin\danh-muc-ho-so.md`).**

Lấy `mau\ho-so-phap-ly\khung_ho_so_phap_ly.csv` làm khung đầu mục ban đầu (7 nhóm). Khung này rút từ danh mục của một gói thầu cung cấp, lắp đặt thiết bị, chưa đối chiếu với quy định: giữ thứ tự, thêm hoặc đánh dấu "không áp dụng" theo từng công trình.

1. Tra thư viện danh mục hồ sơ theo quy định (tìm "danh mục hồ sơ hoàn thành công trình", "hồ sơ quản lý chất lượng", "điều kiện khởi công", "điều kiện nghiệm thu"). Chép đúng các đầu mục kèm số hiệu, điều, phụ lục.
2. Bổ sung yêu cầu riêng theo hợp đồng và theo loại, cấp công trình, nguồn vốn. Có mẫu của đơn vị trong `mau\ho-so-phap-ly\` thì gộp vào.
3. Chia nhóm theo giai đoạn: chuẩn bị đầu tư và thiết kế; điều kiện khởi công; quản lý chất lượng trong thi công (vật liệu, thí nghiệm, nghiệm thu công việc – giai đoạn, nhật ký, bản vẽ hoàn công); an toàn – môi trường – phòng cháy; nghiệm thu hoàn thành và bàn giao.

**Đối chiếu.** Chuyển hồ sơ hiện có sang Markdown (`convert`), rồi lập bảng:

| STT | Hồ sơ theo quy định | Căn cứ | Bên lập | Tình trạng | File / số – ngày văn bản | Nhận xét |
|---|---|---|---|---|---|---|

- *Tình trạng*: có và đạt / có nhưng thiếu sót / chưa có / không áp dụng (nêu lý do).
- Kiểm tra hình thức từng văn bản: đủ chữ ký, dấu, ngày tháng; thẩm quyền người ký; ngày tháng hợp lý về trình tự (ví dụ nghiệm thu vật liệu trước khi đưa vào sử dụng, kết quả thí nghiệm có trước nghiệm thu, biên bản không ghi ngày trước ngày khởi công).
- Kiểm tra nhất quán giữa các văn bản: tên công trình, hạng mục, số hợp đồng, khối lượng, mác vật liệu so với thiết kế được duyệt.
- Văn bản là bản scan/OCR: các nhận xét về số liệu phải ghi "cần đối chiếu bản gốc".

Kết quả: bảng rà soát (xuất Excel bằng `md2xlsx`) và báo cáo ngắn gồm các thiếu sót xếp theo mức ảnh hưởng (cản trở nghiệm thu/thanh toán → cần bổ sung → hoàn thiện hình thức), bên chịu trách nhiệm bổ sung, hạn đề nghị.

## 2. Lập báo cáo, biên bản theo mẫu quy định

1. Tìm mẫu trong thư viện: `python -m core_engines luat tim "mẫu báo cáo …"` rồi `luat dieu <số hiệu> Phụ lục <số>` để lấy nguyên văn mẫu.
2. Giữ nguyên tên gọi, thứ tự các mục và câu chữ cố định của mẫu. Chỉ điền phần nội dung.
3. Điền từ phiếu thông tin công trình và dữ liệu trong `02-md\`. Mục chưa đủ dữ liệu ghi `[chưa có – cần bổ sung]`.
4. Dưới tiêu đề hoặc ở phần căn cứ ghi đúng văn bản quy định mẫu đó.
5. Biên bản nghiệm thu: thành phần ký, điều kiện nghiệm thu, nội dung kết luận lấy theo điều khoản đã tra và theo hợp đồng; AI soạn nội dung, kết luận "đồng ý/không đồng ý nghiệm thu" do các bên quyết định.

Thư viện chưa có văn bản chứa mẫu: báo người dùng tải về (nêu tên văn bản theo `DANH_MUC.csv`); trong lúc chờ có thể soạn theo mẫu của đơn vị trong thư mục `mau\`, ghi chú "chưa đối chiếu mẫu theo quy định".

## 3. Văn bản tư vấn, trả lời

Dùng khi chủ đầu tư, nhà thầu hoặc cơ quan quản lý hỏi, hoặc TVGS cần kiến nghị.

1. Xác định câu hỏi cần trả lời, người hỏi, thời hạn. Đọc văn bản đến (chuyển sang Markdown nếu là PDF/ảnh).
2. Tra thư viện theo quy trình ở skill `xd-thu-vien-phap-ly`; đọc điều khoản hợp đồng liên quan nếu người dùng đã cung cấp hợp đồng.
3. Soạn theo bố cục:
   - khối `:::quoc-hieu` (cơ quan, số, địa danh – ngày) và dòng "Kính gửi";
   - văn bản đến đang trả lời (số, ngày, trích yếu);
   - ý kiến của TVGS: trả lời trực tiếp từng câu hỏi;
   - căn cứ: số hiệu, điều, khoản, trích nguyên văn; điều khoản hợp đồng;
   - kiến nghị và thời hạn;
   - nơi nhận, khối `:::chu-ky`.
4. Phân biệt rõ trong bài: điều pháp luật quy định (có trích dẫn) – điều hợp đồng quy định – ý kiến chuyên môn của TVGS. Vấn đề vượt thẩm quyền TVGS (phê duyệt điều chỉnh thiết kế, gia hạn hợp đồng, xử phạt) thì kiến nghị bên có thẩm quyền xem xét, không kết luận thay.
5. Vấn đề pháp luật chưa quy định rõ hoặc các văn bản mâu thuẫn nhau: nêu cả hai cách hiểu kèm căn cứ, đề xuất hỏi ý kiến cơ quan chuyên môn về xây dựng, không chọn thay người dùng.

Thể thức văn bản hành chính: tra Nghị định về công tác văn thư trong thư viện khi người dùng yêu cầu đúng thể thức.

## 4. Xuất bản

```bat
python -m core_engines md2docx "03-ket-qua-md\<tên>.md" "04-bao-cao\<tên>.docx"
python -m core_engines md2pdf  "03-ket-qua-md\<tên>.md" "04-bao-cao\<tên>.pdf" --kem-docx
python -m core_engines md2xlsx "03-ket-qua-md\<bảng rà soát>.md" "04-bao-cao\<bảng rà soát>.xlsx"
```

Bàn giao kèm: danh sách điều khoản đã viện dẫn (số hiệu, điều, tình trạng hiệu lực), các chỗ còn `[chưa có]`, và những điểm cần kỹ sư quyết định trước khi ký.
