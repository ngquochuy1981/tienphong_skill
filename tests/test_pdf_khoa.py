import io

import pytest
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from core_engines import PdfEngine
from core_engines.exceptions import PasswordProtectedError


def _pdf(duong_dan, mat_khau_mo, thuat_toan):
    trang = io.BytesIO()
    c = Canvas(trang)
    c.drawString(72, 700, "Noi dung trang mot")
    c.save()
    w = PdfWriter(clone_from=PdfReader(trang))
    w.encrypt(mat_khau_mo, owner_password="chu-so-huu", algorithm=thuat_toan)
    w.write(duong_dan)
    return duong_dan


@pytest.mark.parametrize("thuat_toan", ["RC4-128", "AES-256"])
def test_chi_co_owner_password_thi_van_doc_duoc(tmp_path, thuat_toan):
    with PdfEngine(_pdf(tmp_path / "a.pdf", "", thuat_toan), dung_ocr=False) as e:
        assert "Noi dung trang mot" in e.extract_text()


@pytest.mark.parametrize("thuat_toan", ["RC4-128", "AES-256"])
def test_can_mat_khau_mo_thi_bao_loi(tmp_path, thuat_toan):
    with pytest.raises(PasswordProtectedError):
        PdfEngine(_pdf(tmp_path / "a.pdf", "mo", thuat_toan))
