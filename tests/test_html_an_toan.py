import json
import re

import pytest

from core_engines import anh_hien_truong, anh_html
from core_engines.anh_html import _json_for_script

DOC_HAI = "</script><script>alert(1)</script><img src=x onerror=\"alert(2)\">' & \u2028\u2029"


@pytest.fixture
def trang(tmp_path, monkeypatch):
    monkeypatch.setenv("TVGS_DATA", str(tmp_path / "du-lieu"))
    kho = anh_hien_truong._tep_kho_chu_thich()
    kho.parent.mkdir(parents=True, exist_ok=True)
    kho.write_text(json.dumps({"chu_thich": [{"noi_dung": DOC_HAI, "nguon": "ngoai_pl02", "thu_muc_mau": [DOC_HAI]}]}), encoding="utf-8")
    anh = [{"duong_dan": str(tmp_path / "a.jpg"), "ten_file": DOC_HAI, "thu_muc_con": DOC_HAI, "chu_thich": DOC_HAI,
            "rong_px": 1, "cao_px": 1}]
    (kho.parent / "chi_muc_anh_x.json").write_text(json.dumps({"thu_muc_goc": DOC_HAI, "anh": anh}), encoding="utf-8")
    viec = [{"stt": "1", "ten": DOC_HAI, "la_hang_muc": False, "ky_nay": 1, "luy_ke": 1}]
    return {
        "anh": anh_hien_truong.xuat_html_anh(anh, tmp_path / "1.html", ds_cong_viec=viec),
        "duyet": anh_hien_truong.xuat_html_duyet_nhan(anh, viec, tmp_path / "2.html"),
        "kho": anh_hien_truong.xuat_html_kho_chu_thich(tmp_path / "3.html"),
    }


def test_json_for_script_giu_nguyen_du_lieu():
    chuoi = _json_for_script({"a": DOC_HAI})
    assert not set("<>&\u2028\u2029") & set(chuoi)
    assert json.loads(chuoi) == {"a": DOC_HAI}


@pytest.mark.parametrize("ten, so_script", [("anh", 0), ("duyet", 1), ("kho", 1)])
def test_du_lieu_khong_chen_duoc_the(trang, ten, so_script):
    noi_dung = trang[ten].read_text(encoding="utf-8")
    assert noi_dung.count("<script>") == noi_dung.count("</script>") == so_script
    assert "<img src=x" not in noi_dung
    assert noi_dung.rstrip().endswith("</html>") and noi_dung.count("</html>") == 1


def test_khong_con_thoat_nhay_kep_thieu_trong_js():
    """innerHTML phải dùng escHtml(); chỉ thay dấu nháy kép là chưa đủ."""
    nguon = (anh_html.__file__ and open(anh_html.__file__, encoding="utf-8").read())
    assert "replace(/\"/g, '&quot;')" not in nguon
    for truong in ("thu_muc_con", "ten_file", "chu_thich", "noi_dung", "thu_muc_goc"):
        assert not re.search(rf">\$\{{\{{[\w.]+\.{truong}\}}\}}<", nguon), truong
