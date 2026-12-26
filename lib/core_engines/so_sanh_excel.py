"""Lõi đối chiếu Excel, dùng chung cho hai script `compare_excel.py`.

- `skills/xd-excel/scripts/compare_excel.py`: so từng ô ở các sheet chung, báo cáo .md.
- `lib/core_engines/Skill_EXCEL/scripts/compare_excel.py`: so từng dòng theo cột khóa, tô màu ra .xlsx.

Chỉ dùng thư viện chuẩn; mở file và xuất báo cáo là việc của từng script.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any


def chuan_gia_tri(val: Any) -> str:
    """Giá trị ô dưới dạng chữ để so sánh và hiển thị: 5 và 5.0 đều là '5', ô trống là ''."""
    if val is None or val != val:   # noqa: PLR0124 (NaN, NaT của pandas khác chính nó)
        return ""
    if isinstance(val, dt.datetime) and val.time() != dt.time():
        return val.strftime("%d/%m/%Y %H:%M:%S")
    if isinstance(val, dt.date):
        return val.strftime("%d/%m/%Y")
    if isinstance(val, float):
        # 15 chữ số có nghĩa là độ chính xác của Excel: giữ đủ số tiền lớn, bỏ sai số 0.1+0.2
        return format(Decimal(f"{val:.15g}"), "f") if val else "0"
    return str(val).strip()


def so_sanh_o(wb_cu: Any, wb_moi: Any, toi_da: int) -> tuple[list[tuple[str, int, int, str, str]], int]:
    """So từng ô ở các sheet có trong cả hai workbook.

    Trả về (tối đa `toi_da` ô khác: sheet, dòng, cột, giá trị cũ, giá trị mới; tổng số ô khác)."""
    khac: list[tuple[str, int, int, str, str]] = []
    tong = 0
    for ten in wb_moi.sheetnames:
        if ten not in wb_cu.sheetnames:
            continue
        cu, moi = wb_cu[ten], wb_moi[ten]
        for r in range(1, max(cu.max_row, moi.max_row) + 1):
            for c in range(1, max(cu.max_column, moi.max_column) + 1):
                v_cu = chuan_gia_tri(cu.cell(row=r, column=c).value)
                v_moi = chuan_gia_tri(moi.cell(row=r, column=c).value)
                if v_cu != v_moi:
                    tong += 1
                    if len(khac) < toi_da:
                        khac.append((ten, r, c, v_cu, v_moi))
    return khac, tong


def _khac(a: Any, b: Any) -> bool:
    """Khác giá trị, hoặc một bên là số còn bên kia là chữ (chữ '5' không được cộng trong SUM)."""
    v = chuan_gia_tri(a)
    return v != chuan_gia_tri(b) or (v != "" and isinstance(a, str) != isinstance(b, str))


def _bo_cap_giong(ds_a: list[dict], ds_b: list[dict], cot: list) -> tuple[list[dict], list[dict]]:
    """Bỏ từng cặp dòng giống hệt nhau giữa hai bên; dòng lặp thừa ở một bên vẫn còn lại."""
    con_a, con_b = [], list(ds_b)
    for a in ds_a:
        khop = next((i for i, b in enumerate(con_b) if not any(_khac(a[c], b[c]) for c in cot)), None)
        if khop is None:
            con_a.append(a)
        else:
            con_b.pop(khop)
    return con_a, con_b


def _theo_khoa(ds: list[dict], cot_khoa: Any) -> dict[str, list[dict]]:
    """Gom dòng theo khóa dạng chữ: 1, 1.0 và '1' là cùng một khóa."""
    nhom: dict[str, list[dict]] = {}
    for dong in ds:
        nhom.setdefault(chuan_gia_tri(dong[cot_khoa]), []).append(dong)
    return nhom


def so_sanh_theo_khoa(ds_a: list[dict], ds_b: list[dict], cot: list, cot_khoa: Any) -> list[dict]:
    """Các dòng lệch, xếp theo khóa: dòng của File_A rồi tới dòng của File_B, thêm `_source` và `_ly_do`."""
    nhom_a, nhom_b = _theo_khoa(ds_a, cot_khoa), _theo_khoa(ds_b, cot_khoa)
    ra: list[dict] = []
    for khoa in dict.fromkeys([*nhom_a, *nhom_b]):
        a, b = nhom_a.get(khoa, []), nhom_b.get(khoa, [])
        con_a, con_b = _bo_cap_giong(a, b, cot)
        if khoa and len(con_a) == len(con_b) == 1:
            ly_do_a = ly_do_b = "Khác ở cột: " + ", ".join(str(c) for c in cot if _khac(con_a[0][c], con_b[0][c]))
        elif khoa and a and b and (len(a) > 1 or len(b) > 1):
            ly_do_a = ly_do_b = f"Khóa lặp: A có {len(a)} dòng, B có {len(b)} dòng"
        else:
            ly_do_a, ly_do_b = "Chỉ có ở File_A", "Chỉ có ở File_B"
        ra += [{**d, "_source": "File_A", "_ly_do": ly_do_a} for d in con_a]
        ra += [{**d, "_source": "File_B", "_ly_do": ly_do_b} for d in con_b]
    return ra
