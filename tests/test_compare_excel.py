from openpyxl import Workbook

SCRIPT = "skills/xd-excel/scripts/compare_excel.py"


def _tep(duong_dan, gia_tri):
    wb = Workbook()
    wb.active["A1"] = gia_tri
    wb.save(duong_dan)
    return duong_dan


def test_thay_sai_lech_tren_so_tien_lon(nap_script, tmp_path):
    cu, moi = _tep(tmp_path / "cu.xlsx", 1234567890.5), _tep(tmp_path / "moi.xlsx", 1234569999.5)
    bao_cao = nap_script(SCRIPT).compare_workbooks(cu, moi, 200)
    assert "| 1234567890.5 | 1234569999.5 |" in bao_cao


def test_norm(nap_script):
    norm = nap_script(SCRIPT).norm
    assert norm(0.1 + 0.2) == norm(0.3) == "0.3"
    assert norm(5.0) == norm(5) == "5"
    assert norm(-0.0) == norm(0) == "0"
    assert norm(1.5e16) == "15000000000000000"
    assert norm(0.00001) == "0.00001"
