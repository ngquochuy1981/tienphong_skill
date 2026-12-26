#!/usr/bin/env python3
"""
compare_excel.py - Đối chiếu 2 file Excel và tô màu cảnh báo dòng lỗi lệch.
Phần so sánh nằm ở core_engines/so_sanh_excel.py.
"""

import argparse
import os
import sys
from pathlib import Path

for _luong in (sys.stdout, sys.stderr):   # console Windows không in được hết tiếng Việt, emoji
    if hasattr(_luong, "reconfigure"):
        _luong.reconfigure(encoding="utf-8", errors="replace")

try:
    import pandas as pd
    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill
except ImportError:
    print("❌ Cần cài đặt pandas và openpyxl: pip install pandas openpyxl")
    sys.exit(1)

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))   # lib/ của plugin
from core_engines.so_sanh_excel import so_sanh_theo_khoa  # noqa: E402


def tim_sai_lech(df1, df2, key_col) -> list:
    """Các dòng lệch giữa hai bảng theo cột khóa, so trên các cột chung."""
    cot = [c for c in df1.columns if c in df2.columns]
    return so_sanh_theo_khoa(df1.to_dict("records"), df2.to_dict("records"), cot, key_col)


def compare_files(file1, file2, key_col, output_path):
    if os.path.abspath(output_path) in (os.path.abspath(file1), os.path.abspath(file2)):
        print("❌ --output trùng với một trong hai file cần đối chiếu. Chọn tên khác để không ghi đè file gốc.")
        sys.exit(1)

    print(f"🔍 Đang đọc dữ liệu đối chiếu:\n - {file1}\n - {file2}")

    try:
        df1 = pd.read_excel(file1)
        df2 = pd.read_excel(file2)
    except Exception as e:
        print(f"❌ Lỗi đọc file Excel: {e}")
        sys.exit(1)

    if key_col not in df1.columns or key_col not in df2.columns:
        print(f"❌ Cột khóa '{key_col}' không tồn tại trong một trong 2 file!")
        print(f" Cột file 1: {list(df1.columns)}")
        print(f" Cột file 2: {list(df2.columns)}")
        sys.exit(1)

    for ten, df, kia in (("File_A", df1, df2), ("File_B", df2, df1)):
        rieng = [str(c) for c in df.columns if c not in kia.columns]
        if rieng:
            print(f"⚠️ Cột chỉ có ở {ten}, không đối chiếu được: {', '.join(rieng)}")

    lech = tim_sai_lech(df1, df2, key_col)
    if not lech:
        print("🎉 Hai file khớp nhau trên mọi cột chung.")
        # Vẫn copy file 1 sang output
        df1.to_excel(output_path, index=False)
        return

    print(f"⚠️ Phát hiện {len(lech)} dòng sai lệch. Đang tạo file báo cáo...")

    # Lưu tạm ra Excel để dùng openpyxl tô màu
    cot = [*df1.columns, *(c for c in df2.columns if c not in df1.columns), "_source", "_ly_do"]
    pd.DataFrame(lech, columns=cot).to_excel(output_path, index=False)

    wb = load_workbook(output_path)
    ws = wb.active

    red_fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
    yellow_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

    # Tô màu: Dòng của File A màu Đỏ nhạt, Dòng của File B màu Vàng nhạt
    for dong, d in zip(ws.iter_rows(min_row=2), lech):
        for cell in dong:
            cell.fill = red_fill if d["_source"] == "File_A" else yellow_fill

    wb.save(output_path)
    wb.close()
    print(f"✅ Đã xuất báo cáo đối chiếu tô màu tại: {output_path}")
    print(" (Màu đỏ = dữ liệu ở File A, Màu vàng = dữ liệu ở File B; cột _ly_do ghi khác ở đâu)")


def main():
    parser = argparse.ArgumentParser(description="Đối chiếu 2 file Excel và highlight sai lệch.")
    parser.add_argument("--file1", required=True, help="Đường dẫn file A (chuẩn)")
    parser.add_argument("--file2", required=True, help="Đường dẫn file B (cần kiểm tra)")
    parser.add_argument("--key", required=True, help="Tên cột dùng làm khóa đối chiếu (VD: 'ma_cong_viec')")
    parser.add_argument("--output", required=True, help="Đường dẫn lưu file kết quả .xlsx")
    args = parser.parse_args()

    compare_files(args.file1, args.file2, args.key, args.output)


if __name__ == "__main__":
    main()
