"""Dọn dữ liệu bẩn Excel an toàn (giữ nguyên file gốc và công thức).

Các thao tác mặc định:
- Xóa khoảng trắng thừa đầu/cuối và thu gọn khoảng trắng kép ở ô văn bản (bỏ qua công thức, giữ chỗ xuống dòng).
- Chuẩn hóa các chuỗi ngày rõ ràng về định dạng dd/mm/yyyy (kiểu date thật của Excel).
- Đánh dấu vàng nhạt các dòng trùng lặp hoàn toàn (không tự xóa mất dòng).
- Xuất ra bản sao mới `<ten_file>_clean.xlsx` và báo cáo `<ten_file>_clean.md`.

Cách dùng:
    py -3 clean_excel.py "<duong_dan_file.xlsx>"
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
from openpyxl.styles import PatternFill

DUP_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
DATE_ISO_RE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
DATE_VN_RE = re.compile(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$")


def parse_clean_date(text: str) -> dt.date | None:
    m_iso = DATE_ISO_RE.match(text)
    if m_iso:
        y, m, d = map(int, m_iso.groups())
        try:
            return dt.date(y, m, d)
        except ValueError:
            return None

    m_vn = DATE_VN_RE.match(text)
    if m_vn:
        d, m, y = map(int, m_vn.groups())
        if m > 12:
            return None  # Không chắc chắn định dạng ngày/tháng
        try:
            return dt.date(y, m, d)
        except ValueError:
            return None
    return None


def clean_text(text: str) -> str:
    """Bỏ khoảng trắng đầu/cuối và khoảng trắng kép trong từng dòng; giữ chỗ xuống dòng (Alt+Enter) trong ô."""
    return "\n".join(" ".join(dong.split()) for dong in text.splitlines()).strip()


def clean_workbook(xlsx_path: Path, out_xlsx: Path) -> tuple[list[str], dict[str, int]]:
    with closing(openpyxl.load_workbook(xlsx_path, data_only=False)) as wb:
        ket_qua = _clean(wb)
        wb.save(out_xlsx)
        return ket_qua


def _clean(wb: openpyxl.Workbook) -> tuple[list[str], dict[str, int]]:
    stats = Counter()
    notes: list[str] = []

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        seen_rows: dict[tuple[object, ...], int] = {}
        sheet_trimmed = 0
        sheet_dates = 0
        sheet_dups = 0

        for row in ws.iter_rows():
            row_values = []
            has_content = False

            for cell in row:
                val = cell.value
                if isinstance(val, str) and not val.startswith("="):
                    cleaned = clean_text(val)
                    if cleaned != val:
                        cell.value = cleaned
                        sheet_trimmed += 1
                        stats["trimmed"] += 1
                        val = cleaned

                    parsed = parse_clean_date(val) if val else None
                    if parsed is not None:
                        cell.value = parsed
                        cell.number_format = "dd/mm/yyyy"
                        sheet_dates += 1
                        stats["dates"] += 1
                        val = parsed

                if val is not None and str(val).strip() != "":
                    has_content = True
                row_values.append(val)

            if not has_content:
                continue

            row_key = tuple(str(v) if v is not None else "" for v in row_values)
            if row_key in seen_rows:
                # Chỉ tô màu cảnh báo để người dùng tự kiểm tra, không xóa dòng
                for cell in row:
                    if cell.fill is None or cell.fill.fill_type is None:
                        cell.fill = DUP_FILL
                sheet_dups += 1
                stats["dup_rows"] += 1
            else:
                seen_rows[row_key] = row[0].row

        if sheet_trimmed or sheet_dates or sheet_dups:
            notes.append(
                f"- Sheet `{sheet_name}`: sửa khoảng trắng {sheet_trimmed} ô, "
                f"chuẩn hóa ngày {sheet_dates} ô, đánh dấu {sheet_dups} dòng trùng lặp."
            )
        else:
            notes.append(f"- Sheet `{sheet_name}`: không phát hiện lỗi cần dọn.")

    return notes, dict(stats)


def main() -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Dọn dữ liệu Excel và xuất bản sao _clean.xlsx.")
    parser.add_argument("input_file", help="Đường dẫn file .xlsx gốc")
    args = parser.parse_args()

    xlsx_path = Path(args.input_file).expanduser().resolve()
    if not xlsx_path.exists():
        print(f"Lỗi: Không tìm thấy file {xlsx_path}", file=sys.stderr)
        return 1

    out_xlsx = xlsx_path.with_name(f"{xlsx_path.stem}_clean.xlsx")
    out_md = xlsx_path.with_name(f"{xlsx_path.stem}_clean.md")

    notes, stats = clean_workbook(xlsx_path, out_xlsx)

    now_str = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    report = [
        f"# Báo cáo dọn dữ liệu: `{xlsx_path.name}`",
        "",
        f"- File gốc (giữ nguyên): `{xlsx_path}`",
        f"- File đã dọn: `{out_xlsx}`",
        f"- Thời điểm chạy: {now_str}",
        f"- Tổng ô sửa khoảng trắng: {stats.get('trimmed', 0)}",
        f"- Tổng ô chuẩn hóa ngày (`dd/mm/yyyy`): {stats.get('dates', 0)}",
        f"- Tổng dòng trùng lặp đã tô vàng cảnh báo: {stats.get('dup_rows', 0)}",
        "",
        "## Kết quả theo từng sheet",
        "",
        *notes,
        "",
        "> Lưu ý: Các dòng trùng lặp chỉ được tô màu vàng nhạt để bạn tự kiểm tra và quyết định xóa hay giữ.",
    ]
    out_md.write_text("\n".join(report) + "\n", encoding="utf-8")

    print(f"Đã tạo bản sao sạch: {out_xlsx}")
    print(f"Đã xuất báo cáo:     {out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
