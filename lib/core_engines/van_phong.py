"""Chuyển đổi nhờ bộ Office cài trên máy: Word/Excel (Windows) hoặc LibreOffice.

- office_to_pdf: .docx/.doc/.xlsx/.xls/.pptx -> .pdf
- doi_dinh_dang_cu: .doc -> .docx, .xls -> .xlsx (để các engine đọc được)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

_WORD = {".docx", ".doc", ".rtf"}
_EXCEL = {".xlsx", ".xls", ".xlsm"}
_PPT = {".pptx", ".ppt"}


def tim_soffice() -> str | None:
    co_san = shutil.which("soffice")
    if co_san:
        return co_san
    ung_vien = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/bin/soffice",
    ]
    return next((p for p in ung_vien if os.path.exists(p)), None)


def _com(ten_ung_dung: str):
    """Mở ứng dụng Office qua COM, đã tắt macro. Trả về None nếu không mở được hoặc không tắt được macro.

    Mở được thì nơi gọi phải Quit() rồi CoUninitialize(): dùng chay_com() thay vì gọi thẳng.
    """
    if sys.platform != "win32":
        return None
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        return None
    pythoncom.CoInitialize()
    app = None
    try:
        app = win32com.client.DispatchEx(ten_ung_dung)
        app.AutomationSecurity = 3   # msoAutomationSecurityForceDisable: file mở ra không chạy được macro
    except Exception:
        if app is not None:
            _thoat(app)
            app = None
        pythoncom.CoUninitialize()
        return None
    try:
        app.Visible = False
    except Exception:
        pass
    return app


def _thoat(app: Any) -> None:
    try:
        app.Quit()
    except Exception:
        pass


def chay_com(ten_ung_dung: str, viec: Callable[[Any], Any]) -> Any:
    """Chạy viec(app) trong ứng dụng Office rồi luôn thoát ứng dụng và giải phóng COM."""
    app = _com(ten_ung_dung)
    if app is None:
        raise RuntimeError(f"Không mở được {ten_ung_dung.split('.')[0]}: cần Windows có cài Microsoft Office.")
    import pythoncom

    try:
        return viec(app)
    except Exception as exc:
        traceback.clear_frames(exc.__traceback__)   # nhả tài liệu còn giữ trong viec() trước CoUninitialize
        raise
    finally:
        _thoat(app)
        app = None
        pythoncom.CoUninitialize()


def co_word() -> bool:
    try:
        return chay_com("Word.Application", lambda app: True)
    except Exception:
        return False


def _word_luu(nguon: Path, dich: Path, dinh_dang: int) -> bool:
    def viec(word: Any) -> None:
        word.DisplayAlerts = 0
        doc = word.Documents.Open(str(nguon), ConfirmConversions=False, ReadOnly=True, AddToRecentFiles=False)
        try:
            doc.SaveAs2(str(dich), FileFormat=dinh_dang)
        finally:
            doc.Close(False)

    return _chuyen("Word.Application", viec, dich)


def _excel_luu(nguon: Path, dich: Path, pdf: bool) -> bool:
    def viec(excel: Any) -> None:
        excel.DisplayAlerts = False
        wb = excel.Workbooks.Open(str(nguon), UpdateLinks=0, ReadOnly=True)
        try:
            if pdf:
                wb.ExportAsFixedFormat(0, str(dich))
            else:
                wb.SaveAs(str(dich), FileFormat=51)
        finally:
            wb.Close(False)

    return _chuyen("Excel.Application", viec, dich)


def _ppt_pdf(nguon: Path, dich: Path) -> bool:
    def viec(ppt: Any) -> None:
        bai = ppt.Presentations.Open(str(nguon), ReadOnly=True, WithWindow=False)
        try:
            bai.SaveAs(str(dich), 32)
        finally:
            bai.Close()

    return _chuyen("PowerPoint.Application", viec, dich)


def _chuyen(ten_ung_dung: str, viec: Callable[[Any], None], dich: Path) -> bool:
    try:
        chay_com(ten_ung_dung, viec)
    except Exception:
        return False
    return dich.exists()


def _soffice_chuyen(nguon: Path, dich: Path, kieu: str) -> bool:
    soffice = tim_soffice()
    if not soffice:
        return False
    with tempfile.TemporaryDirectory() as tam:
        try:
            subprocess.run(
                [soffice, "--headless", "--convert-to", kieu, "--outdir", tam, str(nguon)],
                check=True, capture_output=True, timeout=180,
            )
        except Exception:
            return False
        ket_qua = Path(tam) / f"{nguon.stem}.{kieu.split(':')[0]}"
        if not ket_qua.exists():
            return False
        dich.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(ket_qua), str(dich))
    return True


def office_to_pdf(nguon: Path | str, dich: Path | str | None = None) -> Path | None:
    """Xuất file Office sang PDF giữ đúng trình bày. Trả về None nếu máy không có Office/LibreOffice."""
    nguon = Path(nguon).resolve()
    dich = Path(dich).resolve() if dich else nguon.with_suffix(".pdf")
    dich.parent.mkdir(parents=True, exist_ok=True)
    duoi = nguon.suffix.lower()
    ok = False
    if duoi in _WORD:
        ok = _word_luu(nguon, dich, 17)
    elif duoi in _EXCEL:
        ok = _excel_luu(nguon, dich, pdf=True)
    elif duoi in _PPT:
        ok = _ppt_pdf(nguon, dich)
    else:
        raise ValueError(f"Không xuất PDF được từ định dạng {duoi}")
    if not ok:
        ok = _soffice_chuyen(nguon, dich, "pdf")
    return dich if ok else None


def doi_dinh_dang_cu(nguon: Path | str, thu_muc_tam: Path | str) -> Path:
    """Chuyển .doc -> .docx hoặc .xls -> .xlsx vào thư mục tạm, trả về đường dẫn file mới."""
    nguon = Path(nguon).resolve()
    duoi = nguon.suffix.lower()
    moi = {".doc": ".docx", ".rtf": ".docx", ".xls": ".xlsx", ".ppt": ".pptx"}.get(duoi)
    if moi is None:
        raise ValueError(f"Không cần chuyển định dạng {duoi}")
    dich = Path(thu_muc_tam).resolve() / (nguon.stem + moi)
    dich.parent.mkdir(parents=True, exist_ok=True)
    ok = False
    if duoi in (".doc", ".rtf"):
        ok = _word_luu(nguon, dich, 16)
    elif duoi == ".xls":
        ok = _excel_luu(nguon, dich, pdf=False)
    if not ok:
        ok = _soffice_chuyen(nguon, dich, moi.lstrip("."))
    if not ok:
        raise RuntimeError(
            f"Không đọc được file đời cũ {nguon.name}: máy cần có Microsoft Office hoặc LibreOffice. "
            f"Cách khác: mở file và lưu lại thành {moi}."
        )
    return dich
