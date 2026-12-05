#!/usr/bin/env python3
"""
compare_excel.py - Đối chiếu 2 file Excel và tô màu cảnh báo dòng lỗi lệch.
"""

import argparse
import os
import sys

try:
    import pandas as pd
    from openpyxl import load_workbook
    from openpyxl.styles import PatternFill
except ImportError:
    print("❌ Cần cài đặt pandas và openpyxl: pip install pandas openpyxl")
    sys.exit(1)


def compare_files(file1, file2, key_col, output_path):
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

    # Đánh dấu nguồn gốc
    df1['_source'] = 'File_A'
    df2['_source'] = 'File_B'

    # Ghép 2 bảng lại
    df_all = pd.concat([df1, df2])
    
    # Tìm các bản ghi trùng lặp và giữ lại tất cả (để xem khác biệt)
    # Loại bỏ cột _source khi drop duplicates để biết đúng dữ liệu lệch
    cols_to_check = [c for c in df_all.columns if c != '_source']
    
    # Lấy ra các dòng chỉ có ở File_A hoặc File_B (tức là có sai lệch)
    df_diff = df_all.drop_duplicates(subset=cols_to_check, keep=False)

    if df_diff.empty:
        print("🎉 Tuyệt vời! Hai file hoàn toàn khớp nhau (dựa trên các cột dữ liệu).")
        # Vẫn copy file 1 sang output
        df1.drop(columns=['_source']).to_excel(output_path, index=False)
        return

    print(f"⚠️ Phát hiện {len(df_diff)} dòng sai lệch. Đang tạo file báo cáo...")
    
    # Lưu tạm ra Excel để dùng openpyxl tô màu
    df_diff.to_excel(output_path, index=False)
    
    # Dùng openpyxl để mở file vừa lưu và tô màu đỏ/vàng
    wb = load_workbook(output_path)
    ws = wb.active
    
    red_fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
    yellow_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    
    # Tô màu: Dòng của File A màu Đỏ nhạt, Dòng của File B màu Vàng nhạt
    header = [cell.value for cell in ws[1]]
    try:
        source_idx = header.index('_source') + 1
    except ValueError:
        source_idx = -1
        
    for row in range(2, ws.max_row + 1):
        if source_idx != -1:
            val = ws.cell(row=row, column=source_idx).value
            fill_color = red_fill if val == 'File_A' else yellow_fill
            for col in range(1, ws.max_column + 1):
                ws.cell(row=row, column=col).fill = fill_color

    wb.save(output_path)
    print(f"✅ Đã xuất báo cáo đối chiếu tô màu tại: {output_path}")
    print(" (Màu đỏ = dữ liệu ở File A, Màu vàng = dữ liệu ở File B)")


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
