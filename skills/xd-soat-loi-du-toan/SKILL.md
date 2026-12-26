---
name: xd-soat-loi-du-toan
description: >-
  Dùng khi cần soát lỗi nội bộ cho bảng dự toán hoặc tiên lượng mời thầu (BOQ) có đơn giá:
  kiểm tra phép nhân khối lượng × đơn giá, dòng trống/bằng 0/số âm, đơn vị tính ghi không
  thống nhất, dòng trùng lặp, đơn giá lệch bất thường trong cùng nhóm và tỷ trọng mục
  trọn gói. Không tự bịa đơn giá thị trường.
---

# Soát lỗi dự toán và BOQ (`xd-soat-loi-du-toan`)

Rà soát nhanh tính nhất quán bên trong bảng dự toán hoặc BOQ trước khi nộp hoặc thẩm tra. Script xử lý các lỗi cơ học; kỹ sư tập trung vào phần phạm vi bị thiếu và sự hợp lý của cách đo bóc.

## 1. Thông tin cần thu thập

Hỏi gọn một lượt nếu còn thiếu. Không tự đưa ra đơn giá thị trường hay giá "tham khảo thông thường":

- **Bảng khối lượng – đơn giá:** Mã hiệu, tên công tác, khối lượng, đơn vị tính, đơn giá và thành tiền (tốt nhất ở dạng `.csv`).
- **Thông tin công trình:** Loại công trình và địa điểm xây dựng.
- **Cơ sở đo bóc:** Phiên bản bản vẽ dùng để bóc khối lượng và phạm vi đã loại trừ.
- **Cơ sở giá:** Mốc thời gian lập giá, đơn giá nhân công/ca máy đã gồm phụ cấp hay chưa.

## 2. Quy trình kiểm tra

1. Nếu dữ liệu đã ở dạng `.csv` theo mẫu [templates/du-toan.csv](templates/du-toan.csv), chạy script:
   ```powershell
   py -3 scripts\check_rates.py du-toan.csv
   ```
   Script kiểm tra: phép nhân `khối lượng × đơn giá` so với `thành tiền`, ô trống/bằng 0/số âm, đơn vị tính viết nhiều kiểu (`m2`/`m²`, `md`/`m`), tên công tác trùng nhau, đơn giá lệch quá xa trung vị cùng nhóm (mặc định gấp/kém 3 lần) và tỷ trọng mục trọn gói.
2. Đọc kết quả script rồi rà tiếp các lỗi nghiệp vụ:
   - Các dòng có khối lượng và đơn giá không khớp quy mô công tác.
   - Hạng mục dễ bị bỏ sót theo [references/hang-muc-de-bo-sot.md](references/hang-muc-de-bo-sot.md).
   - Các công tác tương tự nhau nhưng dùng hai cơ sở tính giá khác nhau.
3. Trình bày kết quả thành bảng: `Vị trí dòng` | `Lỗi phát hiện` | `Ảnh hưởng / cần kiểm tra gì`, xếp theo mức độ ảnh hưởng đến giá trị tổng.
4. Kết thúc bằng danh sách 3 số liệu quan trọng nhất người dùng cần tự kiểm chứng lại bằng dữ liệu dự án/định mức riêng. Không kết luận một đơn giá là "đúng giá thị trường" hay "đắt/rẻ theo vùng".

## 3. Tài liệu trong skill

- [scripts/check_rates.py](scripts/check_rates.py) — Script Python soát lỗi cơ học bảng dự toán/BOQ (chỉ dùng thư viện chuẩn, hỗ trợ tiếng Việt).
- [templates/du-toan.csv](templates/du-toan.csv) — Mẫu CSV minh họa.
- [references/hang-muc-de-bo-sot.md](references/hang-muc-de-bo-sot.md) — Danh mục các đầu việc thường bị quên khi lập dự toán.

## 4. Lưu ý nghiệp vụ

AI không thay thế hệ thống định mức nhà nước hay bảng giá địa phương; luôn đối chiếu lại với đơn giá, thông báo giá chính thức và hồ sơ thiết kế trước khi phát hành.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `unit-rate-sanity-check`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
