"""Đường dẫn dùng chung: thư mục plugin, thư mục dữ liệu của người dùng, hồ sơ cá nhân."""

from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path
from typing import Any

GOC_PLUGIN = Path(__file__).resolve().parent.parent.parent
TEN_THU_MUC_DU_LIEU = "TVGS-XayDung"


def thu_muc_du_lieu() -> Path:
    """Nơi chứa thư viện pháp lý, mẫu báo cáo và hồ sơ từng công trình.

    Mặc định `~/TVGS-XayDung`; đổi bằng biến môi trường TVGS_DATA.
    """
    tuy_chinh = os.environ.get("TVGS_DATA")
    return Path(tuy_chinh).expanduser() if tuy_chinh else Path.home() / TEN_THU_MUC_DU_LIEU


def doc_ho_so() -> dict[str, Any]:
    """Đọc hồ sơ người dùng (`ho_so.yaml` trong thư mục dữ liệu, nếu chưa có thì lấy bản mẫu)."""
    import yaml

    for tep in (thu_muc_du_lieu() / "ho_so.yaml", GOC_PLUGIN / "config" / "ho_so.mau.yaml"):
        if tep.exists():
            return yaml.safe_load(tep.read_text(encoding="utf-8")) or {}
    return {}


def bo_dau(chuoi: str) -> str:
    """Bỏ dấu tiếng Việt, giữ nguyên hoa/thường."""
    chuoi = chuoi.replace("Đ", "D").replace("đ", "d")
    phan_ra = unicodedata.normalize("NFD", chuoi)
    return "".join(c for c in phan_ra if unicodedata.category(c) != "Mn")


def ten_khong_dau(chuoi: str) -> str:
    """'Nhà làm việc A1' -> 'nha-lam-viec-a1' (dùng đặt tên thư mục)."""
    return re.sub(r"[^a-z0-9]+", "-", bo_dau(chuoi).lower()).strip("-")
