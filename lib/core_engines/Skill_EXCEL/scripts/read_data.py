"""
read_data.py – Phân tích và trích xuất dữ liệu từ file Excel.

Nâng cấp v2:
  - --sheet all : đọc tất cả sheet, xuất JSON dạng {"SheetName": [...]}
  - --summary   : chỉ in tổng quan, không dump dữ liệu
  - Giữ đúng kiểu ngày (ISO format YYYY-MM-DD thay vì timestamp số)
  - Unmerge cells tự động (tùy chọn --no-unmerge để tắt)

Cách dùng:
  # Xem tổng quan tất cả sheet
  python scripts/read_data.py --input data.xlsx --summary

  # Đọc sheet đầu tiên
  python scripts/read_data.py --input data.xlsx

  # Đọc tất cả sheet ra JSON
  python scripts/read_data.py --input data.xlsx --sheet all --output data.json

  # Đọc sheet cụ thể, lọc dữ liệu
  python scripts/read_data.py --input data.xlsx --sheet "Trips" --filter-col "tuyen" --filter-val "Cha Lo"
"""

import argparse
import json
import os
import sys
from datetime import datetime, date

try:
    import pandas as pd
except ImportError:
    print("❌ Chưa cài pandas. Chạy: pip install pandas openpyxl")
    sys.exit(1)


def _serialize(val):
    """Chuyển đổi kiểu dữ liệu Python sang JSON-serializable."""
    if isinstance(val, (datetime, date)):
        return val.isoformat()[:10]   # YYYY-MM-DD
    if isinstance(val, float) and (val != val):   # NaN
        return None
    if hasattr(val, "item"):   # numpy scalar
        return val.item()
    return val


def _df_to_records(df: pd.DataFrame) -> list:
    """DataFrame → list of dicts với kiểu dữ liệu sạch."""
    records = []
    for _, row in df.iterrows():
        records.append({k: _serialize(v) for k, v in row.items()})
    return records


def print_summary(df: pd.DataFrame, sheet_name: str):
    print(f"\n  Sheet: [{sheet_name}]  ({df.shape[0]} dòng × {df.shape[1]} cột)")
    print("  " + "-" * 46)
    for col in df.columns:
        dtype  = str(df[col].dtype)
        n_null = df[col].isna().sum()
        sample = df[col].dropna().iloc[0] if not df[col].dropna().empty else ""
        sample = str(sample)[:30]
        print(f"    {col:<28} {dtype:<12} mẫu: {sample}")
    if not df.empty:
        print(f"  5 dòng đầu:\n{df.head(3).to_string(index=False)}\n")


def read_sheet(path: str, sheet, unmerge: bool = True) -> pd.DataFrame:
    """Đọc 1 sheet, tùy chọn xử lý merged cells bằng ffill."""
    df = pd.read_excel(path, sheet_name=sheet, header=0, dtype=str)

    if unmerge:
        # Pandas tự điền NaN vào ô merged — dùng ffill để forward-fill
        df = df.ffill()

    # Parse lại ngày tháng
    for col in df.columns:
        parsed = pd.to_datetime(df[col], errors="coerce", dayfirst=True)
        # Chỉ convert cột nếu >50% giá trị là ngày hợp lệ
        if parsed.notna().mean() > 0.5:
            df[col] = parsed.dt.date
        else:
            # Thử convert sang số
            numeric = pd.to_numeric(df[col], errors="coerce")
            if numeric.notna().mean() > 0.5:
                df[col] = numeric.where(numeric.notna(), other=None)

    return df


def main():
    parser = argparse.ArgumentParser(description="Đọc và phân tích dữ liệu Excel.")
    parser.add_argument("--input",      required=True, help="Đường dẫn file .xlsx")
    parser.add_argument("--sheet",      default=None,
                        help="Tên sheet (mặc định: sheet đầu tiên). Dùng 'all' để đọc tất cả")
    parser.add_argument("--output",     help="Xuất ra .json hoặc .csv (tùy chọn)")
    parser.add_argument("--filter-col", help="Tên cột để lọc dữ liệu")
    parser.add_argument("--filter-val", help="Giá trị lọc trong cột (đi kèm --filter-col)")
    parser.add_argument("--summary",    action="store_true",
                        help="Chỉ in tổng quan, không dump dữ liệu")
    parser.add_argument("--no-unmerge", action="store_true",
                        help="Tắt xử lý merged cells (tắt forward-fill)")

    args       = parser.parse_args()
    input_path = os.path.abspath(args.input)
    unmerge    = not args.no_unmerge

    if not os.path.isfile(input_path):
        print(f"❌ Không tìm thấy file: {input_path}")
        sys.exit(1)

    # Lấy danh sách sheet
    try:
        all_sheet_names = pd.ExcelFile(input_path).sheet_names
    except Exception as e:
        print(f"❌ Không đọc được file Excel: {e}")
        sys.exit(1)

    # Xác định sheet(s) cần đọc
    if args.sheet and args.sheet.lower() == "all":
        sheets_to_read = all_sheet_names
    elif args.sheet:
        if args.sheet not in all_sheet_names:
            print(f"❌ Sheet '{args.sheet}' không tồn tại. Các sheet có: {all_sheet_names}")
            sys.exit(1)
        sheets_to_read = [args.sheet]
    else:
        sheets_to_read = [all_sheet_names[0]]

    print(f"\nFile: {os.path.basename(input_path)}")
    print(f"Tổng số sheet: {len(all_sheet_names)} | Đọc: {sheets_to_read}")

    result = {}
    for sheet_name in sheets_to_read:
        try:
            df = read_sheet(input_path, sheet_name, unmerge=unmerge)
        except Exception as e:
            print(f"⚠️  Sheet '{sheet_name}': lỗi đọc — {e}")
            continue

        # Lọc dữ liệu
        if args.filter_col and args.filter_val:
            if args.filter_col not in df.columns:
                print(f"⚠️  Sheet '{sheet_name}': cột '{args.filter_col}' không tồn tại.")
            else:
                df_str = df[args.filter_col].astype(str)
                df     = df[df_str.str.contains(args.filter_val, case=False, na=False)]
                print(f"  Lọc '{args.filter_col}' ~ '{args.filter_val}': còn {len(df)} dòng")

        if args.summary:
            print_summary(df, sheet_name)
        else:
            print_summary(df, sheet_name)

        result[sheet_name] = _df_to_records(df)

    # Xuất file nếu có --output
    if args.output and not args.summary:
        out_path = os.path.abspath(args.output)
        try:
            if out_path.endswith(".json"):
                # Nếu chỉ 1 sheet → xuất array; nhiều sheet → dict
                export_data = result[sheets_to_read[0]] if len(sheets_to_read) == 1 else result
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(export_data, f, ensure_ascii=False, indent=2, default=str)
                print(f"✅ Đã xuất JSON: {out_path}")
            elif out_path.endswith(".csv"):
                # CSV chỉ hỗ trợ 1 sheet
                if len(sheets_to_read) > 1:
                    print("⚠️  CSV chỉ xuất sheet đầu tiên.")
                df_export = pd.DataFrame(result[sheets_to_read[0]])
                df_export.to_csv(out_path, index=False, encoding="utf-8-sig")
                print(f"✅ Đã xuất CSV: {out_path}")
            else:
                print("⚠️  --output chỉ hỗ trợ .json hoặc .csv")
        except Exception as e:
            print(f"❌ Lỗi khi xuất file: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
