"""DocxEngine – Engine đọc/tạo file Word (.docx).

Thư viện cần cài:
    pip install python-docx docxtpl jinja2

Tính năng:
    - extract_text()         : Trích xuất text, giữ cấu trúc Heading (#, ##, ###)
    - extract_tables()       : Trích xuất bảng với headers + rows
    - extract_metadata()     : Author, title, created/modified date
    - generate_from_template(): Fill {{placeholder}} Jinja2-style vào .docx template
                                 Giữ nguyên 100% định dạng, font, logo của template.
                                 Hỗ trợ: {{ var }}, {{ var | format_vnd }}, {% for %}, {{ image }}.
    - create_from_markdown() : Xuất nội dung Markdown (hợp đồng, SOP, báo cáo) ra file .docx
                                 với định dạng bảng biểu, tiêu đề, in đậm chuẩn tiếng Việt.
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
    from docx import Document
except ImportError as exc:
    raise ImportError(
        "Thiếu thư viện DOCX. Chạy: pip install python-docx"
    ) from exc


# Map tên style Word → prefix Markdown heading
_HEADING_PREFIX: dict[str, str] = {
    "Title": "# ",
    "Heading 1": "# ",
    "Heading 2": "## ",
    "Heading 3": "### ",
    "Heading 4": "#### ",
    "Heading 5": "##### ",
}


class DocxEngine(BaseDocumentEngine):
    """Engine cho file .docx – đọc và tạo tài liệu Word chuyên nghiệp."""

    def __init__(self, file_path: Path | str | None = None) -> None:
        super().__init__(file_path)
        self._doc: Any = None
        if self.file_path is not None:
            try:
                self._doc = Document(str(self.file_path))
            except Exception as exc:
                msg = str(exc).lower()
                if "password" in msg or "encrypt" in msg:
                    raise PasswordProtectedError(
                        f"File được bảo vệ bằng mật khẩu: {self.file_path}"
                    ) from exc
                raise CorruptedFileError(
                    f"Không mở được DOCX: {self.file_path} — {exc}"
                ) from exc

    def _ensure_doc(self) -> Any:
        self._require_file()
        return self._doc

    # ── Extract ─────────────────────────────────────────────────────────

    def extract_text(self) -> str:
        """Trích xuất text, thêm prefix Markdown cho Heading.

        Returns:
            Chuỗi text với cấu trúc heading dạng: '# Tiêu đề', '## Mục 1', ...
        """
        doc = self._ensure_doc()
        lines: list[str] = []
        try:
            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                style_name = para.style.name if para.style else ""
                prefix = _HEADING_PREFIX.get(style_name, "")
                lines.append(f"{prefix}{text}")
            return "\n\n".join(lines)
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất text: {exc}") from exc

    def extract_tables(self) -> list[TableData]:
        """Trích xuất toàn bộ bảng trong tài liệu.

        Returns:
            Danh sách TableData, mỗi phần tử là 1 bảng với headers + rows.
        """
        doc = self._ensure_doc()
        results: list[TableData] = []
        try:
            for idx, table in enumerate(doc.tables):
                if not table.rows:
                    continue
                headers = [cell.text.strip() for cell in table.rows[0].cells]
                rows = [
                    [cell.text.strip() for cell in row.cells]
                    for row in table.rows[1:]
                ]
                results.append(TableData(
                    headers=headers,
                    rows=rows,
                    table_index=idx,
                ))
            return results
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất bảng: {exc}") from exc

    def extract_metadata(self) -> DocumentMetadata:
        """Trích xuất core properties của file DOCX.

        Returns:
            DocumentMetadata với title, author, created_at, modified_at.
        """
        doc = self._ensure_doc()
        try:
            props = doc.core_properties
            return DocumentMetadata(
                title=props.title or None,
                author=props.author or None,
                created_at=props.created,
                modified_at=props.modified,
                extra={
                    "subject": props.subject,
                    "keywords": props.keywords,
                    "category": props.category,
                    "revision": props.revision,
                    "last_modified_by": props.last_modified_by,
                },
            )
        except Exception as exc:
            logger.warning("Không đọc được metadata: %s", exc)
            return DocumentMetadata()

    # ── Generate ─────────────────────────────────────────────────────────

    def generate_from_template(
        self,
        template_path: Path | str,
        data: dict[str, Any],
        output_path: Path | str,
    ) -> Path:
        """Điền dữ liệu vào .docx template, giữ nguyên toàn bộ định dạng.

        Sử dụng thư viện docxtpl (Jinja2-style bên trong Word):
            - {{ ten_khach }}               ← scalar value
            - {{ so_tien | format_vnd }}    ← custom Jinja2 filter định dạng tiền VNĐ
            - {% for row in bang_chi_tiet %}
              {{ row.ten_hang }} {{ row.so_luong }}
              {% endfor %}                  ← bảng động
            - {{ logo_img }}                ← inline image (InlineImage object)

        Args:
            template_path: File .docx có logo/brand + Jinja2 placeholders.
            data: Dict key → value.
            output_path: Đường dẫn lưu file kết quả.

        Returns:
            Path đến file .docx đã tạo.

        Raises:
            TemplateError: Nếu template không tồn tại hoặc render thất bại.
        """
        try:
            from docxtpl import DocxTemplate
            from jinja2.sandbox import SandboxedEnvironment
        except ImportError as exc:
            raise ImportError(
                "Thiếu thư viện template. Chạy: pip install docxtpl jinja2"
            ) from exc

        template_path = Path(template_path)
        output_path = Path(output_path)

        if not template_path.exists():
            raise TemplateError(f"Không tìm thấy template: {template_path}")

        try:
            # autoescape: dữ liệu có & < > không làm hỏng XML; sandbox: mẫu lạ không gọi được mã Python
            jinja_env = SandboxedEnvironment(autoescape=True)
            jinja_env.filters["format_vnd"] = format_vnd

            tpl = DocxTemplate(str(template_path))
            tpl.render(data, jinja_env=jinja_env)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            tpl.save(str(output_path))
            logger.info("Đã tạo DOCX: %s", output_path)
            return output_path
        except TemplateError:
            raise
        except Exception as exc:
            raise TemplateError(
                f"Render template thất bại ({template_path.name}): {exc}"
            ) from exc

    @staticmethod
    def create_from_markdown(
        markdown_text: str,
        output_path: Path | str,
        font_name: str = "Times New Roman",
        font_size_pt: int = 13,
        thu_muc_goc: Path | str | None = None,
    ) -> Path:
        """Tạo file .docx từ Markdown theo cách trình bày báo cáo tiếng Việt (xem xuat_ban.py)."""
        from ..xuat_ban import md_sang_docx

        return md_sang_docx(
            markdown_text, output_path, font=font_name, co_chu=font_size_pt, thu_muc_goc=thu_muc_goc
        )

    def to_markdown(self) -> str:
        """Markdown theo đúng thứ tự xuất hiện trong văn bản (đoạn văn và bảng xen kẽ)."""
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        doc = self._ensure_doc()
        parts: list[str] = []
        try:
            for phan_tu in doc.element.body.iterchildren():
                the = phan_tu.tag.rsplit("}", 1)[-1]
                if the == "p":
                    para = Paragraph(phan_tu, doc)
                    text = para.text.strip()
                    if not text:
                        continue
                    style_name = para.style.name if para.style else ""
                    if style_name.startswith("List"):
                        parts.append(f"- {text}")
                    else:
                        parts.append(f"{_HEADING_PREFIX.get(style_name, '')}{text}")
                elif the == "tbl":
                    parts.append(self._bang_sang_md(Table(phan_tu, doc)))
            return "\n\n".join(p for p in parts if p)
        except Exception as exc:
            raise ExtractionError(f"Lỗi chuyển DOCX sang Markdown: {exc}") from exc

    @staticmethod
    def _bang_sang_md(table: Any) -> str:
        dong_md: list[str] = []
        for r_idx, row in enumerate(table.rows):
            o: list[str] = []
            da_gap: set[int] = set()
            for cell in row.cells:
                if id(cell._tc) in da_gap:
                    o.append("")
                    continue
                da_gap.add(id(cell._tc))
                o.append(cell.text.strip().replace("|", "/").replace("\n", "<br>"))
            dong_md.append("| " + " | ".join(o) + " |")
            if r_idx == 0:
                dong_md.append("| " + " | ".join("---" for _ in o) + " |")
        return "\n".join(dong_md)

    # ── Helper methods ───────────────────────────────────────────────────

    @staticmethod
    def get_headings(file_path: Path | str) -> list[dict[str, Any]]:
        """Trả về danh sách heading để tạo mục lục (Table of Contents).

        Returns:
            List of {"level": 1, "text": "Chương 1", "paragraph_index": 0}
        """
        doc = Document(str(file_path))
        headings = []
        for i, para in enumerate(doc.paragraphs):
            style_name = para.style.name if para.style else ""
            for h_style, prefix in _HEADING_PREFIX.items():
                if style_name == h_style and para.text.strip():
                    level = len(prefix.strip())
                    headings.append({
                        "level": level,
                        "text": para.text.strip(),
                        "paragraph_index": i,
                    })
        return headings
