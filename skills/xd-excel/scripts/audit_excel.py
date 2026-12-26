"""Audit công thức Excel: lỗi Excel, số cứng trong cột công thức, vùng SUM khả nghi.

Chỉ đọc file gốc (read-only), không ghi đè hoặc sửa dữ liệu nguồn.
Cách dùng:
    py -3 audit_excel.py "<duong_dan_file.xlsx>" [-o "<bao_cao.md>"]
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

import openpyxl
from openpyxl.utils import column_index_from_string, get_column_letter

EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!"}
SUM_RANGE_RE = re.compile(
    r"\b(SUM|SUBTOTAL)\s*\(\s*(?:\d+\s*,\s*)?\$?([A-Z]+)\$?(\d+)\s*:\s*\$?([A-Z]+)\$?(\d+)\s*\)",
    re.IGNORECASE,
)


def is_number(val: object) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def is_formula(val: object) -> bool:
    return isinstance(val, str) and val.startswith("=")


def audit_workbook(xlsx_path: Path) -> tuple[list[dict[str, str]], dict[str, int]]:
    with closing(openpyxl.load_workbook(xlsx_path, data_only=False)) as wb_f, \
            closing(openpyxl.load_workbook(xlsx_path, data_only=True)) as wb_v:
        return _audit(wb_f, wb_v)


def _audit(wb_f: openpyxl.Workbook, wb_v: openpyxl.Workbook) -> tuple[list[dict[str, str]], dict[str, int]]:
    findings: list[dict[str, str]] = []
    stats = Counter()

    for sheet_name in wb_f.sheetnames:
        ws_f = wb_f[sheet_name]
        ws_v = wb_v[sheet_name]
        stats["sheets"] += 1

        col_formula_rows: dict[int, list[int]] = {}
        col_number_rows: dict[int, list[int]] = {}

        for row in ws_f.iter_rows():
            for cell in row:
                val_f = cell.value
                val_v = ws_v[cell.coordinate].value

                # 1. Lỗi Excel ở giá trị hoặc công thức
                if isinstance(val_v, str) and val_v.strip() in EXCEL_ERRORS:
                    findings.append(
                        {
                            "sheet": sheet_name,
                            "cell": cell.coordinate,
                            "type": "Lỗi công thức",
                            "detail": f"Giá trị lỗi `{val_v.strip()}` (công thức: `{val_f}`)",
                            "fix": "Kiểm tra tham chiếu, mẫu số chia cho 0 hoặc kiểu dữ liệu đầu vào.",
                        }
                    )
                    stats["formula_error"] += 1
                elif isinstance(val_f, str) and any(err in val_f for err in EXCEL_ERRORS):
                    findings.append(
                        {
                            "sheet": sheet_name,
                            "cell": cell.coordinate,
                            "type": "Lỗi trong công thức",
                            "detail": f"Công thức chứa mã lỗi: `{val_f}`",
                            "fix": "Sửa lại vùng tham chiếu bị hỏng (#REF!, #NAME?...).",
                        }
                    )
                    stats["formula_error"] += 1

                # Thống kê cột công thức vs số cứng (bỏ qua dòng tổng hợp kiểm tra riêng)
                if is_formula(val_f):
                    col_formula_rows.setdefault(cell.column, []).append(cell.row)
                    # 3. Kiểm tra vùng SUM/SUBTOTAL khả nghi thiếu dòng ngay trước ô SUM
                    for match in SUM_RANGE_RE.finditer(val_f):
                        func, c1, _, c2, r2_s = match.groups()
                        c1_idx = column_index_from_string(c1)
                        c2_idx = column_index_from_string(c2)
                        r2 = int(r2_s)
                        if c1_idx == c2_idx == cell.column and r2 < cell.row - 1:
                            # Có dữ liệu số nằm giữa r2+1 và cell.row-1
                            missed = []
                            for r in range(r2 + 1, cell.row):
                                v_mid = ws_v.cell(row=r, column=cell.column).value
                                f_mid = ws_f.cell(row=r, column=cell.column).value
                                if is_number(v_mid) or is_formula(f_mid):
                                    missed.append(r)
                            if missed:
                                findings.append(
                                    {
                                        "sheet": sheet_name,
                                        "cell": cell.coordinate,
                                        "type": f"{func.upper()} nghi thiếu dòng",
                                        "detail": (
                                            f"Công thức `{val_f}` dừng ở dòng {r2}, "
                                            f"nhưng dòng {missed[0]}..{missed[-1]} phía trên có số liệu."
                                        ),
                                        "fix": f"Kiểm tra lại xem có cần mở rộng vùng đến dòng {cell.row - 1} không.",
                                    }
                                )
                                stats["sum_range"] += 1
                elif is_number(val_f):
                    col_number_rows.setdefault(cell.column, []).append(cell.row)

        # 2. Phát hiện số cứng bị gõ đè trong cột chủ yếu là công thức
        for col_idx, f_rows in col_formula_rows.items():
            n_rows = col_number_rows.get(col_idx, [])
            total = len(f_rows) + len(n_rows)
            if len(f_rows) >= 5 and 0 < len(n_rows) <= max(3, int(total * 0.2)):
                f_min, f_max = min(f_rows), max(f_rows)
                col_letter = get_column_letter(col_idx)
                for r in n_rows:
                    if f_min <= r <= f_max:
                        coord = f"{col_letter}{r}"
                        val = ws_f[coord].value
                        findings.append(
                            {
                                "sheet": sheet_name,
                                "cell": coord,
                                "type": "Số cứng đè công thức",
                                "detail": (
                                    f"Ô chứa số cứng `{val}` trong khi cột `{col_letter}` "
                                    f"có {len(f_rows)} ô công thức (dòng {f_min}–{f_max})."
                                ),
                                "fix": "Đối chiếu lại công thức ở các dòng lân cận để chắc chắn không bị nhập tay đè.",
                            }
                        )
                        stats["hardcoded"] += 1

    return findings, dict(stats)


def render_markdown(xlsx_path: Path, findings: list[dict[str, str]], stats: dict[str, int]) -> str:
    now_str = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    lines = [
        f"# Báo cáo audit Excel: `{xlsx_path.name}`",
        "",
        f"- File kiểm tra: `{xlsx_path}`",
        f"- Thời điểm chạy: {now_str}",
        f"- Số sheet: {stats.get('sheets', 0)}",
        f"- Lỗi công thức (`#REF!`, `#DIV/0!`...): {stats.get('formula_error', 0)}",
        f"- Nghi vấn `SUM`/`SUBTOTAL` thiếu dòng: {stats.get('sum_range', 0)}",
        f"- Ô số cứng nghi gõ đè trong cột công thức: {stats.get('hardcoded', 0)}",
        "",
    ]

    if not findings:
        lines.append("Không phát hiện lỗi công thức, số cứng đè hoặc vùng `SUM` thiếu dòng.")
        return "\n".join(lines) + "\n"

    lines.extend(
        [
            "## Chi tiết phát hiện",
            "",
            "| STT | Sheet | Ô | Loại vấn đề | Nội dung | Đề xuất sửa |",
            "|---:|---|---|---|---|---|",
        ]
    )
    for idx, item in enumerate(findings, start=1):
        detail = item["detail"].replace("|", "\\|")
        fix = item["fix"].replace("|", "\\|")
        lines.append(
            f"| {idx} | `{item['sheet']}` | `{item['cell']}` | {item['type']} | {detail} | {fix} |"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Audit lỗi công thức Excel (chỉ đọc file gốc).")
    parser.add_argument("input_file", help="Đường dẫn file .xlsx cần kiểm tra")
    parser.add_argument("-o", "--output", help="Đường dẫn file báo cáo .md đầu ra")
    args = parser.parse_args()

    xlsx_path = Path(args.input_file).expanduser().resolve()
    if not xlsx_path.exists():
        print(f"Lỗi: Không tìm thấy file {xlsx_path}", file=sys.stderr)
        return 1

    out_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else xlsx_path.with_name(f"{xlsx_path.stem}_audit.md")
    )

    findings, stats = audit_workbook(xlsx_path)
    out_path.write_text(render_markdown(xlsx_path, findings, stats), encoding="utf-8")
    print(f"Đã xuất báo cáo audit: {out_path} ({len(findings)} phát hiện)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
