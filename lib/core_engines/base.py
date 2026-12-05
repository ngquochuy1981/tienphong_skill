"""BaseDocumentEngine – abstract interface thống nhất cho mọi định dạng tài liệu."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .exceptions import ExtractionError
from .models import DocumentMetadata, ExtractionResult, TableData

logger = logging.getLogger(__name__)


def format_vnd(value: Any) -> str:
    """Format số tiền sang chuẩn VNĐ (VD: 15000000 -> '15.000.000 VNĐ')."""
    try:
        num = float(str(value).replace(",", "").replace(".", "").strip())
        formatted = f"{num:,.0f}".replace(",", ".")
        return f"{formatted} VNĐ"
    except (ValueError, TypeError):
        return str(value)


class BaseDocumentEngine(ABC):
    """Interface chuẩn cho DOCX, EXCEL, PDF, PPTX engines.

    Luồng sử dụng trong Agentic Framework:
        1. Đọc tài liệu:
           with DocxEngine("file.docx") as engine:
               result = engine.to_json()        # Hoặc engine.to_markdown()
        2. Tạo tài liệu từ template (không cần truyền file đầu vào):
           DocxEngine().generate_from_template(
               "templates/docx/hop_dong.docx", data, "output/result.docx"
           )
    """

    def __init__(self, file_path: Path | str | None = None) -> None:
        self.file_path: Path | None = Path(file_path) if file_path is not None else None
        if self.file_path is not None:
            if not self.file_path.exists():
                raise FileNotFoundError(f"Không tìm thấy file: {self.file_path}")
            if not self.file_path.is_file():
                raise ValueError(f"Đường dẫn không phải file: {self.file_path}")

    def _require_file(self) -> Path:
        """Đảm bảo file_path đã được cung cấp trước khi gọi các hàm extract."""
        if self.file_path is None:
            raise ExtractionError(
                f"Chưa cung cấp đường dẫn file cho {self.__class__.__name__}. "
                "Hãy khởi tạo với file_path trước khi gọi extract."
            )
        return self.file_path

    def __enter__(self) -> "BaseDocumentEngine":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def close(self) -> None:
        """Giải phóng tài nguyên. Override trong subclass nếu cần."""

    # ── Abstract: phải implement trong mỗi engine ────────────────────────

    @abstractmethod
    def extract_text(self) -> str:
        """Trích xuất toàn bộ text, giữ cấu trúc Heading (# H1, ## H2, ...)."""

    @abstractmethod
    def extract_tables(self) -> list[TableData]:
        """Trích xuất bảng biểu, bảo toàn cấu trúc dòng/cột."""

    @abstractmethod
    def extract_metadata(self) -> DocumentMetadata:
        """Trích xuất metadata: tác giả, tiêu đề, ngày tạo, số trang."""

    @abstractmethod
    def generate_from_template(
        self,
        template_path: Path | str,
        data: dict[str, Any],
        output_path: Path | str,
    ) -> Path:
        """Điền {{placeholder}} vào file template có sẵn và lưu ra output.

        Args:
            template_path: File .docx/.xlsx/.pptx/.html có logo/brand + {{placeholders}}.
            data: Dict ánh xạ key → value. Key đặc biệt:
                  - "table_rows": list[list] để chèn bảng dữ liệu.
                  - "image_<name>": Path ảnh để chèn vào placeholder shape.
            output_path: Đường dẫn file kết quả.

        Returns:
            Path đến file đã tạo.
        """

    # ── Concrete: các skill AI gọi trực tiếp ────────────────────────────

    def to_markdown(self) -> str:
        """Chuyển toàn bộ tài liệu sang chuỗi Markdown."""
        parts: list[str] = [self.extract_text()]
        try:
            for i, table in enumerate(self.extract_tables()):
                label = f"Table {i + 1}"
                if table.sheet_name:
                    label += f" — {table.sheet_name}"
                elif table.page_number:
                    label += f" (trang {table.page_number})"
                parts.append(f"\n### {label}")
                if table.headers:
                    parts.append("| " + " | ".join(str(h) for h in table.headers) + " |")
                    parts.append("| " + " | ".join("---" for _ in table.headers) + " |")
                for row in table.rows:
                    parts.append("| " + " | ".join(
                        str(c) if c is not None else "" for c in row
                    ) + " |")
        except ExtractionError as e:
            logger.warning("Bỏ qua table khi tạo Markdown: %s", e)
        return "\n".join(parts)

    def to_json(self) -> dict[str, Any]:
        """Xuất toàn bộ nội dung dưới dạng JSON-serializable dict.

        Đây là dữ liệu chuẩn gửi cho các AI skill phân tích.
        """
        meta = self.extract_metadata()
        tables = self.extract_tables()
        return {
            "metadata": {
                "title": meta.title,
                "author": meta.author,
                "created_at": meta.created_at.isoformat() if meta.created_at else None,
                "modified_at": meta.modified_at.isoformat() if meta.modified_at else None,
                "page_count": meta.page_count,
                "sheet_names": meta.sheet_names,
                "extra": meta.extra,
            },
            "text": self.extract_text(),
            "tables": [
                {
                    "index": t.table_index,
                    "sheet_name": t.sheet_name,
                    "page_number": t.page_number,
                    "headers": t.headers,
                    "rows": [
                        [str(c) if c is not None else None for c in row]
                        for row in t.rows
                    ],
                }
                for t in tables
            ],
        }

    def extract(self) -> ExtractionResult:
        """Gọi một lần, trả về tất cả: text + tables + metadata + markdown."""
        return ExtractionResult(
            text=self.extract_text(),
            tables=self.extract_tables(),
            metadata=self.extract_metadata(),
            markdown=self.to_markdown(),
        )
