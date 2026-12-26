#!/usr/bin/env python3
"""Kiểm tra cơ học bảng dự toán hoặc BOQ có đơn giá (chỉ dùng thư viện chuẩn).

Cách dùng:
  py -3 check_rates.py du-toan.csv [--tolerance 0.005] [--outlier 3]

Các cột bắt buộc: code, description, quantity, unit, rate (tùy chọn: total).
Hỗ trợ cả đơn vị tiếng Việt và tiếng Anh.

Số viết kiểu Việt Nam (15.000.000,5) hoặc quốc tế (15,000,000.5) đều được. Đơn giá, thành tiền
"150.000" hiểu là một trăm năm mươi nghìn; khối lượng "12.500" hay "12,500" có thể là 12,5 hoặc
12500 nên script không đoán mà báo để ghi lại cho rõ.

Script kiểm tra:
  - Phép nhân khối lượng × đơn giá so với thành tiền ghi sẵn
  - Dòng trống, bằng 0 hoặc số âm
  - Cùng một đơn vị viết nhiều kiểu (m2, m², sqm...) và mô tả giống nhau nhưng khác đơn vị
  - Tên công tác trùng lặp (nguy cơ tính trùng)
  - Đơn giá lệch quá xa trung vị của nhóm cùng mã chương và cùng đơn vị
  - Tỷ trọng tổng giá trị nằm ở các mục trọn gói
"""

from __future__ import annotations

import argparse
import csv
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

UNIT_ALIASES = {
    "m2": {"m2", "m²", "sqm", "sq m", "sq.m", "sm"},
    "m3": {"m3", "m³", "cum", "cu m", "cu.m"},
    "m": {"m", "md", "lm", "lin m", "rm", "m dài"},
    "sf": {"sf", "sq ft", "ft2", "ft²", "sqft"},
    "cy": {"cy", "cu yd", "yd3", "yd³"},
    "lf": {"lf", "lin ft", "ft"},
    "cái": {"ea", "no", "nr", "each", "pcs", "pc", "cái", "chiếc", "cọc", "lỗ", "điểm"},
    "bộ": {"bộ", "set"},
    "ls": {"ls", "lump sum", "item", "sum", "gói", "trọn gói", "hạng mục"},
    "tấn": {"t", "tonne", "tonnes", "ton", "tons", "tấn"},
    "kg": {"kg", "kgs"},
    "hr": {"hr", "hrs", "hour", "hours", "mh", "manhour", "giờ"},
    "công": {"công", "ca", "ngày công"},
}
LOOKUP = {alias: canon for canon, aliases in UNIT_ALIASES.items() for alias in aliases}


_TIEN_TE = re.compile(r"vnđ|vnd|đồng|đ|₫|usd|\$|€", re.IGNORECASE)
_MOI_DON_VI = re.compile(r"/\s*[^\W\d_]\w*\.?\s*$")   # "150.000 đ/m3" -> bỏ "/m3"


def doc_so(chuoi: str | None) -> float | None:
    """Đọc số ghi kiểu Việt Nam (15.000.000,5) hoặc quốc tế (15,000,000.5).

    Ô trống hoặc không có chữ số -> None; có chữ số nhưng không đọc được -> ValueError.
    Chỉ có một dấu và đúng 3 chữ số phía sau ("150.000", "12,500") thì hiểu là hàng nghìn.
    """
    goc = (chuoi or "").strip()
    if not re.search(r"\d", goc):
        return None
    loi = ValueError(f"không đọc được số: {goc!r}")
    if re.fullmatch(r"[+-]?\d+(\.\d+)?[eE][+-]?\d+", goc):
        return float(goc)
    s = re.sub(r"\s+", "", _TIEN_TE.sub("", _MOI_DON_VI.sub("", goc))).rstrip(".,")
    am = s.startswith("-")
    s = s[1:] if s[:1] in ("-", "+") else s
    if not re.fullmatch(r"[\d.,]+", s):
        raise loi
    thap_phan = ""
    if "." in s and "," in s:
        nghin, thap_phan = (".", ",") if s.rfind(",") > s.rfind(".") else (",", ".")
    else:
        nghin = "," if "," in s else "."
        dau, _, sau = s.partition(nghin)
        la_nghin = s.count(nghin) > 1 or (len(sau) == 3 and 1 <= len(dau) <= 3 and dau != "0")
        if nghin in s and not la_nghin:
            nghin, thap_phan = "", nghin
    nguyen, _, le = s.partition(thap_phan) if thap_phan else (s, "", "")
    if nghin and nghin in nguyen:
        if not re.fullmatch(rf"\d{{1,3}}(?:{re.escape(nghin)}\d{{3}})+", nguyen):
            raise loi
        nguyen = nguyen.replace(nghin, "")
    if not re.fullmatch(r"\d*", nguyen) or not re.fullmatch(r"\d*", le):
        raise loi
    so = float(f"{nguyen or '0'}.{le or '0'}")
    return -so if am else so


def money(value: str | None) -> float | None:
    return doc_so(value)


def so_mo_ho(value: str) -> bool:
    """Khối lượng như "12.500" / "12,500": không biết là 12,5 hay 12500."""
    return re.fullmatch(r"[+-]?[1-9]\d{0,2}[.,]\d{3}", value.strip()) is not None


def unit(value: str) -> str:
    raw = (value or "").strip().lower()
    return LOOKUP.get(raw, raw)


def division(code: str) -> str:
    digits = re.sub(r"\D", "", code or "")
    return digits[:2] if digits else (code or "").split(".")[0].strip()


def stem(description: str) -> str:
    words = re.findall(r"[^\W\d_]+", (description or "").lower(), flags=re.UNICODE)
    return " ".join(w for w in words if len(w) > 2)[:50]


def main() -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--tolerance", type=float, default=0.005, help="sai số tương đối chấp nhận được cho khối lượng × đơn giá")
    parser.add_argument("--outlier", type=float, default=3.0, help="ngưỡng cảnh báo đơn giá lệch so với trung vị nhóm (mặc định 3 lần)")
    args = parser.parse_args()

    with args.csv.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = {f.strip().lower() for f in reader.fieldnames or []}
        missing = {"code", "description", "quantity", "unit", "rate"} - fields
        if missing:
            raise SystemExit(f"{args.csv}: thiếu cột bắt buộc {sorted(missing)}")
        rows = [{k.strip().lower(): (v or "").strip() for k, v in row.items() if k} for row in reader]

    findings: list[tuple[str, str, str]] = []
    grand = lump = 0.0
    groups: dict[tuple[str, str], list[tuple[str, float]]] = defaultdict(list)
    units_by_stem: dict[str, set[str]] = defaultdict(set)
    seen: dict[str, str] = {}
    raw_units: dict[str, set[str]] = defaultdict(set)

    for n, row in enumerate(rows, start=2):
        ref = f"dòng {n} ({row.get('code') or 'không mã'})"
        try:
            qty, rate, total = money(row["quantity"]), money(row["rate"]), money(row.get("total", ""))
        except ValueError as exc:
            findings.append((ref, f"{exc}; DÒNG CHƯA CỘNG VÀO TỔNG", row["description"]))
            continue
        u = unit(row["unit"])
        raw_units[u].add(row["unit"].strip())
        if qty is None or rate is None:
            findings.append((ref, "trống khối lượng hoặc đơn giá", row["description"]))
            continue
        if qty <= 0 or rate <= 0:
            findings.append((ref, f"giá trị bằng 0 hoặc âm (KL {qty:g}, ĐG {rate:g})", row["description"]))
        mo_ho = so_mo_ho(row["quantity"])
        if mo_ho:
            ket_qua = "chưa kiểm tra KL × ĐG" if total is not None else "DÒNG CHƯA CỘNG VÀO TỔNG"
            findings.append((ref, f"khối lượng '{row['quantity']}' không rõ dấu chấm/phẩy là hàng nghìn hay thập phân; {ket_qua}", row["description"]))
        computed = 0.0 if mo_ho else qty * rate
        if not mo_ho and total is not None and abs(computed - total) > max(1.0, abs(total) * args.tolerance):
            findings.append((ref, f"KL × ĐG = {computed:,.2f} nhưng thành tiền ghi {total:,.2f}", row["description"]))
        line_total = total if total is not None else computed
        grand += line_total
        if u == "ls":
            lump += line_total
        else:
            groups[(division(row["code"]), u)].append((ref, rate))
        key = stem(row["description"])
        if key:
            units_by_stem[key].add(u)
            if key in seen:
                findings.append((ref, f"mô tả trùng với {seen[key]}: nguy cơ tính trùng", row["description"]))
            else:
                seen[key] = ref

    for (div, u), members in groups.items():
        if len(members) < 3:
            continue
        median = statistics.median(rate for _, rate in members)
        for ref, rate in members:
            if median and (rate > median * args.outlier or rate < median / args.outlier):
                findings.append((ref, f"đơn giá {rate:,.2f}/{u} lệch xa trung vị {median:,.2f}/{u} của nhóm {div or '?'}", "kiểm tra lại nếu khác quy cách công tác"))

    for u, spellings in raw_units.items():
        if len(spellings) > 1:
            findings.append(("toàn bảng", f"đơn vị viết {len(spellings)} kiểu: {', '.join(sorted(spellings))}", "chuẩn hóa trước khi tổng hợp"))
    for key, units in units_by_stem.items():
        if len(units) > 1:
            findings.append(("mô tả tương tự", f"'{key}' dùng nhiều đơn vị: {', '.join(sorted(units))}", "kiểm tra lại quy tắc đo bóc"))

    print(f"Tổng số dòng: {len(rows)}, tổng thành tiền: {grand:,.2f}")
    if grand:
        print(f"Các mục trọn gói chiếm: {lump:,.2f} ({lump / grand:.0%} tổng giá trị)")
    if not findings:
        print("Không phát hiện lỗi cơ học. Vẫn cần kỹ sư kiểm tra phạm vi và đơn giá gốc.")
        return 0
    print(f"\nPhát hiện {len(findings)} điểm cần rà soát:\n")
    print("| Vị trí | Vấn đề | Ghi chú |")
    print("| --- | --- | --- |")
    for where, what, note in findings:
        print(f"| {where} | {what} | {note} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
