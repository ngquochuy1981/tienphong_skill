---
name: xd-tien-do
description: >-
  Dùng khi cần theo dõi, đánh giá hoặc báo cáo tiến độ thi công: so sánh kế hoạch với
  thực tế, tính tỷ lệ hoàn thành và số ngày nhanh/chậm, nhận diện hạng mục có nguy cơ
  chậm, lập bảng khối lượng – tiến độ dạng Excel, soạn nhận xét và kiến nghị về tiến độ.
---

# Quản lý tiến độ thi công (`xd-tien-do`)

## 1. Dữ liệu cần có

| Dữ liệu | Thường nằm ở | Nếu thiếu |
|---|---|---|
| Tiến độ được duyệt (tiến độ hợp đồng hoặc tiến độ điều chỉnh gần nhất) | file Excel / PDF xuất từ MS Project | hỏi người dùng; không tự dựng tiến độ gốc |
| Khối lượng hợp đồng theo hạng mục | bảng khối lượng hợp đồng | hỏi |
| Thực tế đến ngày chốt số liệu | nhật ký, biên bản nghiệm thu, bảng khối lượng nhà thầu báo cáo | tổng hợp theo skill `xd-nhat-ky-cong-trinh` |
| Các mốc hợp đồng | `tien_do.cac_moc_chinh` trong phiếu thông tin công trình | hỏi |

Ghi rõ **ngày chốt số liệu** và **bản tiến độ dùng để so sánh** (số, ngày duyệt) ở đầu mọi bảng và báo cáo.

## 2. Tính toán (chạy bằng Python hoặc công thức Excel)

Lập bảng theo từng công việc/hạng mục:

| Mã | Hạng mục | ĐV | KL hợp đồng | KL kế hoạch đến ngày chốt | KL thực hiện lũy kế | % hoàn thành | % kế hoạch | Chênh lệch | Bắt đầu KH | Kết thúc KH | Bắt đầu TT | Kết thúc TT / dự kiến | Số ngày chậm (+) / nhanh (–) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

- `% hoàn thành = KL thực hiện lũy kế / KL hợp đồng`; `% kế hoạch = KL kế hoạch đến ngày chốt / KL hợp đồng`; `Chênh lệch = % hoàn thành − % kế hoạch`.
- Công việc đã xong: `số ngày chậm = kết thúc thực tế − kết thúc kế hoạch`.
- Công việc đang làm: ước ngày kết thúc theo năng suất thực tế của 2–4 tuần gần nhất (`KL còn lại / năng suất bình quân ngày`), ghi rõ đây là **dự báo** và nêu năng suất đã dùng.
- Tỷ lệ hoàn thành toàn công trình: chỉ tính khi có trọng số (giá trị hợp đồng của từng hạng mục). Không có giá trị thì không cộng trung bình các tỷ lệ; báo theo từng hạng mục.
- Khối lượng thực hiện lấy theo số đã được TVGS xác nhận/nghiệm thu. Số nhà thầu báo mà chưa xác nhận để cột riêng "nhà thầu báo cáo".

Kiểm tra trước khi dùng: KL thực hiện không vượt KL hợp đồng (nếu vượt, ghi chú phát sinh); ngày bắt đầu không sau ngày kết thúc; đơn vị tính thống nhất.

## 3. Nhận định

Xếp các hạng mục vào ba nhóm, tiêu chí nêu rõ trong báo cáo:

- **Đạt tiến độ**: chênh lệch ≥ 0 hoặc chậm trong mức người dùng chấp nhận (mặc định hỏi; nếu không có thì dùng 5% hoặc 3 ngày và ghi rõ là ngưỡng giả định).
- **Chậm**: nêu số ngày, khối lượng thiếu.
- **Nguy cơ ảnh hưởng mốc hợp đồng**: hạng mục chậm nằm trên chuỗi công việc nối tiếp tới mốc (đường găng) hoặc dự báo kết thúc sau mốc.

Với mỗi hạng mục chậm, ghi nguyên nhân **có trong dữ liệu** (số ngày mưa theo nhật ký, thiếu nhân lực so với biện pháp, chờ vật tư, chờ xử lý thiết kế, chờ mặt bằng…) kèm nguồn. Không có dữ liệu về nguyên nhân thì ghi "chưa rõ nguyên nhân – đề nghị nhà thầu giải trình". Việc quy trách nhiệm chậm tiến độ cho bên nào thuộc thẩm quyền các bên theo hợp đồng: AI chỉ trình bày dữ kiện.

Kiến nghị viết cụ thể: tăng bao nhiêu tổ đội/ca, hạng mục nào, đến ngày nào phải đạt khối lượng nào; đề nghị nhà thầu lập tiến độ bù hoặc tiến độ điều chỉnh trình chủ đầu tư khi cần. Điều kiện và thẩm quyền điều chỉnh tiến độ, gia hạn hợp đồng: tra thư viện (từ khóa "điều chỉnh tiến độ", "gia hạn thời gian thực hiện hợp đồng") và điều khoản hợp đồng thi công.

## 4. Sản phẩm

1. Bảng theo dõi tiến độ dạng Excel:
   ```bat
   python -m core_engines md2xlsx "03-ket-qua-md\2026-11-30_tien-do.md" "04-bao-cao\2026-11-30_tien-do.xlsx"
   ```
   Có mẫu trong `mau\tien-do\` thì điền theo mẫu bằng lệnh `render`.
2. Biểu đồ kế hoạch – thực tế theo hạng mục: `plot_charts.py` (skill `xd-excel`), chèn vào báo cáo bằng `![...](...)`.
3. Mục "Tiến độ" trong báo cáo định kỳ (skill `xd-bao-cao-thi-cong`) hoặc báo cáo tiến độ riêng gồm: căn cứ so sánh và ngày chốt; bảng tổng hợp; hạng mục chậm và nguyên nhân; dự báo so với mốc hợp đồng; kiến nghị.
