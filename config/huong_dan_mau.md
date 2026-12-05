# Thư mục mẫu báo cáo

Đặt các file mẫu Word/Excel đang dùng ở Viện hoặc ở dự án vào đúng thư mục con:

| Thư mục | Loại mẫu |
|---|---|
| `bao-cao-dinh-ky/` | Báo cáo giám sát tuần, tháng, quý, giai đoạn, hoàn thành |
| `bao-cao-dot-xuat/` | Báo cáo đột xuất, báo cáo sự cố, văn bản kiến nghị |
| `nhat-ky/` | Nhật ký thi công, nhật ký giám sát |
| `tien-do/` | Bảng tiến độ, báo cáo tiến độ, bảng khối lượng |
| `an-toan-lao-dong/` | Biên bản kiểm tra an toàn, báo cáo an toàn – vệ sinh môi trường |
| `nghiem-thu/` | Biên bản nghiệm thu công việc, giai đoạn, hạng mục |
| `ho-so-phap-ly/` | Danh mục hồ sơ, văn bản trả lời, tờ trình |
| `khac/` | Mẫu khác |

Đặt tên file rõ nghĩa, ví dụ `bao-cao-thang_mau-Vien.docx`.

## Hai cách AI dùng mẫu

1. **Mẫu thường (không cần sửa gì).** AI đọc mẫu để lấy đúng bố cục, đề mục, bảng biểu, rồi viết báo cáo mới theo bố cục đó và xuất ra Word/PDF. Trình bày do công cụ dựng lại nên gần giống chứ không giống tuyệt đối mẫu gốc.

2. **Mẫu có ô điền `{{ten_bien}}`.** Muốn giữ nguyên 100% trình bày (logo, khung, font), mở mẫu và thay những chỗ cần điền bằng `{{ten_bien}}`, ví dụ `{{ten_cong_trinh}}`, `{{ky_bao_cao}}`, `{{nhan_xet_chat_luong}}`. Bảng nhiều dòng trong Word dùng cú pháp `{%tr for d in cong_viec %}` … `{%tr endfor %}`; trong Excel đặt `__TABLE_START__` ở ô đầu của dòng dữ liệu. AI sẽ điền bằng lệnh `render`.

Xem máy đang có những mẫu nào: `python -m core_engines mau`
