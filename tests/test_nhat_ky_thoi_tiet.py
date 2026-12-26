import re
import zipfile
from datetime import date, datetime

import pytest
from docx import Document
from docx.oxml.ns import qn
from openpyxl import Workbook, load_workbook

from core_engines import thoi_tiet
from core_engines.nhat_ky import doc_nhat_ky, tim_file_nhat_ky, xuat_nhat_ky

TIEU_DE = ["Trang", "Lịch", "Sáng", "NĐ sáng", "Chiều", "NĐ chiều", "Tối", "NĐ tối", "Công việc thực hiện"]
TT = {"sang": "Nắng", "nd_sang": "24–29°C", "chieu": "Mưa nhỏ", "nd_chieu": "25–30°C", "toi": "Ít mây", "nd_toi": "23°C"}


@pytest.fixture
def cong_trinh(tmp_path):
    """Nhật ký 3 ngày: ngày thật, ngày là công thức đã có kết quả (như Excel lưu), ngày dạng chữ."""
    vao = tmp_path / "ct" / "01-dau-vao"
    vao.mkdir(parents=True)
    wb = Workbook()
    ws = wb.active
    ws.append(TIEU_DE)
    ws.append([1, datetime(2026, 6, 1), None, None, "Kỹ sư ghi", None, None, None, "Ép cọc"])
    ws.append([2, "=B2+1", None, None, None, None, None, None, "Đào đất"])
    ws.append([3, "03/06/2026", None, None, None, None, None, None, "Đổ bê tông"])
    ws["B3"].number_format = "dd/mm/yyyy"
    tep = vao / "Nhật ký TVGS.xlsx"
    wb.save(tmp_path / "goc.xlsx")
    with zipfile.ZipFile(tmp_path / "goc.xlsx") as i, zipfile.ZipFile(tep, "w") as o:
        for n in i.namelist():
            b = i.read(n)
            if n == "xl/worksheets/sheet1.xml":
                b, so = re.subn(rb"<f>B2\+1</f><v\s*/>|<f>B2\+1</f><v></v>", b"<f>B2+1</f><v>46175</v>", b)
                assert so == 1
            o.writestr(n, b)
    return tmp_path / "ct"


def _ngay(tep, thieu=None):
    return [d["ngay"] for d in doc_nhat_ky(tep, date(2026, 6, 1), date(2026, 6, 30), thieu)]


def test_doc_ngay_cong_thuc_va_ngay_dang_chu(cong_trinh):
    thieu = []
    assert _ngay(tim_file_nhat_ky(cong_trinh), thieu) == [date(2026, 6, i) for i in (1, 2, 3)]
    assert thieu == []


def test_dong_khong_doc_duoc_ngay_thi_bao(cong_trinh):
    tep = tim_file_nhat_ky(cong_trinh)
    wb = load_workbook(tep)   # lưu bằng openpyxl: công thức mất kết quả đã tính
    wb.active["B4"] = "hôm qua"
    wb.save(tep)
    thieu = []
    assert _ngay(tep, thieu) == [date(2026, 6, 1)]
    assert len(thieu) == 2 and "dòng 3" in thieu[0] and "dòng 4" in thieu[1] and "hôm qua" in thieu[1]


def test_dien_thoi_tiet_giu_du_lieu_va_sao_luu(cong_trinh):
    tep = tim_file_nhat_ky(cong_trinh)
    truoc = tep.read_bytes()
    kq = thoi_tiet.dien_excel_nhat_ky(tep, {date(2026, 6, i): TT for i in (1, 2, 3)})
    assert kq == (3, 17)
    ws = load_workbook(tep).active
    assert [c.value for c in ws[2]][2:8] == ["Nắng", "24–29°C", "Kỹ sư ghi", "25–30°C", "Ít mây", "23°C"]
    assert [c.value for c in ws[4]][2:4] == ["Nắng", "24–29°C"]
    assert ws["B3"].value == "=B2+1"
    assert load_workbook(tep, data_only=True).active["B3"].value == datetime(2026, 6, 2)   # kết quả công thức còn nguyên
    ban_sao = list((cong_trinh / "sao-luu").iterdir())
    assert [b.read_bytes() for b in ban_sao] == [truoc]
    assert tim_file_nhat_ky(cong_trinh) == tep            # bản sao không làm lệnh khác lẫn file
    assert [p.name for p in tep.parent.iterdir()] == [tep.name]


def test_khong_co_gi_de_dien_thi_khong_dung_vao_file(cong_trinh):
    tep = tim_file_nhat_ky(cong_trinh)
    truoc = tep.read_bytes()
    assert thoi_tiet.dien_excel_nhat_ky(tep, {date(2027, 1, 1): TT}) == (0, 0)
    assert tep.read_bytes() == truoc and not (cong_trinh / "sao-luu").exists()


def test_ghi_de_chi_khi_yeu_cau(cong_trinh):
    tep = tim_file_nhat_ky(cong_trinh)
    thoi_tiet.dien_excel_nhat_ky(tep, {date(2026, 6, 1): TT}, ghi_de=True)
    assert load_workbook(tep).active["E2"].value == "Mưa nhỏ"


def test_o_cong_thuc_chua_co_ket_qua_khong_bi_coi_la_trong(cong_trinh):
    tep = tim_file_nhat_ky(cong_trinh)
    wb = load_workbook(tep)
    wb.active["C2"] = '=IF(1,"Nắng")'
    wb.save(tep)
    thoi_tiet.dien_excel_nhat_ky(tep, {date(2026, 6, 1): TT})
    ws = load_workbook(tep).active
    assert ws["C2"].value == '=IF(1,"Nắng")' and ws["D2"].value == "24–29°C"


def test_file_dang_mo_thi_giu_nguyen_va_bao_dung_ten(cong_trinh, monkeypatch):
    tep = tim_file_nhat_ky(cong_trinh)
    truoc = tep.read_bytes()

    def khoa(a, b):
        raise PermissionError(13, "đang mở", str(a))

    monkeypatch.setattr(thoi_tiet.os, "replace", khoa)
    with pytest.raises(PermissionError) as loi:
        thoi_tiet.dien_excel_nhat_ky(tep, {date(2026, 6, 1): TT})
    assert loi.value.filename == str(tep)
    assert tep.read_bytes() == truoc and [p.name for p in tep.parent.iterdir()] == [tep.name]


def _mau_mot_bang(duong_dan):
    d = Document()
    b = d.add_table(rows=16, cols=6)
    for hang in b.rows:
        for o in hang.cells:
            o.paragraphs[0].add_run("Nhãn: ")
            o.add_paragraph().add_run("nội dung")
    for h, cot in ((14, 0), (14, 2)):
        for _ in range(3):
            r = b.rows[h].cells[cot].paragraphs[0].add_run()
            r._r.append(r._r.makeelement(qn("w:sym"), {}))
    d.save(duong_dan)


def test_mau_chi_co_mot_bang_khong_nhan_ban_sectpr(cong_trinh):
    mau = cong_trinh / "00-thong-tin" / "mau" / "nhat-ky"
    mau.mkdir(parents=True)
    _mau_mot_bang(mau / "Nhật ký.docx")
    ra = xuat_nhat_ky(tim_file_nhat_ky(cong_trinh), date(2026, 6, 1), date(2026, 6, 3),
                      cong_trinh / "04-bao-cao" / "nk.docx", [])
    than = Document(ra).element.body
    assert [c.tag.split("}")[1] for c in than] == ["tbl", "p"] * 3 + ["sectPr"]
