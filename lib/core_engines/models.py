"""Shared data models for all document engines in Antigravity framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class TableData:
    """A single extracted table with preserved row/column structure."""

    headers: list[str]
    rows: list[list[Any]]
    sheet_name: str | None = None    # Excel: tên worksheet
    page_number: int | None = None   # PDF: số trang nguồn
    table_index: int = 0             # Vị trí thứ tự trong tài liệu


@dataclass
class DocumentMetadata:
    """Metadata cấp tài liệu: tác giả, tiêu đề, ngày tháng, số trang."""

    title: str | None = None
    author: str | None = None
    created_at: datetime | None = None
    modified_at: datetime | None = None
    page_count: int | None = None
    sheet_names: list[str] = field(default_factory=list)  # Excel only
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionResult:
    """Toàn bộ kết quả trích xuất từ một lần gọi engine.extract()."""

    text: str
    tables: list[TableData]
    metadata: DocumentMetadata
    markdown: str
