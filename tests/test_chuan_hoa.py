import zipfile

import pytest
from docx import Document
from openpyxl import Workbook, load_workbook

from core_engines.chuan_hoa_bao_cao import chuan_hoa_thu_muc, xuat_html_phu_luc

CAU = "Đánh giá về khối lượng và tiến độ thực hiện: triển khai 12 công tác"
CAU_SACH = "Đánh giá về khối lượng và tiến độ thực hiện: triển khai các công tác nghiệm thu"
CAU_HINH = """
bao_cao:
  chuan_hoa:
    thay_so_hieu:
      - {tim: "/2025/CU/", thay: '/2026/MOI\\1/'}
    sua_hang_muc:
      - {tim: "nhà là việc", thay: "nhà làm việc"}
    bo_duoi_hang_muc: ["/Cọc 30x30"]
"""


def _docx(tep):
    d = Document()
    d.add_table(rows=1, cols=1).cell(0, 0).text = "Số: 01.6/2025/CU/BC"
    d.add_paragraph(CAU)
    d.save(tep)


def _xlsx(tep):
    wb = Workbook()
    ws = wb.active
    ws.title = "PL04_NTCV"
    ws.append([])
    for r, ngay in ((10, "01/06/2026"), (11, "03/06/2026")):
        for c, v in enumerate([r - 9, "Ép cọc", "Sân nhà là việc / Cọc 30x30 (Đợt 1)", "✓", ngay], start=1):
            ws.cell(r, c, v)
    wb.save(tep)


@pytest.fixture
def ct(tmp_path):
    (tmp_path / "00-thong-tin").mkdir()
    (tmp_path / "00-thong-tin" / "thong_tin_cong_trinh.yaml").write_text(CAU_HINH, encoding="utf-8")
    bc = tmp_path / "04-bao-cao"
    bc.mkdir()
    _docx(bc / "bc.docx")
    _xlsx(bc / "pl.xlsx")
    return tmp_path


def _noi_dung(thu_muc):
    return {p.name: p.read_bytes() for p in thu_muc.iterdir()}


def test_mac_dinh_xuat_ban_moi_va_chay_lai_khong_sinh_them(ct):
    bc = ct / "04-bao-cao"
    truoc = _noi_dung(bc)
    logs = chuan_hoa_thu_muc(bc)
    assert len(logs) == 2 and "bc.docx -> bc_v2.docx" in logs[0]
    assert {t: b for t, b in _noi_dung(bc).items() if t in truoc} == truoc
    assert {p.name for p in bc.iterdir()} == {"bc.docx", "bc_v2.docx", "pl.xlsx", "pl_v2.xlsx"}
    d = Document(bc / "bc_v2.docx")
    assert d.paragraphs[0].text == CAU_SACH
    assert d.tables[0].cell(0, 0).text == "Số: 01.6/2026/MOI\\1/BC"
    ws = load_workbook(bc / "pl_v2.xlsx")["PL04_NTCV"]
    assert [ws.cell(10, c).value for c in range(1, 6)] == [1, "Ép cọc", "Sân nhà làm việc", "✓", "01/06/2026 - 03/06/2026"]
    assert ws.cell(11, 2).value is None
    assert chuan_hoa_thu_muc(bc) == []
    assert len(list(bc.iterdir())) == 4


def test_ban_moi_nhat_con_loi_thi_ra_ban_ke_tiep(ct):
    bc = ct / "04-bao-cao"
    _docx(bc / "bc_v9.docx")
    _docx(bc / "bc_v10.docx")
    logs = chuan_hoa_thu_muc(bc)
    assert "bc_v10.docx -> bc_v11.docx" in logs[0]
    assert not (bc / "bc_v2.docx").exists()


def test_ban_v1_moi_hon_file_khong_hau_to(ct):
    """anh-bao-cao sinh _V1, _V2 (chữ hoa) từ phụ lục gốc."""
    bc = ct / "04-bao-cao"
    _xlsx(bc / "pl_V1.xlsx")
    assert "pl_V1.xlsx -> pl_v2.xlsx" in chuan_hoa_thu_muc(bc)[1]


def test_chi_kiem_tra_khong_ghi(ct):
    truoc = _noi_dung(ct / "04-bao-cao")
    assert len(chuan_hoa_thu_muc(ct, chi_kiem_tra=True, xuat_html=True)) == 2
    assert _noi_dung(ct / "04-bao-cao") == truoc


def test_ghi_de_sua_tai_cho(ct):
    bc = ct / "04-bao-cao"
    chuan_hoa_thu_muc(bc, ghi_de=True)
    assert {p.name for p in bc.iterdir()} == {"bc.docx", "pl.xlsx"}
    assert Document(bc / "bc.docx").paragraphs[0].text == CAU_SACH


def test_ghi_de_bi_chan_trong_dau_vao(ct):
    vao = ct / "01-dau-vao"
    vao.mkdir()
    _docx(vao / "goc.docx")
    truoc = _noi_dung(vao), _noi_dung(ct / "04-bao-cao")
    with pytest.raises(ValueError, match="01-dau-vao"):
        chuan_hoa_thu_muc(ct, ghi_de=True)
    assert (_noi_dung(vao), _noi_dung(ct / "04-bao-cao")) == truoc


def test_khong_co_cau_hinh_thi_chi_dung_quy_tac_chung(tmp_path):
    _docx(tmp_path / "bc.docx")
    chuan_hoa_thu_muc(tmp_path)
    d = Document(tmp_path / "bc_v2.docx")
    assert d.tables[0].cell(0, 0).text == "Số: 01.6/2025/CU/BC" and d.paragraphs[0].text == CAU_SACH


@pytest.mark.parametrize("sai", ['[{tim: "", thay: "x"}]', '[{tim: "a"}]', '"a"'])
def test_cau_hinh_sai_thi_bao_khong_sua(ct, sai):
    (ct / "00-thong-tin" / "thong_tin_cong_trinh.yaml").write_text(
        f"bao_cao:\n  chuan_hoa:\n    thay_so_hieu: {sai}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="thay_so_hieu"):
        chuan_hoa_thu_muc(ct)
    assert len(list((ct / "04-bao-cao").iterdir())) == 2


def test_html_lay_tu_ban_moi(ct):
    logs = chuan_hoa_thu_muc(ct / "04-bao-cao", xuat_html=True)
    assert any(x.startswith("[HTML] pl_v2.html") for x in logs)
    assert "Sân nhà làm việc" in (ct / "04-bao-cao" / "pl_v2.html").read_text(encoding="utf-8")


def test_anh_pl05_dung_o_khi_vm_khong_theo_thu_tu_anh(tmp_path):
    """vm trỏ vào metadata.xml, không trỏ thẳng vào danh sách ảnh: hai ô ở đây có thứ tự ngược nhau."""
    wb = Workbook()
    ws = wb.active
    ws.title = "PL05_Hình ảnh"
    ws["B8"], ws["D8"], ws["B9"], ws["D9"] = 0, 0, "chú thích MỘT", "chú thích HAI"
    wb.save(tmp_path / "goc.xlsx")
    rd = "http://schemas.microsoft.com/office/spreadsheetml/2017/richdata"
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    bk = '<bk><extLst><ext uri="x"><xlrd:rvb i="%d"/></ext></extLst></bk>'
    them = {
        "xl/metadata.xml": f'<metadata xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:xlrd="{rd}">'
                           f'<futureMetadata name="XLRICHVALUE" count="2">{bk % 1}{bk % 0}</futureMetadata><valueMetadata count="2">'
                           '<bk><rc t="1" v="0"/></bk><bk><rc t="1" v="1"/></bk></valueMetadata></metadata>',
        "xl/richData/rdrichvalue.xml": f'<rvData xmlns="{rd}"><rv s="0"><v>0</v></rv><rv s="0"><v>1</v></rv></rvData>',
        "xl/richData/richValueRel.xml": f'<richValueRels xmlns="{rd}/x" xmlns:r="{r}"><rel r:id="rId1"/><rel r:id="rId2"/></richValueRels>',
        "xl/richData/_rels/richValueRel.xml.rels":
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Target="../media/a.png"/><Relationship Id="rId2" Target="../media/b.png"/></Relationships>',
        "xl/media/a.png": "ANH-A", "xl/media/b.png": "ANH-B",
    }
    with zipfile.ZipFile(tmp_path / "goc.xlsx") as i, zipfile.ZipFile(tmp_path / "pl.xlsx", "w") as o:
        for n in i.namelist():
            b = i.read(n)
            if n == "xl/worksheets/sheet1.xml":
                b = b.replace(b'<c r="B8"', b'<c r="B8" vm="1"').replace(b'<c r="D8"', b'<c r="D8" vm="2"')
            o.writestr(n, b)
        for n, b in them.items():
            o.writestr(n, b)
    from core_engines.chuan_hoa_bao_cao import _extract_pl05_images
    ws = load_workbook(tmp_path / "pl.xlsx")["PL05_Hình ảnh"]
    assert [(a, c) for a, _, c in _extract_pl05_images(tmp_path / "pl.xlsx", ws)] == [
        (b"ANH-B", "chú thích MỘT"), (b"ANH-A", "chú thích HAI")]
    assert xuat_html_phu_luc(tmp_path / "pl.xlsx")[1] == 2


@pytest.mark.parametrize("cac_gc, ra", [
    (["BB 12 – 01/06/2026", "BB 15 – 03/06/2026"], "BB 12, BB 15 – 01/06/2026 - 03/06/2026"),
    (["BB 12, BB 15 – 01/06/2026 - 03/06/2026", "BB 15 – 05/06/2026"], "BB 12, BB 15 – 01/06/2026 - 05/06/2026"),
    (["01/06/2026", "03/06/2026"], "01/06/2026 - 03/06/2026"),
    (["NT ngày 01/06/2026", "01/06/2026"], "01/06/2026"),
    (["BB 12 – nghiệm thu lần 2", "BB 13"], "BB 12, BB 13 – nghiệm thu lần 2"),
    ([None, "BB 7"], "BB 7"),
    (["31/02/2026", "BB 1"], "BB 1 – 31/02/2026"),
    (["BB 12 – ghi chú riêng – 01/06/2026"], "BB 12 – ghi chú riêng – 01/06/2026"),
    ([None], ""),
])
def test_gop_ghi_chu_giu_so_bien_ban(cac_gc, ra):
    from core_engines.chuan_hoa_bao_cao import _gop_ghi_chu
    assert _gop_ghi_chu(cac_gc) == ra
