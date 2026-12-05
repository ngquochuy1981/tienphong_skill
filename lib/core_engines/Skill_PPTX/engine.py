"""PptxEngine – Engine đọc/tạo file PowerPoint (.pptx).

Thư viện cần cài:
    pip install python-pptx

Tính năng:
    - extract_text()         : Trích xuất text từng slide (## Slide N)
    - extract_tables()       : Trích xuất bảng trong slide
    - extract_metadata()     : Title, author, page_count (số slide), slide dimensions
    - generate_from_template(): Điền {{placeholder}} vào .pptx template chuyên nghiệp.
                                 Replace ở cấp RUN – giữ nguyên font, màu, size từng ký tự.
                                 Hỗ trợ chèn ảnh vào placeholder shape.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from ..base import BaseDocumentEngine
from ..exceptions import (
    CorruptedFileError,
    ExtractionError,
    TemplateError,
)
from ..models import DocumentMetadata, TableData

logger = logging.getLogger(__name__)

try:
    from pptx import Presentation
except ImportError as exc:
    raise ImportError(
        "Thiếu thư viện PPTX. Chạy: pip install python-pptx"
    ) from exc

_PLACEHOLDER_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class PptxEngine(BaseDocumentEngine):
    """Engine cho file .pptx – đọc và tạo slide PowerPoint chuyên nghiệp."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        super().__init__(file_path)
        self._prs: Any = None
        if self.file_path is not None:
            try:
                self._prs = Presentation(str(self.file_path))
            except Exception as exc:
                raise CorruptedFileError(
                    f"Không mở được PPTX: {self.file_path} — {exc}"
                ) from exc

    def _ensure_prs(self) -> Any:
        self._require_file()
        return self._prs

    # ── Extract ─────────────────────────────────────────────────────────

    def extract_text(self) -> str:
        """Trích xuất text từng slide.

        Returns:
            Text với header '## Slide N' trước mỗi slide.
        """
        prs = self._ensure_prs()
        lines: list[str] = []
        try:
            for slide_num, slide in enumerate(prs.slides, 1):
                lines.append(f"\n## Slide {slide_num}")
                for shape in slide.shapes:
                    if not shape.has_text_frame:
                        continue
                    for para in shape.text_frame.paragraphs:
                        text = para.text.strip()
                        if text:
                            lines.append(text)
            return "\n".join(lines).strip()
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất text: {exc}") from exc

    def extract_tables(self) -> list[TableData]:
        """Trích xuất bảng từ tất cả slide."""
        prs = self._ensure_prs()
        results: list[TableData] = []
        table_idx = 0
        try:
            for slide_num, slide in enumerate(prs.slides, 1):
                for shape in slide.shapes:
                    if not shape.has_table:
                        continue
                    tbl = shape.table
                    n_rows = len(tbl.rows)
                    n_cols = len(tbl.columns)
                    if n_rows == 0:
                        continue
                    headers = [tbl.cell(0, c).text.strip() for c in range(n_cols)]
                    rows = [
                        [tbl.cell(r, c).text.strip() for c in range(n_cols)]
                        for r in range(1, n_rows)
                    ]
                    results.append(TableData(
                        headers=headers,
                        rows=rows,
                        page_number=slide_num,
                        table_index=table_idx,
                    ))
                    table_idx += 1
            return results
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất bảng: {exc}") from exc

    def extract_metadata(self) -> DocumentMetadata:
        """Trích xuất metadata bài thuyết trình."""
        prs = self._ensure_prs()
        try:
            props = prs.core_properties
            return DocumentMetadata(
                title=props.title or None,
                author=props.author or None,
                created_at=props.created,
                modified_at=props.modified,
                page_count=len(prs.slides),
                extra={
                    "subject": props.subject,
                    "keywords": props.keywords,
                    "slide_width_emu": prs.slide_width,
                    "slide_height_emu": prs.slide_height,
                    "slide_layout_count": len(prs.slide_layouts),
                },
            )
        except Exception as exc:
            logger.warning("Không đọc được metadata: %s", exc)
            return DocumentMetadata(page_count=len(prs.slides))

    # ── Generate ─────────────────────────────────────────────────────────

    def generate_from_template(
        self,
        template_path: Path | str,
        data: dict[str, Any],
        output_path: Path | str,
    ) -> Path:
        """Điền {{placeholder}} vào .pptx template, giữ nguyên toàn bộ định dạng."""
        template_path = Path(template_path)
        output_path = Path(output_path)

        if not template_path.exists():
            raise TemplateError(f"Không tìm thấy template: {template_path}")

        try:
            prs = Presentation(str(template_path))
        except Exception as exc:
            raise TemplateError(f"Không mở được PPTX template: {exc}") from exc

        image_data = {k: Path(v) for k, v in data.items() if k.startswith("image_")}
        text_data = {k: v for k, v in data.items() if not k.startswith("image_")}

        try:
            for slide in prs.slides:
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        self._replace_in_text_frame(shape.text_frame, text_data)
                    if shape.has_table:
                        self._replace_in_table(shape.table, text_data)

            if image_data:
                self._insert_images(prs, image_data)

            output_path.parent.mkdir(parents=True, exist_ok=True)
            prs.save(str(output_path))
            logger.info("Đã tạo PPTX: %s", output_path)
            return output_path
        except TemplateError:
            raise
        except Exception as exc:
            raise TemplateError(
                f"Render template thất bại ({template_path.name}): {exc}"
            ) from exc

    # ── Private helpers ───────────────────────────────────────────────────

    def _replace_in_text_frame(self, text_frame: Any, data: dict[str, Any]) -> None:
        """Replace {{key}} ở cấp run để giữ nguyên formatting từng ký tự."""
        for para in text_frame.paragraphs:
            full_text = "".join(r.text for r in para.runs)
            if "{{" not in full_text:
                continue

            new_text = _PLACEHOLDER_RE.sub(
                lambda m: str(data.get(m.group(1), m.group(0))),
                full_text,
            )

            if new_text == full_text:
                continue

            if para.runs:
                para.runs[0].text = new_text
                for run in para.runs[1:]:
                    run.text = ""

    def _replace_in_table(self, table: Any, data: dict[str, Any]) -> None:
        """Replace {{key}} trong tất cả cell của bảng."""
        for row in table.rows:
            for cell in row.cells:
                self._replace_in_text_frame(cell.text_frame, data)

    def _insert_images(self, prs: Any, image_data: dict[str, Path]) -> None:
        """Chèn ảnh vào shape placeholder được đặt tên theo convention 'image_<key>'."""
        for slide in prs.slides:
            for shape in list(slide.shapes):
                matched_key = None
                if shape.name in image_data:
                    matched_key = shape.name
                elif f"image_{shape.name}" in image_data:
                    matched_key = f"image_{shape.name}"
                if not matched_key:
                    continue
                img_path = image_data[matched_key]
                if not img_path.exists():
                    logger.warning("Không tìm thấy ảnh: %s", img_path)
                    continue
                left = shape.left
                top = shape.top
                height = shape.height
                sp = shape._element
                sp.getparent().remove(sp)
                slide.shapes.add_picture(str(img_path), left, top, height=height)
                logger.debug("Đã chèn ảnh '%s' vào slide", img_path.name)
