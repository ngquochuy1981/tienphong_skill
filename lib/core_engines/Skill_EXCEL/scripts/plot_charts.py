#!/usr/bin/env python3
"""
plot_charts.py - Sinh biểu đồ từ dữ liệu báo cáo (khối lượng, tiến độ, nhân lực) bằng matplotlib/seaborn.
Tự động lưu ra ảnh .png để chèn vào Excel hoặc PowerPoint.
"""

import argparse
import os
import sys

for _luong in (sys.stdout, sys.stderr):   # console Windows không in được hết tiếng Việt, emoji
    if hasattr(_luong, "reconfigure"):
        _luong.reconfigure(encoding="utf-8", errors="replace")

try:
    import pandas as pd
    import matplotlib
    matplotlib.use("Agg")   # chỉ ghi ra file ảnh, không cần màn hình
    import matplotlib.pyplot as plt
    import seaborn as sns
except ImportError:
    print("❌ Chưa cài đặt matplotlib hoặc seaborn. Chạy: pip install matplotlib seaborn pandas")
    sys.exit(1)


def plot_bar_chart(data_file, x_col, y_col, title, output_path):
    print(f"📈 Đang vẽ biểu đồ cột từ: {data_file}")
    
    try:
        # Hỗ trợ đọc cả JSON hoặc Excel
        ext = os.path.splitext(data_file)[1].lower()
        if ext == '.json':
            df = pd.read_json(data_file)
        else:
            df = pd.read_excel(data_file)
    except Exception as e:
        print(f"❌ Lỗi đọc dữ liệu: {e}")
        sys.exit(1)
        
    if x_col not in df.columns or y_col not in df.columns:
        print(f"❌ Không tìm thấy cột '{x_col}' hoặc '{y_col}' trong dữ liệu.")
        sys.exit(1)
        
    # Tổng hợp dữ liệu nếu bị trùng x_col
    df_agg = df.groupby(x_col)[y_col].sum().reset_index()
    df_agg = df_agg.sort_values(by=y_col, ascending=False)
    
    plt.figure(figsize=(10, 6))
    sns.set_theme(style="whitegrid")
    
    # Màu cột mặc định
    sns.barplot(x=x_col, y=y_col, data=df_agg, color="#1f77b4")
    
    plt.title(title, fontsize=16, fontweight='bold')
    plt.xlabel(x_col.replace('_', ' ').title(), fontsize=12)
    plt.ylabel(y_col.replace('_', ' ').title(), fontsize=12)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    plt.savefig(output_path, dpi=300)
    plt.close()
    
    print(f"✅ Đã lưu biểu đồ tại: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Sinh ảnh biểu đồ từ dữ liệu.")
    parser.add_argument("--input", required=True, help="Đường dẫn file dữ liệu (JSON/Excel)")
    parser.add_argument("--x", required=True, help="Tên cột trục X (VD: hang_muc, tuan)")
    parser.add_argument("--y", required=True, help="Tên cột trục Y (VD: khoi_luong)")
    parser.add_argument("--title", default="Biểu đồ Báo cáo", help="Tiêu đề biểu đồ")
    parser.add_argument("--output", required=True, help="Đường dẫn lưu ảnh .png")
    args = parser.parse_args()

    plot_bar_chart(args.input, args.x, args.y, args.title, args.output)


if __name__ == "__main__":
    main()
