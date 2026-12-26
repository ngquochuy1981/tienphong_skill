import zipfile

import pytest
from docx import Document
from openpyxl import Workbook, load_workbook

from core_engines import DocxEngine, ExcelEngine
from core_engines.exceptions import TemplateError


def _mau_word(duong_dan, *doan):
    d = Document()
    for x in doan:
        d.add_paragraph(x)
    d.save(duong_dan)
    return duong_dan


def test_word_du_lieu_co_ky_tu_xml(tmp_path):
    mau = _mau_word(tmp_path / "m.docx", "{{ ten }}", "{{ tien | format_vnd }}", "{{ ds[0].x }}")
    ra = DocxEngine().generate_from_template(
        mau, {"ten": "Công ty A & B <Đà> \"x\" 'y'", "tien": 1500000.0, "ds": [{"x": "a<b"}]}, tmp_path / "r.docx")
    assert [p.text for p in Document(ra).paragraphs] == ["Công ty A & B <Đà> \"x\" 'y'", "1.500.000 VNĐ", "a<b"]


def test_word_van_chen_duoc_richtext_va_anh(tmp_path):
    from docx.shared import Mm
    from docxtpl import DocxTemplate, InlineImage, RichText
    from PIL import Image

    Image.new("RGB", (20, 20), "red").save(tmp_path / "a.png")
    mau = _mau_word(tmp_path / "m.docx", "{{r dam }}", "{{ xuong }}")
    ra = DocxEngine().generate_from_template(
        mau, {"dam": RichText("đậm & rõ", bold=True), "xuong": "dòng 1\ndòng 2"}, tmp_path / "r.docx")
    doan = Document(ra).paragraphs
    assert any(r.text == "đậm & rõ" and r.bold for p in doan for r in p.runs)
    assert "dòng 1\ndòng 2" in [p.text for p in doan]
    # ảnh phải gắn với đúng đối tượng mẫu của docxtpl nên thử trực tiếp với cùng môi trường
    from jinja2.sandbox import SandboxedEnvironment
    tpl = DocxTemplate(str(_mau_word(tmp_path / "m2.docx", "{{ anh }}")))
    tpl.render({"anh": InlineImage(tpl, str(tmp_path / "a.png"), width=Mm(10))}, jinja_env=SandboxedEnvironment(autoescape=True))
    tpl.save(tmp_path / "r2.docx")
    assert len(Document(tmp_path / "r2.docx").inline_shapes) == 1


def test_word_mau_doc_hai_bi_chan(tmp_path):
    mau = _mau_word(tmp_path / "m.docx", "{{ ''.__class__.__mro__[1].__subclasses__() }}")
    with pytest.raises(TemplateError):
        DocxEngine().generate_from_template(mau, {}, tmp_path / "r.docx")


def test_excel_none_khong_thanh_chu_none(tmp_path):
    wb = Workbook()
    wb.active["A1"], wb.active["A2"], wb.active["A3"] = "Người ký: {{ten}}", "{{ten}}", "Số {{so}}"
    wb.save(tmp_path / "m.xlsx")
    ra = ExcelEngine().generate_from_template(tmp_path / "m.xlsx", {"ten": None, "so": 0}, tmp_path / "r.xlsx")
    ws = load_workbook(ra).active
    assert [ws[f"A{i}"].value for i in (1, 2, 3)] == ["Người ký: {{ten}}", "{{ten}}", "Số 0"]


@pytest.mark.parametrize("duoi_ra, con_macro", [(".xlsm", True), (".xlsx", False)])
def test_excel_giu_macro(tmp_path, duoi_ra, con_macro):
    wb = Workbook()
    wb.active["A1"] = "{{ten}}"
    wb.save(tmp_path / "goc.xlsx")
    with zipfile.ZipFile(tmp_path / "goc.xlsx") as i, zipfile.ZipFile(tmp_path / "m.xlsm", "w") as o:
        for n in i.namelist():
            b = i.read(n)
            if n == "[Content_Types].xml":
                b = b.replace(b"spreadsheetml.sheet.main+xml", b"ms-excel.sheet.macroEnabled.main+xml").replace(
                    b"application/vnd.openxmlformats-officedocument.ms-excel", b"application/vnd.ms-excel")
            o.writestr(n, b)
        o.writestr("xl/vbaProject.bin", b"macro")
    ra = ExcelEngine().generate_from_template(tmp_path / "m.xlsm", {"ten": "x"}, tmp_path / f"r{duoi_ra}")
    with zipfile.ZipFile(ra) as z:
        assert ("xl/vbaProject.bin" in z.namelist()) is con_macro
