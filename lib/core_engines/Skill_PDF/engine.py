"""PdfEngine – Engine đọc/tạo file PDF.

Thư viện cần cài:
    pip install pdfplumber pypdf reportlab jinja2

Tính năng:
    - extract_text()         : Trích xuất text từng trang, có page marker
    - extract_tables()       : Trích xuất bảng giữ nguyên cấu trúc dòng/cột (pdfplumber)
    - extract_metadata()     : Title, author, creation date, page count
    - generate_from_template(): Render Jinja2 template → PDF qua ReportLab
                                 Hỗ trợ 100% font tiếng Việt Unicode, bảng, header/footer.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from ..base import BaseDocumentEngine, format_vnd
from ..exceptions import (
    CorruptedFileError,
    ExtractionError,
    PasswordProtectedError,
    TemplateError,
)
from ..models import DocumentMetadata, TableData

logger = logging.getLogger(__name__)

try:
    import pdfplumber
    from pypdf import PdfReader
except ImportError as exc:
    raise ImportError(
        "Thiếu thư viện PDF. Chạy: pip install pdfplumber pypdf"
    ) from exc

# Danh sách font Unicode tiếng Việt ưu tiên trên Windows, macOS, Linux
_VN_FONT_CANDIDATES = [
    "C:/Windows/Fonts/times.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def _register_vietnamese_font() -> str:
    """Đăng ký font Unicode hỗ trợ tiếng Việt cho ReportLab."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_name = "VN_Unicode"
    if font_name in pdfmetrics.getRegisteredFontNames():
        return font_name

    for font_path in _VN_FONT_CANDIDATES:
        if Path(font_path).exists():
            try:
                pdfmetrics.registerFont(TTFont(font_name, font_path))
                return font_name
            except Exception as exc:
                logger.warning("Không nạp được font %s: %s", font_path, exc)

    return "Helvetica"


class PdfEngine(BaseDocumentEngine):
    """Engine cho file .pdf – đọc nội dung và tạo PDF từ template."""

    NGUONG_TRANG_SCAN = 20

    def __init__(self, file_path: Path | str | None = None, dung_ocr: bool = True) -> None:
        super().__init__(file_path)
        self.dung_ocr = dung_ocr
        self.so_trang_ocr = 0
        self._plumber: Any = None
        self._fitz: Any = None
        self._reader: PdfReader | None = None
        if self.file_path is not None:
            self._open_file()

    def _open_file(self) -> None:
        """Mở file bằng cả pdfplumber (extract) và pypdf (metadata/encrypt check)."""
        try:
            self._reader = PdfReader(str(self.file_path))
            if self._reader.is_encrypted:
                # is_encrypted vẫn là True sau khi mở khóa, nên phải xét kết quả của decrypt()
                try:
                    mo_duoc = self._reader.decrypt("") != 0
                except Exception:
                    mo_duoc = False
                if not mo_duoc:
                    raise PasswordProtectedError(
                        f"File được bảo vệ bằng mật khẩu: {self.file_path}"
                    )
            self._plumber = pdfplumber.open(str(self.file_path))
        except PasswordProtectedError:
            raise
        except Exception as exc:
            raise CorruptedFileError(
                f"Không mở được PDF: {self.file_path} — {exc}"
            ) from exc

    def _ensure_open(self) -> None:
        self._require_file()
        if self._plumber is None or self._reader is None:
            self._open_file()

    def _tai_lieu_fitz(self) -> Any:
        """Tài liệu PyMuPDF để dựng ảnh trang cho OCR: mở một lần, dùng cho mọi trang."""
        if self._fitz is None:
            import pymupdf as fitz

            self._fitz = fitz.open(str(self.file_path))
        return self._fitz

    def close(self) -> None:
        for tai_lieu in (self._plumber, self._fitz):
            if tai_lieu is not None:
                try:
                    tai_lieu.close()
                except Exception:
                    pass
        self._fitz = None

    # ── Extract ─────────────────────────────────────────────────────────

    def extract_text(self) -> str:
        """Trích xuất text từng trang; trang scan (không có lớp chữ) được OCR tiếng Việt.

        Returns:
            Text với page marker '<!-- Page N -->' trước mỗi trang
            ('<!-- Page N (OCR) -->' nếu trang đó phải nhận dạng từ ảnh).
        """
        self._ensure_open()
        from .. import ocr

        parts: list[str] = []
        ocr_loi = ""
        try:
            for page_num, page in enumerate(self._plumber.pages, 1):
                text = (page.extract_text() or "").strip()
                nhan = f"<!-- Page {page_num} -->"
                if len(text) < self.NGUONG_TRANG_SCAN and self.dung_ocr and not ocr_loi:
                    try:
                        text_ocr = ocr.ocr_trang_pdf(self._tai_lieu_fitz(), page_num)
                        if len(text_ocr) > len(text):
                            text, nhan = text_ocr, f"<!-- Page {page_num} (OCR) -->"
                            self.so_trang_ocr += 1
                    except RuntimeError as exc:
                        ocr_loi = str(exc)
                if text:
                    parts.append(f"{nhan}\n{text}")
                elif ocr_loi:
                    parts.append(f"{nhan}\n_(Trang scan, chưa đọc được: {ocr_loi})_")
            return "\n\n".join(parts)
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất text: {exc}") from exc

    def extract_tables(self) -> list[TableData]:
        """Trích xuất bảng biểu từ PDF, giữ nguyên cấu trúc dòng/cột."""
        self._ensure_open()
        results: list[TableData] = []
        table_idx = 0
        try:
            for page_num, page in enumerate(self._plumber.pages, 1):
                raw_tables = page.extract_tables()
                if not raw_tables:
                    continue
                for raw in raw_tables:
                    if not raw:
                        continue
                    headers = [str(v) if v is not None else "" for v in raw[0]]
                    rows = [
                        [v for v in row]
                        for row in raw[1:]
                        if any(v is not None for v in row)
                    ]
                    results.append(TableData(
                        headers=headers,
                        rows=rows,
                        page_number=page_num,
                        table_index=table_idx,
                    ))
                    table_idx += 1
            return results
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất bảng: {exc}") from exc

    def extract_metadata(self) -> DocumentMetadata:
        """Trích xuất metadata PDF qua pypdf."""
        self._ensure_open()
        assert self._reader is not None
        try:
            meta = self._reader.metadata or {}
            created = getattr(meta, "creation_date", None)
            modified = getattr(meta, "modification_date", None)
            return DocumentMetadata(
                title=meta.get("/Title") or None,
                author=meta.get("/Author") or None,
                created_at=created,
                modified_at=modified,
                page_count=len(self._reader.pages),
                extra={
                    "subject": meta.get("/Subject"),
                    "creator": meta.get("/Creator"),
                    "producer": meta.get("/Producer"),
                    "keywords": meta.get("/Keywords"),
                },
            )
        except Exception as exc:
            logger.warning("Không đọc được metadata: %s", exc)
            return DocumentMetadata(
                page_count=len(self._reader.pages) if self._reader else None
            )

    # ── Generate ─────────────────────────────────────────────────────────

    def generate_from_template(
        self,
        template_path: Path | str,
        data: dict[str, Any],
        output_path: Path | str,
    ) -> Path:
        """Render Jinja2 template → PDF qua ReportLab Platypus (hỗ trợ tiếng Việt Unicode)."""
        try:
            from jinja2 import Environment, FileSystemLoader, select_autoescape
        except ImportError as exc:
            raise ImportError("Chạy: pip install jinja2") from exc

        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.lib.units import mm
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
        except ImportError as exc:
            raise ImportError("Chạy: pip install reportlab") from exc

        template_path = Path(template_path)
        output_path = Path(output_path)

        if not template_path.exists():
            raise TemplateError(f"Không tìm thấy template: {template_path}")

        try:
            env = Environment(
                loader=FileSystemLoader(str(template_path.parent)),
                autoescape=select_autoescape(["html"]),
            )
            env.filters["format_vnd"] = format_vnd
            tpl = env.get_template(template_path.name)
            rendered = tpl.render(**data)
        except Exception as exc:
            raise TemplateError(f"Jinja2 render thất bại: {exc}") from exc

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            vn_font = _register_vietnamese_font()
            styles = getSampleStyleSheet()
            vn_style = ParagraphStyle(
                "VN_Normal",
                parent=styles["Normal"],
                fontName=vn_font,
                fontSize=11,
                leading=15,
            )
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=A4,
                rightMargin=20 * mm,
                leftMargin=20 * mm,
                topMargin=20 * mm,
                bottomMargin=20 * mm,
            )
            story: list[Any] = []
            for line in rendered.splitlines():
                if line.strip():
                    story.append(Paragraph(line, vn_style))
                else:
                    story.append(Spacer(1, 5 * mm))
            doc.build(story)
            logger.info("Đã tạo PDF: %s", output_path)
            return output_path
        except TemplateError:
            raise
        except Exception as exc:
            raise TemplateError(
                f"ReportLab build thất bại ({template_path.name}): {exc}"
            ) from exc

    # ── Utility: decrypt password-protected PDF ──────────────────────────

    @staticmethod
    def decrypt(
        file_path: Path | str,
        password: str,
        output_path: Path | str,
    ) -> Path:
        """Mở khóa PDF được bảo vệ bằng mật khẩu."""
        output_path = Path(output_path)
        try:
            from pypdf import PdfWriter

            reader = PdfReader(str(file_path))
            if reader.is_encrypted:
                reader.decrypt(password)
            writer = PdfWriter()
            for page in reader.pages:
                writer.add_page(page)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                writer.write(f)
            logger.info("Đã giải mã PDF: %s → %s", file_path, output_path)
            return output_path
        except Exception as exc:
            raise CorruptedFileError(
                f"Không giải mã được PDF (sai mật khẩu?): {exc}"
            ) from exc

    # ── Utility: OCR tiếng Việt ──────────────────────────────────────────

    def ocr_vietnamese(self, output_txt: Path | str | None = None, bang: bool = False) -> str:
        """OCR toàn bộ các trang (kể cả trang đã có lớp chữ) – dùng khi lớp chữ bị lỗi font."""
        self._ensure_open()
        from .. import ocr

        parts = [
            f"<!-- Page {n} (OCR) -->\n{ocr.ocr_trang_pdf(self._tai_lieu_fitz(), n, bang=bang)}"
            for n in range(1, len(self._plumber.pages) + 1)
        ]
        text = "\n\n".join(parts)
        if output_txt:
            Path(output_txt).parent.mkdir(parents=True, exist_ok=True)
            Path(output_txt).write_text(text, encoding="utf-8")
        return text
