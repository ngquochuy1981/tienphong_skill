---
name: xd-trich-du-lieu-bim-ifc
description: >-
  Dùng khi cần viết và chạy script Python bằng thư viện IfcOpenShell để trích xuất danh
  sách cấu kiện, thuộc tính (Psets) và khối lượng từ file mô hình BIM .ifc (Revit,
  ArchiCAD, Tekla...) sang CSV, Excel hoặc JSON; có gom nhóm cộng tổng và báo rõ mọi phần
  tử bị bỏ qua hoặc thiếu thuộc tính.
---

# Trích xuất dữ liệu từ mô hình BIM IFC (`xd-trich-du-lieu-bim-ifc`)

Tạo script Python lặp lại được để lấy bảng thống kê cửa, khối lượng bê tông, danh sách không gian hoặc bộ thuộc tính (`Psets`) từ file `.ifc` ra Excel/CSV/JSON thay vì kiểm tra thủ công.

## 1. Thông tin cần thu thập

Hỏi gọn trong một lượt những mục chưa có (nếu có sẵn file `.ifc`, đọc kiểm tra cấu trúc trước rồi mới hỏi phần còn thiếu):

- **Mục tiêu trích xuất:** Bảng cửa, khối lượng bê tông, danh sách phòng hay kiểm tra mô hình.
- **File mô hình:** Đường dẫn `.ifc`, phiên bản schema (`IFC2X3`/`IFC4`) và phần mềm xuất file.
- **Loại cấu kiện:** `IfcWall`, `IfcDoor`, `IfcSlab`, `IfcSpace`... hoặc tên tiếng Việt.
- **Thuộc tính / khối lượng** cần lấy (`PropertySets`, `QuantitySets`, `Attributes`).
- **Cách gom nhóm cộng tổng:** Theo tầng, chủng loại, vật liệu hoặc thuộc tính riêng.
- **Định dạng đầu ra:** `CSV`, `Excel` (`.xlsx`) hay `JSON` và các cột mong muốn.

## 2. Quy trình thực hiện

1. Nếu file sẵn có và máy đã cài `ifcopenshell`, chạy lệnh khảo sát trước: phiên bản schema, tên dự án, danh sách tầng (`IfcBuildingStorey`) và số lượng cấu kiện theo từng lớp để biết chính xác mô hình đang có những `Pset`/`Qto` nào.
2. Viết script Python rõ ràng, chú thích ngắn các khái niệm IFC đang dùng:
   - Mở file, in thông tin schema và tên dự án.
   - Tách hàm lọc cấu kiện và trích thuộc tính để dễ sửa lại về sau.
   - Gom nhóm, cộng tổng đúng đơn vị và ghi tiêu đề cột rõ đơn vị.
   - In báo cáo tóm tắt: tổng số cấu kiện tìm thấy, số bị bỏ qua, số thiếu thuộc tính và lớp chưa nhận diện.
3. **Không làm lỗi chương trình hoặc âm thầm bỏ qua cấu kiện thiếu thuộc tính** — phải ghi nhận rõ vào báo cáo tóm tắt.
4. Ưu tiên đọc khối lượng từ `QuantitySets` có sẵn; chỉ tính từ hình học khi người dùng yêu cầu và phải lưu ý kết quả phụ thuộc cách dựng mô hình.
5. Chạy thử trên file thực tế (nếu có) và báo cáo lại bảng tóm tắt kết quả.

## 3. Lưu ý nghiệp vụ

Khối lượng trích từ mô hình BIM phụ thuộc chặt chẽ vào quy chuẩn dựng hình; tuyệt đối không dùng thẳng làm khối lượng đấu thầu/thanh toán khi chưa đối chiếu lại với bản vẽ thiết kế.

---

*Nguồn tham khảo: Việt hóa và điều chỉnh cho TVGS Việt Nam từ Constructelligence (`constructelligence-lab/construction-agent-skills`, `ifc-data-extraction-script`), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).*
