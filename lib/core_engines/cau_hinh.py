"""Cấu hình và mẫu riêng của từng công trình.

- Thông số: `00-thong-tin/thong_tin_cong_trinh.yaml`.
- Mẫu riêng: `00-thong-tin/mau/<loại>/` (nếu có) được dùng thay cho mẫu chung trong `mau/<loại>/`.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

from .duong_dan import thu_muc_du_lieu

PL02_DONG = [[11, 188], [194, 198]]   # các khoảng dòng công việc trong sheet tiến độ của phụ lục


def doc_cau_hinh(cong_trinh: Path | str) -> dict[str, Any]:
    import yaml

    tep = Path(cong_trinh) / "00-thong-tin" / "thong_tin_cong_trinh.yaml"
    if not tep.exists():
        return {}
    try:
        return yaml.safe_load(tep.read_text(encoding="utf-8-sig")) or {}
    except yaml.YAMLError as loi:
        raise ValueError(f"File {tep} viết sai cú pháp (kiểm tra dấu ngoặc kép, khoảng trắng đầu dòng): {loi}")


def ngay_bao_cao_dau(cong_trinh: Path | str) -> date | None:
    v = (doc_cau_hinh(cong_trinh).get("bao_cao") or {}).get("ngay_bao_cao_tuan_dau_tien")
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date) or not v:
        return v or None
    try:
        return datetime.strptime(str(v).strip(), "%d/%m/%Y").date()
    except ValueError:
        raise ValueError(f"'ngay_bao_cao_tuan_dau_tien' phải có dạng dd/mm/yyyy, đang là: {v}")


def dong_tien_do(cong_trinh: Path | str) -> list[int]:
    ds = (doc_cau_hinh(cong_trinh).get("bao_cao") or {}).get("dong_tien_do_phu_luc") or PL02_DONG
    return [r for dau, cuoi in ds for r in range(dau, cuoi + 1)]


def tim_mau(thu_muc_con: str, mau_ten: str, duoi: str, cong_trinh: Path | str | None = None) -> Path:
    goc_ds = [thu_muc_du_lieu() / "mau" / thu_muc_con]
    if cong_trinh:
        goc_ds.insert(0, Path(cong_trinh) / "00-thong-tin" / "mau" / thu_muc_con)
    for goc in goc_ds:
        ds = sorted(p for p in goc.glob(f"*{duoi}")
                    if mau_ten.lower() in p.name.lower() and not p.name.startswith("~$"))
        if len(ds) > 1:
            raise ValueError(f"Có nhiều mẫu trong {goc}: {', '.join(p.name for p in ds)} – chỉ để lại một.")
        if ds:
            return ds[0]
    raise FileNotFoundError(f"Không thấy mẫu '{mau_ten}*{duoi}' trong {goc_ds[-1]}")
