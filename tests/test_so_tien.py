import sys

import pytest

from core_engines import format_vnd
from core_engines.base import doc_so

PAY = "skills/xd-ra-soat-thanh-toan/scripts/check_pay_app.py"
RATES = "skills/xd-soat-loi-du-toan/scripts/check_rates.py"

DOC_DUOC = [
    ("150.000", 150000), ("150,000", 150000), ("12,5", 12.5), ("12.5", 12.5),
    ("15.000.000", 15e6), ("15,000,000", 15e6), ("15.000.000,5", 15000000.5), ("15,000,000.5", 15000000.5),
    ("1.234,56", 1234.56), ("1,234.56", 1234.56), ("1234.567", 1234.567), ("0.125", 0.125), ("0,125", 0.125),
    ("-1.500.000", -1.5e6), ("1 800 000", 1.8e6), ("680000", 680000), ("42000.0", 42000), ("1.5E+09", 1.5e9),
    ("150.000 đ", 150000), ("15.000.000 VNĐ", 15e6), ("150.000 đ/m3", 150000), ("$42,000", 42000), ("15.000 đ.", 15000),
    ("", None), ("-", None), ("không", None), (None, None),
]
KHONG_DOC_DUOC = ["1.23.456", "12.34,5.6", "1,2,3", "1-2", "1800 m2", "1.000,000,5"]


@pytest.fixture(params=["base", PAY, RATES])
def ham_doc_so(request, nap_script):
    """Script trong skills chạy độc lập nên mang bản sao của doc_so: cả ba phải cho cùng kết quả."""
    return doc_so if request.param == "base" else nap_script(request.param).doc_so


@pytest.mark.parametrize("chuoi, mong", DOC_DUOC)
def test_doc_so(ham_doc_so, chuoi, mong):
    assert ham_doc_so(chuoi) == mong


@pytest.mark.parametrize("chuoi", KHONG_DOC_DUOC)
def test_doc_so_bao_loi_thay_vi_doan(ham_doc_so, chuoi):
    with pytest.raises(ValueError):
        ham_doc_so(chuoi)


@pytest.mark.parametrize("gia_tri, mong", [
    (15000000, "15.000.000 VNĐ"), (15000000.0, "15.000.000 VNĐ"), (-2500.0, "-2.500 VNĐ"), (0, "0 VNĐ"),
    ("15000000", "15.000.000 VNĐ"), ("15000000.0", "15.000.000 VNĐ"),
    ("15.000.000,4", "15.000.000 VNĐ"), ("15,000,000.4", "15.000.000 VNĐ"),
    ("150.000", "150.000 VNĐ"), ("15.000.000 VNĐ", "15.000.000 VNĐ"),
    ("Theo hợp đồng số 5", "Theo hợp đồng số 5"), ("", ""), (None, "None"), (True, "True"), (float("nan"), "nan"),
])
def test_format_vnd(gia_tri, mong):
    assert format_vnd(gia_tri) == mong


def _chay(mod, monkeypatch, capsys, *tham_so):
    monkeypatch.setattr(sys, "argv", ["x", *map(str, tham_so)])
    assert mod.main() == 0
    return capsys.readouterr().out


def test_check_rates_so_viet_nam(nap_script, monkeypatch, capsys, tmp_path):
    tep = tmp_path / "a.csv"
    tep.write_text('code,description,quantity,unit,rate,total\n'
                   '01,Bê tông móng,"12,5",m3,2.400.000,30.000.000\n', encoding="utf-8")
    ra = _chay(nap_script(RATES), monkeypatch, capsys, tep)
    assert "tổng thành tiền: 30,000,000.00" in ra
    assert "Không phát hiện lỗi cơ học" in ra


def test_check_rates_khoi_luong_mo_ho_thi_bao_khong_doan(nap_script, monkeypatch, capsys, tmp_path):
    tep = tmp_path / "a.csv"
    tep.write_text('code,description,quantity,unit,rate,total\n'
                   '01,Bê tông móng,12.500,m3,2.400.000,30.000.000\n'
                   '02,Xây tường gạch,"1,250",m2,100.000,\n'
                   '03,Lát nền gạch,1.2.3,m2,100.000,\n', encoding="utf-8")
    ra = _chay(nap_script(RATES), monkeypatch, capsys, tep)
    assert "khối lượng '12.500' không rõ" in ra and "chưa kiểm tra KL × ĐG" in ra
    assert "KL × ĐG =" not in ra
    assert "tổng thành tiền: 30,000,000.00" in ra
    assert ra.count("DÒNG CHƯA CỘNG VÀO TỔNG") == 2


def test_check_pay_app_so_viet_nam(nap_script, monkeypatch, capsys, tmp_path):
    tep = tmp_path / "a.csv"
    tep.write_text("item,description,scheduled_value,previous,this_period,stored,previous_certified,claimed_to_date\n"
                   "1,Móng,15.000.000,150.000,1.000.000,0,150.000,1.150.000\n"
                   "2,Thân,1.2.3,0,0,0,,\n", encoding="utf-8")
    ra = _chay(nap_script(PAY), monkeypatch, capsys, tep, "--retention", 5, "--claimed-total", "1.092.500")
    assert "Khối lượng hoàn thành           1,150,000.00" in ra
    assert "Phát hiện 1 điểm" in ra and "CHƯA CỘNG VÀO TỔNG" in ra


@pytest.mark.parametrize("script, mau, them", [
    (RATES, "skills/xd-soat-loi-du-toan/templates/du-toan.csv", []),
    (PAY, "skills/xd-ra-soat-thanh-toan/templates/bang-thanh-toan.csv", ["--retention", "5"]),
])
def test_file_mau_van_chay(nap_script, goc, monkeypatch, capsys, script, mau, them):
    assert "không đọc được" not in _chay(nap_script(script), monkeypatch, capsys, goc / mau, *them)
