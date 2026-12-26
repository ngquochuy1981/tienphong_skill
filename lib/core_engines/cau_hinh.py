"""Cấu hình và mẫu riêng của từng công trình.

- Thông số: `00-thong-tin/thong_tin_cong_trinh.yaml`.
- Mẫu riêng: `00-thong-tin/mau/<loại>/` (nếu có) được dùng thay cho mẫu chung trong `mau/<loại>/`.
- Bố cục mẫu báo cáo tuần: `bo_cuc_bao_cao_tuan.yaml` cạnh mẫu Word (nếu có), không thì bản mẫu trong `config/`.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

from .duong_dan import GOC_PLUGIN, thu_muc_du_lieu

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


_BO_CUC_TUAN = {
    "doan_word": {"khoa": str, "muc": str, "doan": int, "bat_dau": str, "giu": str},
    "phu_luc_03": {"loai": str, "ten": str, "hang_dau": int, "so_hang": int, "dong_phieu": int},
}


def doc_bo_cuc_tuan(mau_word: Path) -> dict[str, list[dict[str, Any]]]:
    """Vị trí các đoạn trong mẫu Word và các bảng PL03 của báo cáo tuần."""
    import yaml

    bo_cuc = yaml.safe_load((GOC_PLUGIN / "config" / "bo_cuc_bao_cao_tuan.mau.yaml").read_text(encoding="utf-8"))
    tep = mau_word.parent / "bo_cuc_bao_cao_tuan.yaml"
    if not tep.exists():
        return bo_cuc
    try:
        rieng = yaml.safe_load(tep.read_text(encoding="utf-8-sig")) or {}
    except yaml.YAMLError as loi:
        raise ValueError(f"File {tep} viết sai cú pháp: {loi}")
    for phan, cac_o in _BO_CUC_TUAN.items():
        if not isinstance(rieng, dict) or phan not in rieng:
            continue
        ds = rieng[phan]
        for i, muc in enumerate(ds if isinstance(ds, list) else [None], 1):
            sai = [o for o, kieu in cac_o.items() if not isinstance(muc, dict) or not isinstance(muc.get(o), kieu)]
            if sai:
                raise ValueError(f"File {tep}, phần {phan}, dòng {i}: thiếu hoặc sai kiểu ở {', '.join(sai)}")
        bo_cuc[phan] = ds
    return bo_cuc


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
