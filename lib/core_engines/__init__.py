"""Core Engines – tầng đọc/ghi tài liệu cho trợ lý AI của kỹ sư tư vấn giám sát xây dựng.

Cách import từ bất kỳ skill nào:
    from core_engines import DocxEngine, ExcelEngine, PdfEngine, PptxEngine, ImageEngine
    from core_engines import TableData, DocumentMetadata, ExtractionResult
    from core_engines import TemplateError, PasswordProtectedError
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .base import BaseDocumentEngine, format_vnd
from .exceptions import (
    CorruptedFileError,
    DocumentEngineError,
    ExtractionError,
    PasswordProtectedError,
    TemplateError,
    UnsupportedFormatError,
)
from .models import DocumentMetadata, ExtractionResult, TableData

if TYPE_CHECKING:
    from .Skill_DOCX.engine import DocxEngine
    from .Skill_EXCEL.engine import ExcelEngine
    from .Skill_IMAGE.engine import ImageEngine
    from .Skill_PDF.engine import PdfEngine
    from .Skill_PPTX.engine import PptxEngine

__all__ = [
    # Engines
    "BaseDocumentEngine",
    "DocxEngine",
    "ExcelEngine",
    "ImageEngine",
    "PdfEngine",
    "PptxEngine",
    # Helpers
    "format_vnd",
    # Models
    "TableData",
    "DocumentMetadata",
    "ExtractionResult",
    # Exceptions
    "DocumentEngineError",
    "PasswordProtectedError",
    "CorruptedFileError",
    "TemplateError",
    "ExtractionError",
    "UnsupportedFormatError",
]


def __getattr__(name: str) -> Any:
    """Lazy-load từng Engine khi được gọi để tránh lỗi phụ thuộc chéo."""
    if name == "DocxEngine":
        from .Skill_DOCX.engine import DocxEngine
        return DocxEngine
    if name == "ExcelEngine":
        from .Skill_EXCEL.engine import ExcelEngine
        return ExcelEngine
    if name == "ImageEngine":
        from .Skill_IMAGE.engine import ImageEngine
        return ImageEngine
    if name == "PdfEngine":
        from .Skill_PDF.engine import PdfEngine
        return PdfEngine
    if name == "PptxEngine":
        from .Skill_PPTX.engine import PptxEngine
        return PptxEngine
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
