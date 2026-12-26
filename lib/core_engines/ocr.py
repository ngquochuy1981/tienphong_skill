"""Nhận dạng chữ tiếng Việt (OCR) cho ảnh chụp và PDF scan.

Dùng Tesseract (qua pytesseract). Dữ liệu ngôn ngữ `vie`/`eng` lấy từ thư mục
`tessdata/` của plugin nếu có (do script cài đặt tải về), nếu không thì dùng bản hệ thống.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

from .duong_dan import GOC_PLUGIN

DUOI_ANH = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".heif"}
DUOI_HEIC = {".heic", ".heif"}
NGON_NGU = ("vie", "eng")   # ocr_anh cần đủ cả hai
HUONG_DAN_CAI = (
    "Chưa có OCR. Chạy lại CAI-DAT-WINDOWS.bat, hoặc cài Tesseract "
    "(winget install UB-Mannheim.TesseractOCR) rồi chạy: python -m core_engines kiem-tra"
)


def tim_tesseract() -> str | None:
    co_san = shutil.which("tesseract")
    if co_san:
        return co_san
    ung_vien = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        "/opt/homebrew/bin/tesseract",
        "/usr/local/bin/tesseract",
    ]
    return next((p for p in ung_vien if os.path.exists(p)), None)


def _tessdata_plugin() -> Path | None:
    thu_muc = GOC_PLUGIN / "tessdata"
    return thu_muc if all((thu_muc / f"{n}.traineddata").exists() for n in NGON_NGU) else None


def _chuan_bi() -> Any:
    """Trả về module pytesseract đã cấu hình, hoặc ném RuntimeError kèm hướng dẫn."""
    try:
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(HUONG_DAN_CAI) from exc
    tep_chay = tim_tesseract()
    if not tep_chay:
        raise RuntimeError(HUONG_DAN_CAI)
    pytesseract.pytesseract.tesseract_cmd = tep_chay
    tessdata = _tessdata_plugin()
    if tessdata:
        os.environ["TESSDATA_PREFIX"] = str(tessdata)
    return pytesseract


def san_sang() -> tuple[bool, str]:
    try:
        pt = _chuan_bi()
        ngon_ngu = pt.get_languages(config="")
    except Exception as exc:
        return False, str(exc)
    thieu = [f"{n}.traineddata" for n in NGON_NGU if n not in ngon_ngu]
    if thieu:
        return False, f"Tesseract đã cài nhưng thiếu dữ liệu ngôn ngữ ({', '.join(thieu)}). Chạy lại script cài đặt."
    return True, f"Tesseract: {tim_tesseract()}"


def mo_tep_anh(tep: Path | str) -> Any:
    """`Image.open` có hỗ trợ HEIC (nếu có pillow-heif); người gọi tự đóng ảnh."""
    from PIL import Image

    if Path(tep).suffix.lower() in DUOI_HEIC:
        try:
            import pillow_heif

            pillow_heif.register_heif_opener()
        except ImportError as exc:
            raise RuntimeError("Ảnh HEIC cần thư viện pillow-heif: pip install pillow-heif") from exc
    return Image.open(str(tep))


def mo_anh(tep: Path | str) -> Any:
    """Mở ảnh, xoay đúng chiều theo EXIF (ảnh điện thoại), hỗ trợ HEIC nếu có pillow-heif."""
    from PIL import ImageOps

    with mo_tep_anh(tep) as anh:   # exif_transpose trả về bản sao nên đóng tệp gốc được ngay
        return ImageOps.exif_transpose(anh)


def ocr_anh(anh: Any, bang: bool = False) -> str:
    """OCR một ảnh PIL. `bang=True` giữ hàng lối tốt hơn cho bảng số liệu."""
    pt = _chuan_bi()
    anh = anh.convert("L")
    rong, cao = anh.size
    if max(rong, cao) < 1600:
        ti_le = 1600 / max(rong, cao)
        anh = anh.resize((int(rong * ti_le), int(cao * ti_le)))
    cau_hinh = "--psm 6 -c preserve_interword_spaces=1" if bang else "--psm 3"
    return pt.image_to_string(anh, lang="+".join(NGON_NGU), config=cau_hinh).strip()


def ocr_tep_anh(tep: Path | str, bang: bool = False) -> str:
    return ocr_anh(mo_anh(tep), bang=bang)


def anh_trang_pdf(tep_pdf: Any, so_trang: int, dpi: int = 300) -> Any:
    """Dựng trang PDF (đánh số từ 1) thành ảnh PIL bằng PyMuPDF.

    `tep_pdf` là đường dẫn, hoặc tài liệu fitz đang mở (khi đọc nhiều trang của cùng một file)."""
    import pymupdf as fitz
    from PIL import Image

    if not isinstance(tep_pdf, fitz.Document):
        with fitz.open(str(tep_pdf)) as tai_lieu:
            return anh_trang_pdf(tai_lieu, so_trang, dpi)
    pix = tep_pdf[so_trang - 1].get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def ocr_trang_pdf(tep_pdf: Any, so_trang: int, bang: bool = False) -> str:
    return ocr_anh(anh_trang_pdf(tep_pdf, so_trang), bang=bang)
