"""So sánh 2 file Excel (cũ và mới), xuất báo cáo thay đổi dạng Markdown.

Chỉ đọc cả hai file gốc (read-only), không ghi đè hay chỉnh sửa.
Cách dùng:
    py -3 compare_excel.py "<file_cu.xlsx>" "<file_moi.xlsx>" [-o "<bao_cao.md>"] [--max-diff 200]
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter


def norm(val: object) -> str:
    if val is None:
        return ""
    if isinstance(val, (dt.datetime, dt.date)):
        return val.strftime("%d/%m/%Y")
    if isinstance(val, float):
        return f"{val:.6g}"
    return str(val).strip()


def compare_workbooks(old_path: Path, new_path: Path, max_diff: int) -> str:
    wb_old = openpyxl.load_workbook(old_path, data_only=True)
    wb_new = openpyxl.load_workbook(new_path, data_only=True)

    old_sheets = set(wb_old.sheetnames)
    new_sheets = set(wb_new.sheetnames)
    added_sheets = [s for s in wb_new.sheetnames if s not in old_sheets]
    removed_sheets = [s for s in wb_old.sheetnames if s not in new_sheets]
    common_sheets = [s for s in wb_new.sheetnames if s in old_sheets]

    diffs: list[tuple[str, str, str, str]] = []
    total_diffs = 0
    truncated = False

    for sheet_name in common_sheets:
        ws_o = wb_old[sheet_name]
        ws_n = wb_new[sheet_name]
        max_r = max(ws_o.max_row, ws_n.max_row)
        max_c = max(ws_o.max_column, ws_n.max_column)

        for r in range(1, max_r + 1):
            for c in range(1, max_c + 1):
                vo = norm(ws_o.cell(row=r, column=c).value)
                vn = norm(ws_n.cell(row=r, column=c).value)
                if vo != vn:
                    total_diffs += 1
                    if len(diffs) < max_diff:
                        coord = f"{get_column_letter(c)}{r}"
                        diffs.append((sheet_name, coord, vo, vn))
                    else:
                        truncated = True

    now_str = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    lines = [
        f"# Báo cáo đối chiếu Excel",
        "",
        f"- File cũ: `{old_path.name}`",
        f"- File mới: `{new_path.name}`",
        f"- Thời điểm đối chiếu: {now_str}",
        f"- Sheet thêm mới: {', '.join(added_sheets) if added_sheets else 'Không'}",
        f"- Sheet bị xóa: {', '.join(removed_sheets) if removed_sheets else 'Không'}",
        f"- Tổng số ô thay đổi (ở các sheet chung): {total_diffs}",
        "",
    ]

    if not diffs:
        lines.append("Không có ô nào thay đổi giá trị trong các sheet chung.")
        return "\n".join(lines) + "\n"

    lines.extend(
        [
            "## Chi tiết ô thay đổi",
            "",
            "| STT | Sheet | Ô | Giá trị cũ | Giá trị mới |",
            "|---:|---|---|---|---|",
        ]
    )
    for idx, (sh, coord, vo, vn) in enumerate(diffs, start=1):
        vo_esc = vo.replace("|", "\\|").replace("\n", " ")
        vn_esc = vn.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {idx} | `{sh}` | `{coord}` | {vo_esc} | {vn_esc} |")

    if truncated:
        lines.extend(
            [
                "",
                f"> Danh sách đã giới hạn hiển thị {max_diff}/{total_diffs} ô thay đổi đầu tiên. Dùng `--max-diff` lớn hơn nếu cần xem thêm.",
            ]
        )

    return "\n".join(lines) + "\n"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="So sánh 2 file Excel theo giá trị hiển thị.")
    parser.add_argument("old_file", help="Đường dẫn file Excel cũ")
    parser.add_argument("new_file", help="Đường dẫn file Excel mới")
    parser.add_argument("-o", "--output", help="Đường dẫn file báo cáo .md đầu ra")
    parser.add_argument("--max-diff", type=int, default=200, help="Số dòng thay đổi tối đa ghi vào báo cáo")
    args = parser.parse_args()

    old_path = Path(args.old_file).expanduser().resolve()
    new_path = Path(args.new_file).expanduser().resolve()
    if not old_path.exists() or not new_path.exists():
        print("Lỗi: Kiểm tra lại đường dẫn file cũ / file mới.", file=sys.stderr)
        return 1

    out_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else new_path.with_name(f"diff_{old_path.stem}_vs_{new_path.stem}.md")
    )

    report = compare_workbooks(old_path, new_path, args.max_diff)
    out_path.write_text(report, encoding="utf-8")
    print(f"Đã xuất báo cáo đối chiếu: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
