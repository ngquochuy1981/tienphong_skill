#!/usr/bin/env python3
"""
recalc.py – Tự động tính toán lại công thức và quét lỗi Excel bằng LibreOffice & openpyxl.

Cách dùng:
    python scripts/recalc.py --input output/report.xlsx              (ghi ra output/report_recalc.xlsx)
    python scripts/recalc.py --input output/report.xlsx --in-place   (ghi đè file gốc)
"""

import argparse
import os
import subprocess
import sys
import shutil
import tempfile

for _luong in (sys.stdout, sys.stderr):   # console Windows không in được hết tiếng Việt, emoji
    if hasattr(_luong, "reconfigure"):
        _luong.reconfigure(encoding="utf-8", errors="replace")

try:
    from openpyxl import load_workbook
except ImportError:
    print("❌ Chưa cài openpyxl. Chạy: pip install openpyxl")
    sys.exit(1)


def _find_soffice() -> str:
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/bin/soffice",
        "/usr/local/bin/soffice",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    found = shutil.which("soffice")
    if found:
        return found
    return None


def _ten_moi(excel_path: str) -> str:
    """'bao_cao.xlsx' -> 'bao_cao_recalc.xlsx' (đã có thì '_recalc_v2'...), không ghi đè bản cũ."""
    goc = os.path.splitext(excel_path)[0] + "_recalc"
    ten, n = goc + ".xlsx", 2
    while os.path.exists(ten):
        ten, n = f"{goc}_v{n}.xlsx", n + 1
    return ten


def _trong_dau_vao(excel_path: str) -> bool:
    return "01-dau-vao" in os.path.dirname(os.path.abspath(excel_path)).replace("\\", "/").lower().split("/")


def force_recalculate(excel_path: str, output_path: str) -> bool:
    """Tính lại công thức bằng LibreOffice (chạy ngầm), ghi kết quả ra `output_path`."""
    soffice = _find_soffice()
    if not soffice:
        print("⚠️ Cảnh báo: Không tìm thấy LibreOffice. Bỏ qua bước ép tính toán công thức.")
        print("  Tải LibreOffice tại https://www.libreoffice.org, hoặc mở và lưu lại file bằng Excel.")
        return False

    print(f"🔄 Đang dùng LibreOffice để ép tính toán lại công thức cho: {os.path.basename(excel_path)}")

    with tempfile.TemporaryDirectory() as tmp_dir:
        # Chạy convert-to xlsx để LibreOffice lưu lại file kèm cache các giá trị công thức đã tính toán
        cmd = [soffice, "--headless", "--convert-to", "xlsx", "--outdir", tmp_dir, excel_path]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
        except subprocess.TimeoutExpired:
            print("❌ LibreOffice bị timeout (>45 giây).")
            return False
        except subprocess.CalledProcessError as e:
            print(f"❌ Lỗi chạy LibreOffice: {e.stderr.decode('utf-8', errors='ignore')}")
            return False
        except OSError as e:
            print(f"❌ Không chạy được LibreOffice: {e}")
            return False

        # Tên file đầu ra mặc định của LibreOffice
        out_filename = os.path.splitext(os.path.basename(excel_path))[0] + ".xlsx"
        tmp_out_path = os.path.join(tmp_dir, out_filename)
        if not os.path.exists(tmp_out_path):
            print("❌ LibreOffice chạy xong nhưng không tạo ra file đầu ra.")
            return False
        shutil.copyfile(tmp_out_path, output_path)
        print(f"✅ Đã tính toán lại, kết quả ở: {output_path}")
        return True


ERROR_VALUES = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NULL!", "#NUM!", "#CALC!", "#SPILL!"}


def scan_formula_errors(excel_path: str) -> int:
    """Quét giá trị đã lưu của mọi ô, đếm và in các ô lỗi công thức (xem ERROR_VALUES)."""
    print(f"🔍 Đang quét lỗi công thức trong file: {os.path.basename(excel_path)}")
    error_count = 0
    wb = load_workbook(excel_path, data_only=True)
    try:
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value in ERROR_VALUES:
                        print(f"  ❌ Phát hiện lỗi [{cell.value}] tại Sheet '{ws.title}', ô {cell.coordinate}")
                        error_count += 1
    finally:
        wb.close()

    if error_count == 0:
        print("🎉 Không phát hiện lỗi công thức nào.")
    else:
        print(f"⚠️ Đã phát hiện tổng cộng {error_count} lỗi công thức cần được xử lý.")

    return error_count


def main():
    parser = argparse.ArgumentParser(description="Tính toán lại công thức và quét lỗi Excel (mặc định ghi ra bản _recalc mới).")
    parser.add_argument("--input", required=True, help="Đường dẫn đến file Excel .xlsx")
    parser.add_argument("--output", help="Nơi ghi bản đã tính lại (mặc định: <tên file>_recalc.xlsx cạnh file gốc)")
    parser.add_argument("--in-place", "--ghi-de", action="store_true", dest="in_place",
                        help="Ghi đè lên chính file gốc (không áp dụng cho file trong 01-dau-vao)")
    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    if not os.path.isfile(input_path):
        print(f"❌ File không tồn tại: {input_path}")
        sys.exit(1)

    if args.in_place:
        if args.output:
            parser.error("chỉ dùng một trong hai: --output hoặc --in-place")
        if _trong_dau_vao(input_path):
            print("❌ File nằm trong 01-dau-vao (hồ sơ gốc) nên không được ghi đè. Bỏ --in-place để ghi ra bản mới.")
            sys.exit(1)
        if not input_path.lower().endswith(".xlsx"):
            print("❌ Chỉ ghi đè được file .xlsx: kết quả của LibreOffice là .xlsx, ghi vào đuôi khác sẽ hỏng file.")
            sys.exit(1)
        output_path = input_path
    elif args.output:
        output_path = os.path.abspath(args.output)
        if os.path.exists(output_path):
            print(f"❌ Đã có file {output_path}. Chọn tên khác, hoặc dùng --in-place nếu muốn ghi đè file gốc.")
            sys.exit(1)
    else:
        output_path = _ten_moi(input_path)
        if _trong_dau_vao(input_path):
            # không thêm file vào hồ sơ gốc: lệnh nhatky/tuan lấy dữ liệu theo tên file trong thư mục này
            output_path = _ten_moi(os.path.join(os.getcwd(), os.path.basename(input_path)))
            if _trong_dau_vao(output_path):
                print("❌ File nằm trong 01-dau-vao: ghi rõ nơi lưu bản tính lại bằng --output.")
                sys.exit(1)

    # 1. Ép tính toán lại
    da_tinh = force_recalculate(input_path, output_path)

    # 2. Quét lỗi
    if not da_tinh:
        print("ℹ️ Chưa tính lại được: chỉ quét giá trị lưu sẵn trong file, ô công thức chưa từng được tính sẽ bị bỏ sót.")
    errors = scan_formula_errors(output_path if da_tinh else input_path)

    if errors > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
