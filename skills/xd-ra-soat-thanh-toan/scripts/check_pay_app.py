#!/usr/bin/env python3
"""Kiểm tra lại số học bảng đề nghị thanh toán (chỉ dùng thư viện chuẩn).

Cách dùng:
  py -3 check_pay_app.py bang-thanh-toan.csv --retention 5 [--stored-retention 5] [--claimed-total 123456]

Các cột bắt buộc:
  item, description, scheduled_value, previous, this_period, stored
Các cột tùy chọn:
  previous_certified   giá trị đã xác nhận kỳ trước của dòng đó (để đối chiếu cột 'previous')
  claimed_to_date      giá trị lũy kế người lập tự cộng (để kiểm tra phép cộng)

Cột tiền có thể chứa ký hiệu tiền tệ và viết kiểu Việt Nam (15.000.000,5) hoặc quốc tế
(15,000,000.5). "150.000" và "150,000" đều hiểu là một trăm năm mươi nghìn.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path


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


def money(value: str | None) -> float:
    return doc_so(value) or 0.0


def main() -> int:
    for luong in (sys.stdout, sys.stderr):
        if hasattr(luong, "reconfigure"):
            luong.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--retention", type=float, required=True, help="tỷ lệ giữ lại bảo hành (%%) trên khối lượng hoàn thành")
    parser.add_argument("--stored-retention", type=float, help="tỷ lệ giữ lại (%%) trên vật tư tập kết (mặc định bằng --retention)")
    parser.add_argument("--claimed-total", type=money, help="tổng giá trị sau khi trừ giữ lại do bên đề nghị ghi")
    args = parser.parse_args()
    stored_rate = args.retention if args.stored_retention is None else args.stored_retention

    with args.csv.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        need = {"item", "description", "scheduled_value", "previous", "this_period", "stored"}
        missing = need - {f.strip() for f in reader.fieldnames or []}
        if missing:
            raise SystemExit(f"{args.csv}: thiếu cột bắt buộc {sorted(missing)}")
        rows = list(reader)

    findings = []
    totals = dict(scheduled=0.0, previous=0.0, this=0.0, stored=0.0, work=0.0)
    print(f"{'Mục':<6} {'Giá trị HĐ':>14} {'Lũy kế':>14} {'%':>6} {'Còn lại':>14}")
    for row in rows:
        item = row["item"].strip()
        try:
            sched, prev, this, stored = (money(row[k]) for k in ("scheduled_value", "previous", "this_period", "stored"))
            cert = doc_so(row.get("previous_certified"))
            claimed = doc_so(row.get("claimed_to_date"))
        except ValueError as exc:
            findings.append((item, f"{exc}; CẢ DÒNG CHƯA CỘNG VÀO TỔNG, sửa rồi chạy lại", 0.0))
            continue
        work = prev + this
        to_date = work + stored
        pct = to_date / sched * 100 if sched else 0.0
        totals["scheduled"] += sched
        totals["previous"] += prev
        totals["this"] += this
        totals["stored"] += stored
        totals["work"] += work
        print(f"{item:<6} {sched:>14,.2f} {to_date:>14,.2f} {pct:>5.0f}% {sched - to_date:>14,.2f}")

        if sched and to_date > sched + 0.005:
            findings.append((item, f"đã đề nghị {pct:.0f}% giá trị hợp đồng (vượt 100%)", to_date - sched))
        if this < 0:
            findings.append((item, "giá trị kỳ này âm: giảm khối lượng đã ghi nhận trước đó", -this))
        if cert is not None:
            if abs(cert - prev) > 0.005:
                findings.append((item, f"lũy kế kỳ trước {prev:,.2f} không khớp số đã duyệt kỳ trước {cert:,.2f}", prev - cert))
        if claimed is not None:
            if abs(claimed - to_date) > 0.005:
                findings.append((item, f"lũy kế tự ghi {claimed:,.2f}; tính lại (kỳ trước + kỳ này + vật tư) = {to_date:,.2f}", claimed - to_date))

    retention = totals["work"] * args.retention / 100 + totals["stored"] * stored_rate / 100
    earned = totals["work"] + totals["stored"]
    print()
    print(f"Tổng giá trị hợp đồng       {totals['scheduled']:>16,.2f}")
    print(f"Khối lượng hoàn thành       {totals['work']:>16,.2f}")
    print(f"Vật tư tập kết              {totals['stored']:>16,.2f}")
    if totals["scheduled"]:
        print(f"Tổng lũy kế thực hiện       {earned:>16,.2f}  ({earned / totals['scheduled']:.1%} hợp đồng)")
    print(f"Giữ lại bảo hành            {retention:>16,.2f}  ({args.retention:g}% KL, {stored_rate:g}% vật tư)")
    print(f"Lũy kế sau giữ lại          {earned - retention:>16,.2f}")
    print("(Trừ tổng giá trị đã thanh toán các kỳ trước để ra số phải thanh toán kỳ này)")
    if args.claimed_total is not None and abs(args.claimed_total - (earned - retention)) > 0.005:
        findings.append(("TỔNG", f"tự ghi {args.claimed_total:,.2f}; tính lại {earned - retention:,.2f}", args.claimed_total - (earned - retention)))

    if findings:
        print(f"\nPhát hiện {len(findings)} điểm cần rà soát:\n")
        print("| Mục | Vấn đề | Chênh lệch |")
        print("| --- | --- | --- |")
        for item, issue, amount in findings:
            print(f"| {item} | {issue} | {amount:,.2f} |")
    else:
        print("\nKhông phát hiện sai sót số học. Vẫn cần kỹ sư đối chiếu tiến độ và chứng từ thực tế.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
