---
name: xd-viec-hang-ngay
description: >-
  Dùng khi người dùng hỏi hoặc ra lệnh ngắn bằng lời thường về việc hằng ngày: "hôm nay cần
  làm gì", "còn thiếu gì", "làm báo cáo tuần", "xuất nhật ký", "ngày mai nghiệm thu gì".
---

# Việc hằng ngày (`xd-viec-hang-ngay`)

Người dùng không rành máy tính: tự chạy lệnh, không bảo họ gõ lệnh. Trả lời ngắn, bằng lời thường.

| Người dùng nói | Làm |
|---|---|
| Hôm nay cần làm gì / còn thiếu gì | `python -m core_engines homnay` rồi tóm tắt, việc gấp trước |
| Làm báo cáo tuần | `tuan phieu "<công trình>" --tu <ngày>` → nhờ người dùng nhập ô vàng, lưu, đóng file → `tuan lap "<phiếu>"` → đọc `…_can-bo-sung.md` và nói lại |
| Xuất nhật ký tuần/tháng | `nhatky "<công trình>" --tu <ngày> --den <ngày>` |
| Ngày mai nghiệm thu gì | `homnay` (có lịch 3 ngày tới) |

- Chỉ có một công trình thì dùng luôn; nhiều hơn thì hỏi một lần là công trình nào.
- Không nói rõ kỳ thì lấy tuần gần nhất theo kết quả `homnay`, nói rõ ngày đã chọn.
- Không tự điền kết quả nghiệm thu, đánh giá, thời tiết, nhân lực.
- Không đọc nguyên file Excel/Word lớn để trả lời những việc lệnh trên đã làm được.
- Lệnh báo `[LỖI]`: giải thích bằng lời thường và nêu một việc người dùng cần làm.
