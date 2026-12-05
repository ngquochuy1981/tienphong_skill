"""Chuyển đổi đầu vào sang Markdown và quản lý thư mục hồ sơ từng công trình."""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path
from typing import Any

from .duong_dan import GOC_PLUGIN, doc_ho_so, ten_khong_dau, thu_muc_du_lieu
from .ocr import DUOI_ANH

DUOI_CU = {".doc", ".rtf", ".xls", ".ppt"}
DUOI_DOC_DUOC = {".docx", ".xlsx", ".xlsm", ".pdf", ".pptx", ".md", ".txt", ".csv"} | DUOI_CU | DUOI_ANH
THU_MUC_CON = ["00-thong-tin", "01-dau-vao", "02-md", "03-ket-qua-md", "04-bao-cao"]
LOAI_MAU = ["bao-cao-dinh-ky", "bao-cao-dot-xuat", "nhat-ky", "tien-do", "an-toan-lao-dong", "nghiem-thu", "ho-so-phap-ly", "khac"]


def mo_engine(tep: Path, dung_ocr: bool = True, bang: bool = False) -> Any:
    from . import DocxEngine, ExcelEngine, ImageEngine, PdfEngine, PptxEngine

    duoi = tep.suffix.lower()
    if duoi == ".docx":
        return DocxEngine(tep)
    if duoi in (".xlsx", ".xlsm"):
        return ExcelEngine(tep)
    if duoi == ".pdf":
        return PdfEngine(tep, dung_ocr=dung_ocr)
    if duoi == ".pptx":
        return PptxEngine(tep)
    if duoi in DUOI_ANH:
        return ImageEngine(tep, dung_ocr=dung_ocr, bang=bang)
    raise ValueError(f"Định dạng chưa hỗ trợ: {duoi}")


def doc_sang_md(tep: Path | str, dung_ocr: bool = True, bang: bool = False, dinh_dang: str = "md") -> tuple[Any, dict[str, Any]]:
    """Đọc một file bất kỳ. Trả về (nội dung, thông tin phụ như số trang phải OCR)."""
    tep = Path(tep)
    duoi = tep.suffix.lower()
    if duoi in (".md", ".txt", ".csv"):
        return tep.read_text(encoding="utf-8-sig", errors="replace"), {}
    with tempfile.TemporaryDirectory() as tam:
        if duoi in DUOI_CU:
            from .van_phong import doi_dinh_dang_cu

            tep = doi_dinh_dang_cu(tep, tam)
        with mo_engine(tep, dung_ocr=dung_ocr, bang=bang) as eng:
            if dinh_dang == "json":
                noi_dung = eng.to_json()
            elif dinh_dang == "text":
                noi_dung = eng.extract_text()
            else:
                noi_dung = eng.to_markdown()
            return noi_dung, {"so_trang_ocr": getattr(eng, "so_trang_ocr", 0), "ghi_chu_ocr": getattr(eng, "ghi_chu_ocr", "")}


def chuyen_thu_muc(nguon: Path | str, dich: Path | str | None = None, dung_ocr: bool = True, lam_lai: bool = False) -> Path:
    """Chuyển mọi file trong thư mục nguồn sang .md, giữ cấu trúc thư mục con, ghi kèm _MUC_LUC.md."""
    nguon = Path(nguon).resolve()
    if dich is None:
        dich = nguon.parent / "02-md" if nguon.name == "01-dau-vao" else nguon.parent / f"{nguon.name}-md"
    dich = Path(dich).resolve()
    cac_tep = [nguon] if nguon.is_file() else sorted(
        t for t in nguon.rglob("*")
        if t.is_file() and t.suffix.lower() in DUOI_DOC_DUOC and not t.name.startswith(("~$", ".")) and dich not in t.parents
    )
    goc = nguon.parent if nguon.is_file() else nguon
    muc_luc = [f"# Mục lục dữ liệu đã chuyển sang Markdown ({date.today():%d/%m/%Y})", "",
               f"Nguồn: `{goc.as_posix()}`", "", "| File Markdown | File gốc | Số ký tự | Ghi chú |", "|---|---|---|---|"]
    dem = {"moi": 0, "bo_qua": 0, "loi": 0}
    for tep in cac_tep:
        tuong_doi = tep.relative_to(goc)
        tep_md = dich / tuong_doi.parent / f"{tep.name}.md"
        ghi_chu = ""
        if tep_md.exists() and not lam_lai and tep_md.stat().st_mtime >= tep.stat().st_mtime:
            dem["bo_qua"] += 1
            ghi_chu = "đã có từ trước"
        else:
            try:
                noi_dung, thong_tin = doc_sang_md(tep, dung_ocr=dung_ocr)
                tep_md.parent.mkdir(parents=True, exist_ok=True)
                tep_md.write_text(f"<!-- Nguồn: {tep.as_posix()} -->\n\n{noi_dung}\n", encoding="utf-8")
                dem["moi"] += 1
                if thong_tin.get("so_trang_ocr"):
                    ghi_chu = f"{thong_tin['so_trang_ocr']} trang OCR – cần đối chiếu bản gốc"
                elif tep.suffix.lower() in DUOI_ANH:
                    ghi_chu = thong_tin.get("ghi_chu_ocr") or "ảnh – AI nên mở xem trực tiếp"
                print(f"  [OK] {tuong_doi.as_posix()}")
            except Exception as exc:
                dem["loi"] += 1
                print(f"  [LỖI] {tuong_doi.as_posix()}: {exc}")
                muc_luc.append(f"| – | {tuong_doi.as_posix()} | – | LỖI: {str(exc)[:120]} |")
                continue
        muc_luc.append(f"| {tep_md.relative_to(dich).as_posix()} | {tuong_doi.as_posix()} | {tep_md.stat().st_size:,} | {ghi_chu} |")
    dich.mkdir(parents=True, exist_ok=True)
    (dich / "_MUC_LUC.md").write_text("\n".join(muc_luc) + "\n", encoding="utf-8")
    print(f"Xong: {dem['moi']} file mới, {dem['bo_qua']} file giữ nguyên, {dem['loi']} file lỗi. Mục lục: {dich / '_MUC_LUC.md'}")
    return dich


def tao_cong_trinh(ten: str) -> Path:
    """Tạo thư mục hồ sơ cho một công trình kèm phiếu thông tin để điền."""
    goc = thu_muc_du_lieu() / "cong-trinh" / ten_khong_dau(ten)
    for con in THU_MUC_CON:
        (goc / con).mkdir(parents=True, exist_ok=True)
    phieu = goc / "00-thong-tin" / "thong_tin_cong_trinh.yaml"
    if not phieu.exists():
        mau = (GOC_PLUGIN / "config" / "thong_tin_cong_trinh.mau.yaml").read_text(encoding="utf-8")
        ho_so = doc_ho_so().get("nguoi_dung", {})
        mau = (mau.replace("{{ten_cong_trinh}}", ten)
                  .replace("{{don_vi_tvgs}}", ho_so.get("don_vi", ""))
                  .replace("{{can_bo_tvgs}}", ho_so.get("ho_ten", "")))
        phieu.write_text(mau, encoding="utf-8")
    return goc


def khoi_tao_du_lieu() -> Path:
    """Tạo thư mục dữ liệu lần đầu: hồ sơ người dùng, thư mục mẫu báo cáo, thư viện pháp lý."""
    from . import thu_vien_luat

    goc = thu_muc_du_lieu()
    (goc / "cong-trinh").mkdir(parents=True, exist_ok=True)
    for loai in LOAI_MAU:
        (goc / "mau" / loai).mkdir(parents=True, exist_ok=True)
    ho_so = goc / "ho_so.yaml"
    if not ho_so.exists():
        ho_so.write_text((GOC_PLUGIN / "config" / "ho_so.mau.yaml").read_text(encoding="utf-8"), encoding="utf-8")
    huong_dan = goc / "mau" / "DOC_TRUOC.md"
    if not huong_dan.exists():
        huong_dan.write_text((GOC_PLUGIN / "config" / "huong_dan_mau.md").read_text(encoding="utf-8"), encoding="utf-8")
    khung = goc / "mau" / "ho-so-phap-ly" / "khung_ho_so_phap_ly.csv"
    if not khung.exists():
        khung.write_bytes((GOC_PLUGIN / "data" / "khung_ho_so_phap_ly.csv").read_bytes())
    thu_vien_luat.khoi_tao()
    return goc


def liet_ke_mau() -> list[dict[str, Any]]:
    """Liệt kê các mẫu báo cáo người dùng đã đặt vào thư mục mau/, kèm danh sách {{biến}} nếu có."""
    import re

    goc = thu_muc_du_lieu() / "mau"
    ket_qua = []
    for tep in sorted(goc.rglob("*")):
        if not tep.is_file() or tep.suffix.lower() not in (".docx", ".xlsx", ".doc", ".xls", ".pptx") or tep.name.startswith("~$"):
            continue
        bien: list[str] = []
        try:
            noi_dung, _ = doc_sang_md(tep, dung_ocr=False, dinh_dang="text")
            bien = sorted(set(re.findall(r"\{\{\s*([\w.]+)", noi_dung)))
        except Exception as exc:
            bien = [f"(không đọc được: {exc})"]
        ket_qua.append({"loai": tep.parent.relative_to(goc).as_posix(), "tep": tep, "bien": bien})
    return ket_qua
