"""
write_format.py – Tạo, ghi và định dạng file Excel đẹp mắt.

Nâng cấp v2:
  - Hỗ trợ multi-sheet: JSON dạng { "sheets": [{ "name": "...", "data": [...] }] }
  - Theme xanh đậm (--theme xanh): màu #1C3FB8 thay vì xanh mặc định
  - Tự động format VND cho cột có tên chứa từ khóa tiền tệ
  - Freeze dòng tiêu đề + auto-filter
  - Page setup landscape cho bảng nhiều cột

Cách dùng:
  # JSON array đơn giản (backward-compatible)
  python scripts/write_format.py --input data.json --output report.xlsx

  # JSON array với theme xanh đậm
  python scripts/write_format.py --input data.json --output report.xlsx --theme xanh

  # Multi-sheet: JSON dạng { "sheets": [...] }
  python scripts/write_format.py --input data_multi.json --output report.xlsx --theme xanh

  # Không format (raw)
  python scripts/write_format.py --input data.json --output report.xlsx --format none
"""

import argparse
import io
import json
import os
import sys

for _luong in (sys.stdout, sys.stderr):   # console Windows không in được hết tiếng Việt, emoji
    if hasattr(_luong, "reconfigure"):
        _luong.reconfigure(encoding="utf-8", errors="replace")

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
    from openpyxl.utils import get_column_letter
    import pandas as pd
except ImportError:
    print("❌ Chưa cài thư viện. Chạy: pip install openpyxl pandas")
    sys.exit(1)

# ── Themes ───────────────────────────────────────────────────────────
THEMES = {
    "default": {"header_bg": "1F4E78", "header_fg": "FFFFFF", "odd_row": "F2F2F2"},
    "xanh":    {"header_bg": "1C3FB8", "header_fg": "FFFFFF", "odd_row": "F5F7FF"},
}

VND_FMT      = '#,##0 "₫"'
VND_KEYWORDS = {
    "tien", "gia", "phi", "luong", "doanh_thu", "chi_phi",
    "so_tien", "da_thanh_toan", "con_lai", "loi_nhuan",
    "phu_cap", "thuong", "khau_tru", "gross", "net",
    "unit_price", "unitprice", "price", "amount", "revenue", "cost",
}

def _is_vnd_col(col_name: str) -> bool:
    name = col_name.lower().replace(" ", "_").replace("(₫)", "").replace("(vnd)", "")
    return any(kw in name for kw in VND_KEYWORDS)

def _border():
    s = Side(style="thin")
    return Border(left=s, right=s, top=s, bottom=s)

def apply_format(ws, theme: dict):
    """Áp định dạng đầy đủ: header, border, VND, freeze, autofit, autofilter."""
    max_row = ws.max_row
    max_col = ws.max_column
    if max_row == 0 or max_col == 0:
        return

    header_fill = PatternFill("solid", fgColor=theme["header_bg"])
    header_font = Font(name="Arial", size=11, bold=True, color=theme["header_fg"])
    odd_fill    = PatternFill("solid", fgColor=theme["odd_row"])
    data_font   = Font(name="Arial", size=10)
    center      = Alignment(horizontal="center", vertical="center", wrap_text=True)
    right       = Alignment(horizontal="right",  vertical="center")
    left        = Alignment(horizontal="left",   vertical="center")
    bdr         = _border()

    # Xác định cột VND từ tên header (dòng 1)
    vnd_cols = set()
    headers  = []
    for col in range(1, max_col + 1):
        val = ws.cell(row=1, column=col).value or ""
        headers.append(str(val))
        if _is_vnd_col(str(val)):
            vnd_cols.add(col)

    # Dòng 1 — header
    for col in range(1, max_col + 1):
        c = ws.cell(row=1, column=col)
        c.fill, c.font, c.alignment, c.border = header_fill, header_font, center, bdr
    ws.row_dimensions[1].height = 28

    # Dòng dữ liệu
    for row in range(2, max_row + 1):
        row_fill = odd_fill if row % 2 == 0 else None
        for col in range(1, max_col + 1):
            c = ws.cell(row=row, column=col)
            c.font, c.border = data_font, bdr
            if row_fill:
                c.fill = row_fill
            val = c.value
            if col in vnd_cols and isinstance(val, (int, float)):
                c.number_format = VND_FMT
                c.alignment     = right
            elif isinstance(val, (int, float)):
                c.alignment = right
            else:
                c.alignment = left

    # Auto-fit column widths
    for col in range(1, max_col + 1):
        best = max(
            (len(str(ws.cell(row=r, column=col).value or "")) for r in range(1, max_row + 1)),
            default=10,
        )
        ws.column_dimensions[get_column_letter(col)].width = min(best + 2, 42)

    # Freeze + auto-filter
    ws.freeze_panes    = ws.cell(row=2, column=1)
    ws.auto_filter.ref = ws.dimensions

    # Page setup
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth  = 1
    ws.page_setup.fitToPage   = True


def load_input(json_path: str):
    """
    Trả về list of (sheet_name, data_list).
    Chấp nhận 2 định dạng:
      - Array: [{"col": val}, ...]
      - Multi-sheet: {"sheets": [{"name": "...", "data": [...]}, ...]}
    """
    with open(json_path, encoding="utf-8") as f:
        raw = json.load(f)

    if isinstance(raw, list):
        return [("Report", raw)]

    if isinstance(raw, dict) and "sheets" in raw:
        sheets = raw["sheets"]
        result = []
        for s in sheets:
            name = s.get("name", f"Sheet{len(result)+1}")
            data = s.get("data", [])
            if not isinstance(data, list):
                print(f"⚠️  Sheet '{name}': data phải là mảng, bỏ qua.")
                continue
            result.append((name, data))
        return result

    print("❌ Định dạng JSON không hợp lệ. Cần array hoặc {\"sheets\": [...]}")
    sys.exit(1)


def json_to_excel(json_path: str, output_path: str,
                  auto_format: bool = True, theme_name: str = "default"):
    sheets = load_input(json_path)
    theme  = THEMES.get(theme_name, THEMES["default"])
    wb     = Workbook()

    for i, (sheet_name, data) in enumerate(sheets):
        if not data:
            print(f"⚠️  Sheet '{sheet_name}': dữ liệu rỗng, bỏ qua.")
            continue

        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = sheet_name[:31]   # Excel giới hạn 31 ký tự tên sheet

        df = pd.DataFrame(data)
        with pd.ExcelWriter(io.BytesIO(), engine="openpyxl") as tmp:
            df.to_excel(tmp, index=False, sheet_name="tmp")
            tmp_ws = tmp.book["tmp"]
            # Copy data vào ws thật
            for row in tmp_ws.iter_rows(values_only=True):
                ws.append(list(row))

        if auto_format:
            apply_format(ws, theme)

    # Xóa sheet mặc định rỗng nếu có (khi workbook được tạo mới và có nhiều sheet)
    if len(wb.worksheets) > 1 and wb.worksheets[0].max_row == 0:
        del wb[wb.worksheets[0].title]

    wb.save(output_path)
    sheet_names = [ws.title for ws in wb.worksheets]
    print(f"✅ Đã tạo file Excel: {output_path}")
    print(f"   Sheets: {', '.join(sheet_names)} | Theme: {theme_name}")


def main():
    parser = argparse.ArgumentParser(description="Tạo và định dạng file Excel từ JSON.")
    parser.add_argument("--input",  required=True, help="File JSON đầu vào (array hoặc multi-sheet)")
    parser.add_argument("--output", required=True, help="Đường dẫn file .xlsx xuất ra")
    parser.add_argument("--format", choices=["auto", "none"], default="auto",
                        help="auto: viền + màu header; none: xuất thô")
    parser.add_argument("--theme",  choices=["default", "xanh"], default="default",
                        help="xanh: màu xanh đậm #1C3FB8; default: xanh đậm Microsoft")

    args       = parser.parse_args()
    input_path = os.path.abspath(args.input)
    out_path   = os.path.abspath(args.output)

    if not os.path.isfile(input_path):
        print(f"❌ Không tìm thấy file: {input_path}")
        sys.exit(1)

    try:
        json_to_excel(input_path, out_path,
                      auto_format=(args.format == "auto"),
                      theme_name=args.theme)
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
