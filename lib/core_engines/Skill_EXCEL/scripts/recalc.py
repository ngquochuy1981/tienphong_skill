#!/usr/bin/env python3
"""
recalc.py – Tự động tính toán lại công thức và quét lỗi Excel bằng LibreOffice & openpyxl.

Cách dùng:
    python scripts/recalc.py --input output/report.xlsx
"""

import argparse
import os
import subprocess
import sys
import shutil
import tempfile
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


def force_recalculate(excel_path: str) -> bool:
    """
    Sử dụng LibreOffice ở chế độ headless để ép tính toán lại công thức trong file Excel.
    """
    soffice = _find_soffice()
    if not soffice:
        print("⚠️ Cảnh báo: Không tìm thấy LibreOffice. Bỏ qua bước ép tính toán công thức.")
        print("  Cài đặt LibreOffice để tự động tính toán lại: brew install --cask libreoffice")
        return False

    print(f"🔄 Đang dùng LibreOffice để ép tính toán lại công thức cho: {os.path.basename(excel_path)}")
    
    with tempfile.TemporaryDirectory() as tmp_dir:
        # Chạy convert-to xlsx để LibreOffice lưu lại file kèm cache các giá trị công thức đã tính toán
        cmd = [soffice, "--headless", "--convert-to", "xlsx", "--outdir", tmp_dir, excel_path]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=45)
            
            # Tên file đầu ra mặc định của LibreOffice
            out_filename = os.path.splitext(os.path.basename(excel_path))[0] + ".xlsx"
            tmp_out_path = os.path.join(tmp_dir, out_filename)
            
            if os.path.exists(tmp_out_path):
                # Copy đè lại file gốc
                shutil.copy2(tmp_out_path, excel_path)
                print("✅ Đã tính toán lại và cập nhật cache công thức thành công.")
                return True
            else:
                print("❌ LibreOffice chạy thành công nhưng không tạo ra file đầu ra.")
                return False
        except subprocess.TimeoutExpired:
            print("❌ LibreOffice bị timeout (>45 giây).")
            return False
        except subprocess.CalledProcessError as e:
            print(f"❌ Lỗi chạy LibreOffice: {e.stderr.decode('utf-8', errors='ignore')}")
            return False


def scan_formula_errors(excel_path: str) -> int:
    """
    Mở file Excel ở chế độ data_only=True để quét các lỗi công thức như #REF!, #DIV/0!, #VALUE!, #NAME?, #N/A.
    """
    print(f"🔍 Đang quét lỗi công thức trong file: {os.path.basename(excel_path)}")
    wb = load_workbook(excel_path, data_only=True)
    
    error_keywords = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A"}
    error_count = 0

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        for row in range(1, ws.max_row + 1):
            for col in range(1, ws.max_column + 1):
                cell_value = ws.cell(row=row, column=col).value
                if cell_value in error_keywords:
                    cell_coord = ws.cell(row=row, column=col).coordinate
                    print(f"  ❌ Phát hiện lỗi [{cell_value}] tại Sheet '{sheet_name}', ô {cell_coord}")
                    error_count += 1

    if error_count == 0:
        print("🎉 Tuyệt vời! Không phát hiện lỗi công thức nào.")
    else:
        print(f"⚠️ Đã phát hiện tổng cộng {error_count} lỗi công thức cần được xử lý.")
        
    return error_count


def main():
    parser = argparse.ArgumentParser(description="Tính toán lại công thức và quét lỗi Excel.")
    parser.add_argument("--input", required=True, help="Đường dẫn đến file Excel .xlsx")
    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    if not os.path.isfile(input_path):
        print(f"❌ File không tồn tại: {input_path}")
        sys.exit(1)

    # 1. Ép tính toán lại
    force_recalculate(input_path)

    # 2. Quét lỗi
    errors = scan_formula_errors(input_path)
    
    if errors > 0:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
