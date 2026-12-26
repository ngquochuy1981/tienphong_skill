"""BaseDocumentEngine – abstract interface thống nhất cho mọi định dạng tài liệu."""

from __future__ import annotations

import logging
import math
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from .exceptions import ExtractionError
from .models import DocumentMetadata, ExtractionResult, TableData

logger = logging.getLogger(__name__)


_TIEN_TE = re.compile(r"vnđ|vnd|đồng|đ|₫|usd|\$|€", re.IGNORECASE)
_MOI_DON_VI = re.compile(r"/\s*[^\W\d_]\w*\.?\s*$")   # "150.000 đ/m3" -> bỏ "/m3"


def doc_so(chuoi: str | None) -> float | None:
    """Đọc số ghi kiểu Việt Nam (15.000.000,5) hoặc quốc tế (15,000,000.5).

    Ô trống hoặc không có chữ số -> None; có chữ số nhưng không đọc được -> ValueError.
    Chỉ có một dấu và đúng 3 chữ số phía sau ("150.000", "12,500") thì hiểu là hàng nghìn.
    """
    goc = (chuoi or "").strip()
    if not re.search(r"\d", goc):
        return None
    loi = ValueError(f"không đọc được số: {goc!r}")
    if re.fullmatch(r"[+-]?\d+(\.\d+)?[eE][+-]?\d+", goc):
        return float(goc)
    s = re.sub(r"\s+", "", _TIEN_TE.sub("", _MOI_DON_VI.sub("", goc))).rstrip(".,")
    am = s.startswith("-")
    s = s[1:] if s[:1] in ("-", "+") else s
    if not re.fullmatch(r"[\d.,]+", s):
        raise loi
    thap_phan = ""
    if "." in s and "," in s:
        nghin, thap_phan = (".", ",") if s.rfind(",") > s.rfind(".") else (",", ".")
    else:
        nghin = "," if "," in s else "."
        dau, _, sau = s.partition(nghin)
        la_nghin = s.count(nghin) > 1 or (len(sau) == 3 and 1 <= len(dau) <= 3 and dau != "0")
        if nghin in s and not la_nghin:
            nghin, thap_phan = "", nghin
    nguyen, _, le = s.partition(thap_phan) if thap_phan else (s, "", "")
    if nghin and nghin in nguyen:
        if not re.fullmatch(rf"\d{{1,3}}(?:{re.escape(nghin)}\d{{3}})+", nguyen):
            raise loi
        nguyen = nguyen.replace(nghin, "")
    if not re.fullmatch(r"\d*", nguyen) or not re.fullmatch(r"\d*", le):
        raise loi
    so = float(f"{nguyen or '0'}.{le or '0'}")
    return -so if am else so


def format_vnd(value: Any) -> str:
    """Format số tiền sang chuẩn VNĐ (VD: 15000000 -> '15.000.000 VNĐ')."""
    try:
        num = doc_so(value) if isinstance(value, str) else float(value)
        if num is None or isinstance(value, bool) or not math.isfinite(num):
            return str(value)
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
