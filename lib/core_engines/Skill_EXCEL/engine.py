"""ExcelEngine – Engine đọc/tạo file Excel (.xlsx).

Thư viện cần cài:
    pip install openpyxl pandas

Tính năng:
    - extract_text()         : Toàn bộ text theo sheet (dạng TSV)
    - extract_tables()       : Mỗi sheet → 1 TableData với headers + rows
    - extract_metadata()     : Author, title, sheet names, created/modified
    - generate_from_template(): Điền {{placeholder}} vào .xlsx template có sẵn
                                 Bảo toàn: macro, conditional formatting, formula,
                                 named ranges, styles, borders, merged cells.
"""

from __future__ import annotations

import logging
import re
from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from ..base import BaseDocumentEngine
from ..exceptions import (
    CorruptedFileError,
    ExtractionError,
    PasswordProtectedError,
    TemplateError,
)
from ..models import DocumentMetadata, TableData

logger = logging.getLogger(__name__)

try:
    from openpyxl import load_workbook
except ImportError as exc:
    raise ImportError(
        "Thiếu thư viện Excel. Chạy: pip install openpyxl pandas"
    ) from exc

_PLACEHOLDER_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")

# Marker đặt trong cell Excel để chỉ vị trí chèn bảng dữ liệu động
_TABLE_MARKER = "__TABLE_START__"


class ExcelEngine(BaseDocumentEngine):
    """Engine cho file .xlsx – đọc và tạo báo cáo Excel chuyên nghiệp.

    Lưu ý về data_only:
        - data_only=True  (mặc định): đọc giá trị đã tính toán (không thấy formula).
        - data_only=False            : đọc công thức gốc (dùng khi cần edit formula).
    """

    def __init__(self, file_path: Path | str | None = None, data_only: bool = True) -> None:
        super().__init__(file_path)
        self._data_only = data_only
        self._wb: Any = None
        if self.file_path is not None:
            try:
                self._wb = load_workbook(str(self.file_path), data_only=data_only)
            except Exception as exc:
                msg = str(exc).lower()
                if "password" in msg or "encrypt" in msg:
                    raise PasswordProtectedError(
                        f"File được bảo vệ bằng mật khẩu: {self.file_path}"
                    ) from exc
                raise CorruptedFileError(
                    f"Không mở được XLSX: {self.file_path} — {exc}"
                ) from exc

    def _ensure_wb(self) -> Any:
        self._require_file()
        return self._wb

    def close(self) -> None:
        if self._wb is not None:
            try:
                self._wb.close()
            except Exception:
                pass

    # ── Extract ─────────────────────────────────────────────────────────

    def extract_text(self) -> str:
        """Trích xuất toàn bộ text theo từng sheet, ngăn cách bằng tab.

        Returns:
            Chuỗi text với tiêu đề sheet dạng '## Sheet Name'.
        """
        wb = self._ensure_wb()
        lines: list[str] = []
        try:
            for ws in wb.worksheets:
                lines.append(f"## {ws.title}")
                for row in ws.iter_rows(values_only=True):
                    row_text = "\t".join(str(v) if v is not None else "" for v in row)
                    if row_text.strip():
                        lines.append(row_text)
                lines.append("")
            return "\n".join(lines)
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất text: {exc}") from exc

    def extract_tables(self) -> list[TableData]:
        """Trích xuất từng sheet thành 1 TableData.

        Row đầu tiên có giá trị = headers. Bỏ qua các row toàn None.

        Returns:
            List[TableData] – mỗi phần tử tương ứng 1 worksheet.
        """
        wb = self._ensure_wb()
        results: list[TableData] = []
        try:
            for idx, ws in enumerate(wb.worksheets):
                non_empty_rows = [
                    list(row)
                    for row in ws.iter_rows(values_only=True)
                    if any(v is not None and str(v).strip() != "" for v in row)
                ]
                if not non_empty_rows:
                    continue
                headers = [str(v) if v is not None else "" for v in non_empty_rows[0]]
                rows = non_empty_rows[1:]
                results.append(TableData(
                    headers=headers,
                    rows=rows,
                    sheet_name=ws.title,
                    table_index=idx,
                ))
            return results
        except Exception as exc:
            raise ExtractionError(f"Lỗi trích xuất bảng: {exc}") from exc

    def to_markdown(self) -> str:
        """Mỗi sheet một bảng; bỏ hàng/cột trống, sheet ẩn; ngày ghi dạng dd/mm/yyyy."""
        wb = self._ensure_wb()
        phan: list[str] = []
        for ws in wb.worksheets:
            if ws.sheet_state != "visible":
                phan.append(f"## {ws.title}\n\n_(Sheet ẩn – không đưa vào.)_")
                continue
            hang = []
            for r, row in enumerate(ws.iter_rows(values_only=True), 1):
                o = [self._o_md(v) for v in row]
                while o and not o[-1]:
                    o.pop()
                if o:
                    hang.append((r, o))
            if not hang:
                continue
            so_cot = max(len(o) for _, o in hang)
            cot = [i for i in range(so_cot) if any(i < len(o) and o[i] for _, o in hang)]
            from openpyxl.utils import get_column_letter

            dong = [f"## {ws.title}", "",
                    "| Dòng | " + " | ".join(get_column_letter(i + 1) for i in cot) + " |",
                    "|" + "---|" * (len(cot) + 1)]
            dong += [f"| {r} | " + " | ".join(o[i] if i < len(o) else "" for i in cot) + " |" for r, o in hang]
            phan.append("\n".join(dong))
        return "\n\n".join(phan)

    @staticmethod
    def _o_md(v: Any) -> str:
        if v is None:
            return ""
        if isinstance(v, datetime):
            return v.strftime("%d/%m/%Y")
        return str(v).strip().replace("|", "/").replace("\r", "").replace("\n", "<br>")

    def extract_metadata(self) -> DocumentMetadata:
        """Trích xuất metadata workbook.

        Returns:
            DocumentMetadata với author, title, sheet_names, created/modified.
        """
        wb = self._ensure_wb()
        try:
            props = wb.properties
            return DocumentMetadata(
                title=props.title or None,
                author=props.creator or None,
                created_at=props.created,
                modified_at=props.modified,
                sheet_names=[ws.title for ws in wb.worksheets],
                extra={
                    "description": props.description,
                    "subject": props.subject,
                    "keywords": props.keywords,
                    "last_modified_by": props.lastModifiedBy,
                    "category": props.category,
                },
            )
        except Exception as exc:
            logger.warning("Không đọc được metadata: %s", exc)
            return DocumentMetadata(
                sheet_names=[ws.title for ws in wb.worksheets]
            )

    # ── Generate ─────────────────────────────────────────────────────────

    def generate_from_template(
        self,
        template_path: Path | str,
        data: dict[str, Any],
        output_path: Path | str,
    ) -> Path:
        """Điền dữ liệu vào .xlsx template, bảo toàn toàn bộ định dạng.

        Cơ chế:
            1. Mở template với data_only=False để giữ nguyên formula.
            2. Quét toàn bộ cell, thay thế {{key}} bằng data[key].
            3. Nếu cell chứa __TABLE_START__, chèn các dòng từ
               data["table_rows"] vào bên dưới, sao chép style của dòng mẫu.
            4. Lưu ra output_path mà không đụng đến named ranges, macro, styles.
        """
        template_path = Path(template_path)
        output_path = Path(output_path)

        if not template_path.exists():
            raise TemplateError(f"Không tìm thấy template: {template_path}")

        try:
            # chỉ giữ macro khi file ra cũng là .xlsm: macro nằm trong .xlsx thì Excel không mở được
            co_macro = template_path.suffix.lower() == output_path.suffix.lower() == ".xlsm"
            wb = load_workbook(str(template_path), data_only=False, keep_vba=co_macro)
        except Exception as exc:
            raise TemplateError(f"Không mở được template: {exc}") from exc

        try:
            for ws in wb.worksheets:
                self._fill_placeholders(ws, data)
                self._insert_table_rows(ws, data)

            output_path.parent.mkdir(parents=True, exist_ok=True)
            wb.save(str(output_path))
            logger.info("Đã tạo XLSX: %s", output_path)
            return output_path
        except TemplateError:
            raise
        except Exception as exc:
            raise TemplateError(
                f"Render template thất bại ({template_path.name}): {exc}"
            ) from exc
        finally:
            if wb.vba_archive is not None:
                wb.vba_archive.close()
            wb.close()

    # ── Private helpers ───────────────────────────────────────────────────

    def _fill_placeholders(self, ws: Any, data: dict[str, Any]) -> None:
        """Thay thế {{key}} bằng data[key] trong tất cả cell của worksheet."""
        for row in ws.iter_rows():
            for cell in row:
                if not isinstance(cell.value, str):
                    continue
                original = cell.value
                sole = _PLACEHOLDER_RE.fullmatch(original.strip())
                if sole:
                    key = sole.group(1)
                    if key in data and data[key] is not None:
                        cell.value = data[key]
                    continue
                # thiếu dữ liệu (không có khóa hoặc None) thì để nguyên {{key}} cho thấy chỗ thiếu
                new_val = _PLACEHOLDER_RE.sub(
                    lambda m: m.group(0) if data.get(m.group(1)) is None else str(data[m.group(1)]),
                    original,
                )
                if new_val != original:
                    cell.value = new_val

    def _insert_table_rows(self, ws: Any, data: dict[str, Any]) -> None:
        """Chèn dữ liệu bảng vào vị trí marker __TABLE_START__ và sao chép style."""
        table_rows: list[list[Any]] = data.get("table_rows", [])
        if not table_rows:
            return

        marker_cell = None
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and _TABLE_MARKER in cell.value:
                    marker_cell = cell
                    break
            if marker_cell:
                break

        if not marker_cell:
            return

        marker_row = marker_cell.row
        start_col = marker_cell.column
        max_cols = max(len(r) for r in table_rows)

        # Lưu lại style của dòng chứa marker để áp dụng cho các dòng dữ liệu
        style_template = []
        for c_offset in range(max_cols):
            src_cell = ws.cell(row=marker_row, column=start_col + c_offset)
            style_template.append({
                "font": copy(src_cell.font) if src_cell.has_style else None,
                "border": copy(src_cell.border) if src_cell.has_style else None,
                "fill": copy(src_cell.fill) if src_cell.has_style else None,
                "number_format": src_cell.number_format,
                "alignment": copy(src_cell.alignment) if src_cell.has_style else None,
            })

        marker_cell.value = None
        if len(table_rows) > 1:
            ws.insert_rows(marker_row + 1, amount=len(table_rows) - 1)

        for r_offset, row_data in enumerate(table_rows):
            target_row = marker_row + r_offset
            for c_offset, value in enumerate(row_data):
                dst_cell = ws.cell(row=target_row, column=start_col + c_offset, value=value)
                st = style_template[c_offset]
                if st["font"]:
                    dst_cell.font = copy(st["font"])
                if st["border"]:
                    dst_cell.border = copy(st["border"])
                if st["fill"]:
                    dst_cell.fill = copy(st["fill"])
                if st["alignment"]:
                    dst_cell.alignment = copy(st["alignment"])
                if st["number_format"]:
                    dst_cell.number_format = st["number_format"]
