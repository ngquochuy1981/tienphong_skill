"""ImageEngine – đưa ảnh (văn bản scan, ảnh hiện trường, bảng số liệu chụp) về Markdown.

Markdown đầu ra gồm: thông tin ảnh (ngày chụp, kích thước), liên kết tới ảnh gốc để
AI mở xem trực tiếp, và phần chữ nhận dạng bằng OCR tiếng Việt (nếu máy đã cài OCR).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .. import ocr
from ..base import BaseDocumentEngine
from ..exceptions import CorruptedFileError, TemplateError
from ..models import DocumentMetadata, TableData

_EXIF_NGAY_CHUP = 36867
_EXIF_NGAY = 306
_EXIF_MAY = 272


class ImageEngine(BaseDocumentEngine):
    def __init__(self, file_path: Path | str | None = None, dung_ocr: bool = True, bang: bool = False) -> None:
        super().__init__(file_path)
        self.dung_ocr = dung_ocr
        self.bang = bang
        self._anh: Any = None
        self._chu: str | None = None
        self.ghi_chu_ocr = ""
        if self.file_path is not None:
            self._ensure_open()

    def _ensure_open(self) -> None:
        self._require_file()
        if self._anh is None:
            try:
                self._anh = ocr.mo_anh(self.file_path)
            except RuntimeError:
                raise
            except Exception as exc:
                raise CorruptedFileError(f"Không mở được ảnh: {self.file_path} — {exc}") from exc

    def close(self) -> None:
        if self._anh is not None:
            self._anh.close()
            self._anh = None

    def extract_text(self) -> str:
        self._ensure_open()
        if self._chu is None:
            self._chu = ""
            if self.dung_ocr:
                try:
                    self._chu = ocr.ocr_anh(self._anh, bang=self.bang)
                except RuntimeError as exc:
                    self.ghi_chu_ocr = str(exc)
        return self._chu

    def extract_tables(self) -> list[TableData]:
        return []

    def extract_metadata(self) -> DocumentMetadata:
        self._ensure_open()
        exif = {}
        try:
            exif = dict(self._anh.getexif() or {})
            exif.update(self._anh.getexif().get_ifd(0x8769) or {})
        except Exception:
            pass
        ngay_chup = None
        chuoi = exif.get(_EXIF_NGAY_CHUP) or exif.get(_EXIF_NGAY)
        if chuoi:
            try:
                ngay_chup = datetime.strptime(str(chuoi).strip(), "%Y:%m:%d %H:%M:%S")
            except ValueError:
                pass
        return DocumentMetadata(
            title=self.file_path.name,
            created_at=ngay_chup,
            modified_at=datetime.fromtimestamp(self.file_path.stat().st_mtime),
            extra={
                "rong_px": self._anh.size[0],
                "cao_px": self._anh.size[1],
                "may_chup": str(exif.get(_EXIF_MAY) or "") or None,
            },
        )

    def to_markdown(self) -> str:
        meta = self.extract_metadata()
        chu = self.extract_text()
        duong_dan = self.file_path.resolve().as_posix()
        dong = [
            f"# Ảnh: {self.file_path.name}",
            "",
            f"- Tệp gốc: `{duong_dan}`",
            f"- Kích thước: {meta.extra['rong_px']} x {meta.extra['cao_px']} px",
        ]
        if meta.created_at:
            dong.append(f"- Thời điểm chụp (EXIF): {meta.created_at:%d/%m/%Y %H:%M}")
        else:
            dong.append("- Thời điểm chụp: không có trong ảnh (ảnh qua Zalo/scan thường mất thông tin này)")
        dong += ["", f"![{self.file_path.stem}]({duong_dan})", "", "## Chữ nhận dạng trong ảnh (OCR)", ""]
        if chu:
            dong.append(chu)
        elif self.ghi_chu_ocr:
            dong.append(f"_(Chưa OCR được: {self.ghi_chu_ocr})_")
        elif not self.dung_ocr:
            dong.append("_(Đã tắt OCR.)_")
        else:
            dong.append("_(Không thấy chữ – nhiều khả năng là ảnh hiện trường.)_")
        dong += [
            "",
            "> Lưu ý cho AI: OCR hay sai dấu, số liệu, chữ viết tay và bảng kẻ ô. "
            "Hãy mở ảnh gốc ở đường dẫn trên để xem trực tiếp trước khi dùng số liệu hoặc mô tả hiện trường.",
        ]
        return "\n".join(dong)

    def generate_from_template(self, template_path: Path | str, data: dict[str, Any], output_path: Path | str) -> Path:
        raise TemplateError("Ảnh không có template. Chèn ảnh vào báo cáo bằng cú pháp ![chú thích](đường_dẫn) trong Markdown.")
