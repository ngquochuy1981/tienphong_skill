"""So sánh 2 file Excel (cũ và mới), xuất báo cáo thay đổi dạng Markdown.

Chỉ đọc cả hai file gốc (read-only), không ghi đè hay chỉnh sửa.
Phần so sánh nằm ở lib/core_engines/so_sanh_excel.py của plugin.
Cách dùng:
    py -3 compare_excel.py "<file_cu.xlsx>" "<file_moi.xlsx>" [-o "<bao_cao.md>"] [--max-diff 200]
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from contextlib import closing
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

_LIB = Path(__file__).resolve().parents[3] / "lib"
if _LIB.is_dir():   # chép riêng thư mục skill đi nơi khác thì dùng core_engines đã đăng ký khi cài plugin
    sys.path.insert(0, str(_LIB))
from core_engines.so_sanh_excel import chuan_gia_tri, so_sanh_o  # noqa: E402

norm = chuan_gia_tri   # tên cũ của hàm này trong script


def compare_workbooks(old_path: Path, new_path: Path, max_diff: int) -> str:
    with closing(openpyxl.load_workbook(old_path, data_only=True)) as wb_old, \
            closing(openpyxl.load_workbook(new_path, data_only=True)) as wb_new:
        added_sheets = [s for s in wb_new.sheetnames if s not in wb_old.sheetnames]
        removed_sheets = [s for s in wb_old.sheetnames if s not in wb_new.sheetnames]
        diffs, total_diffs = so_sanh_o(wb_old, wb_new, max_diff)

    now_str = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    lines = [
        "# Báo cáo đối chiếu Excel",
        "",
        f"- File cũ: `{old_path.name}`",
        f"- File mới: `{new_path.name}`",
        f"- Thời điểm đối chiếu: {now_str}",
        f"- Sheet thêm mới: {', '.join(added_sheets) if added_sheets else 'Không'}",
        f"- Sheet bị xóa: {', '.join(removed_sheets) if removed_sheets else 'Không'}",
        f"- Tổng số ô thay đổi (ở các sheet chung): {total_diffs}",
        "",
    ]

    if not total_diffs:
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
    for idx, (sh, r, c, vo, vn) in enumerate(diffs, start=1):
        coord = f"{get_column_letter(c)}{r}"
        vo_esc = vo.replace("|", "\\|").replace("\n", " ")
        vn_esc = vn.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {idx} | `{sh}` | `{coord}` | {vo_esc} | {vn_esc} |")

    if total_diffs > len(diffs):
        lines.extend(
            [
                "",
                f"> Danh sách đã giới hạn hiển thị {max_diff}/{total_diffs} ô thay đổi đầu tiên. Dùng `--max-diff` lớn hơn nếu cần xem thêm.",
            ]
        )

    return "\n".join(lines) + "\n"


def main() -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8", errors="replace")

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
