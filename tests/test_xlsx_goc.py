import re
import zipfile

import pytest
from lxml import etree
from openpyxl import Workbook, load_workbook

from core_engines.xlsx_goc import TepXlsx


def _sua_xml(tep, ten, ham):
    with zipfile.ZipFile(tep) as z:
        noi_dung = {n: z.read(n) for n in z.namelist()}
    noi_dung[ten] = ham(noi_dung[ten])
    with zipfile.ZipFile(tep, "w") as z:
        for n, b in noi_dung.items():
            if b is not None:
                z.writestr(n, b)


@pytest.fixture
def tep(tmp_path):
    wb = Workbook()
    a = wb.active
    a.title = "Bảng A"
    for r in range(1, 6):
        a[f"A{r}"], a[f"B{r}"] = r, r * 10
    a["B6"], a["C6"], a["D6"] = "=SUM(B1:B3)", "=B5+$B$2", "=B3*2"
    a["E6"] = '=IF(B5>1,"B5",Khac!B5)'
    k = wb.create_sheet("Khac")
    k["B5"], k["A1"], k["A2"], k["A3"] = 7, "='Bảng A'!B5", "=B5", "=SUM('Bảng A'!$B$1:$B$5)"
    wb.save(tmp_path / "a.xlsx")
    return tmp_path / "a.xlsx"


def test_chen_hang_sua_cong_thuc_moi_sheet(tep, tmp_path):
    with TepXlsx(tep) as x:
        x.chen_hang("Bảng A", 3, 2)
        x.luu(tmp_path / "b.xlsx")
    wb = load_workbook(tmp_path / "b.xlsx")
    a, k = wb["Bảng A"], wb["Khac"]
    assert a["B4"].value is None and [a[f"B{r}"].value for r in (3, 6, 7)] == [30, 40, 50]
    assert a["B8"].value == "=SUM(B1:B5)"          # bảng kết thúc ở hàng mẫu: ôm cả hàng mới
    assert a["C8"].value == "=B7+$B$2"
    assert a["D8"].value == "=B3*2"
    assert a["E8"].value == '=IF(B7>1,"B5",Khac!B5)'   # chuỗi và sheet khác giữ nguyên
    assert (k["A1"].value, k["A2"].value, k["A3"].value) == ("='Bảng A'!B7", "=B5", "=SUM('Bảng A'!$B$1:$B$7)")


def test_chen_hang_giua_cong_thuc_dung_chung(tep, tmp_path):
    """Ô con của công thức dùng chung không có chữ: chèn hàng ở giữa vẫn phải ra đúng công thức."""
    def chung(xml):
        goc = etree.fromstring(xml)
        ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        for hang in goc.iter(ns + "row"):
            r = int(hang.get("r"))
            if r <= 5:
                c = etree.SubElement(hang, ns + "c", r=f"C{r}")
                f = etree.SubElement(c, ns + "f", t="shared", si="0")
                if r == 1:
                    f.set("ref", "C1:C5")
                    f.text = "B1+$A$5"
                etree.SubElement(c, ns + "v").text = "0"
        return etree.tostring(goc)

    _sua_xml(tep, "xl/worksheets/sheet1.xml", chung)
    with TepXlsx(tep) as x:
        x.chen_hang("Bảng A", 3, 2)
        x.luu(tmp_path / "b.xlsx")
    ws = load_workbook(tmp_path / "b.xlsx")["Bảng A"]
    assert [ws[f"C{r}"].value for r in (1, 2, 3, 6, 7)] == ["=B1+$A$7", "=B2+$A$7", "=B3+$A$7", "=B6+$A$7", "=B7+$A$7"]
    assert ws["C4"].value is None


def test_hang_chen_khong_mang_theo_anh_cua_hang_mau(tep, tmp_path):
    _sua_xml(tep, "xl/worksheets/sheet1.xml", lambda b: b.replace(b'<c r="B3"', b'<c r="B3" vm="1" cm="1"'))
    with TepXlsx(tep) as x:
        x.chen_hang("Bảng A", 3, 1)
        x.luu(tmp_path / "b.xlsx")
    with zipfile.ZipFile(tmp_path / "b.xlsx") as z:
        xml = z.read("xl/worksheets/sheet1.xml").decode()
    assert 'vm="1"' in re.search(r'<c r="B3"[^>]*>', xml).group()
    assert "vm=" not in re.search(r'<c r="B4"[^>]*>', xml).group()


def test_ghi_bool(tep, tmp_path):
    with TepXlsx(tep) as x:
        x.ghi("Bảng A", "A1", True)
        x.ghi("Bảng A", "A2", False)
        x.luu(tmp_path / "b.xlsx")
    ws = load_workbook(tmp_path / "b.xlsx")["Bảng A"]
    assert ws["A1"].value is True and ws["A2"].value is False


def test_file_khong_co_shared_strings(tmp_path):
    wb = Workbook()
    wb.active["A1"] = 5
    wb.save(tmp_path / "a.xlsx")
    with zipfile.ZipFile(tmp_path / "a.xlsx") as z:
        assert "xl/sharedStrings.xml" not in z.namelist()
    with TepXlsx(tmp_path / "a.xlsx") as x:
        assert x._chuoi_chung() == []
        assert x.doc("Sheet", "A1") == 5


def test_dong_file(tep):
    with TepXlsx(tep) as x:
        pass
    assert x._zip.fp is None


def test_khong_mo_thuc_the_ngoai(tep, tmp_path):
    (tmp_path / "bi-mat.txt").write_text("BI-MAT", encoding="utf-8")
    dtd = f'<!DOCTYPE sst [<!ENTITY x SYSTEM "{(tmp_path / "bi-mat.txt").as_uri()}">]>'.encode()
    ns = b'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(tep, "a") as z:
        z.writestr("xl/sharedStrings.xml", dtd + b"<sst " + ns + b"><si><t>&x;</t></si></sst>")
    with TepXlsx(tep) as x:
        assert "BI-MAT" not in "".join(x._chuoi_chung())


def test_ghi_vao_o_goc_cua_cong_thuc_dung_chung(tep, tmp_path):
    """Ghi đè ô gốc thì các ô dùng chung công thức với nó vẫn phải còn công thức."""
    _sua_xml(tep, "xl/worksheets/sheet1.xml", lambda b: re.sub(
        rb'<c r="A(\d)"[^>]*><v>\d</v></c>',
        lambda m: b'<c r="A%s"><f t="shared" si="0"%s</f><v>1</v></c>' % (
            m[1], b' ref="A1:A5">B1*2' if m[1] == b"1" else b">"), b))
    with TepXlsx(tep) as x:
        x.ghi("Bảng A", "A1", "chữ")
        x.luu(tmp_path / "b.xlsx")
    ws = load_workbook(tmp_path / "b.xlsx")["Bảng A"]
    assert [ws[f"A{r}"].value for r in (1, 2, 5)] == ["chữ", "=B2*2", "=B5*2"]
