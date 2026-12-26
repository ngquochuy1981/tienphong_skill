import json
import os
import sys

import pytest
from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as XLImage
from PIL import Image

from core_engines import __main__ as cli
from core_engines import anh_hien_truong as aht


@pytest.fixture
def ct(tmp_path, monkeypatch):
    monkeypatch.setenv("TVGS_DATA", str(tmp_path / "du-lieu"))
    anh = tmp_path / "anh"
    anh.mkdir()
    for i in range(3):
        Image.new("RGB", (60, 40), (i * 40, 0, 0)).save(anh / f"a{i}.jpg")
    Image.new("RGB", (30, 30), "blue").save(tmp_path / "cu.png")
    wb = Workbook()
    wb.active.title = "PL02_KL-TĐ"
    ws = wb.create_sheet("PL05_Hình ảnh")
    ws.add_image(XLImage(str(tmp_path / "cu.png")), "A1")   # logo
    ws.add_image(XLImage(str(tmp_path / "cu.png")), "B8")   # ảnh kỳ trước
    ws["B9"] = "chú thích cũ"
    wb.save(tmp_path / "PhuLuc.xlsx")
    return tmp_path


def _chay(ct, *them):
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(sys, "argv", ["core_engines", "anh-bao-cao", str(ct / "anh"), str(ct / "PhuLuc.xlsx"), *them])
        cli.main()


def test_doc_gio_chup_goc(tmp_path, monkeypatch):
    monkeypatch.setenv("TVGS_DATA", str(tmp_path / "du-lieu"))
    (tmp_path / "anh").mkdir()
    im = Image.new("RGB", (40, 20))
    ex = im.getexif()
    ex.get_ifd(0x8769)[36867] = "2026:06:01 08:00:00"
    ex[306], ex[274] = "2026:07:01 09:00:00", 6
    im.save(tmp_path / "anh/a.jpg", exif=ex)
    (tmp_path / "anh/hong.jpg").write_bytes(b"khong phai anh")
    ds, _ = aht.quet_thu_muc_anh(tmp_path / "anh")
    assert (ds[0]["ngay_chup"], ds[0]["rong_px"], ds[0]["cao_px"]) == ("01/06/2026 08:00", 20, 40)
    assert ds[1]["rong_px"] == 0


def test_dan_anh_xoa_anh_ky_truoc_giu_logo(ct):
    ds, _ = aht.quet_thu_muc_anh(ct / "anh")
    ra = aht.dan_anh_vao_pl05(ct / "PhuLuc.xlsx", ds, ct / "ra.xlsx")
    ws = load_workbook(ra)["PL05_Hình ảnh"]
    assert sorted((i.anchor._from.row, i.anchor._from.col) for i in ws._images) == [(0, 0), (7, 1), (7, 2), (9, 1)]


def test_heic(ct):
    heif = pytest.importorskip("pillow_heif")
    heif.register_heif_opener()
    for t in (ct / "anh").iterdir():
        t.unlink()
    Image.new("RGB", (64, 48), "red").save(ct / "anh/a.heic")
    ds, _ = aht.quet_thu_muc_anh(ct / "anh")
    assert (ds[0]["rong_px"], ds[0]["cao_px"]) == (64, 48)
    ra = aht.dan_anh_vao_pl05(ct / "PhuLuc.xlsx", ds, ct / "ra.xlsx")
    assert len(load_workbook(ra)["PL05_Hình ảnh"]._images) == 2
    trang = aht.xuat_html_anh(ds, ct / "a.html").read_text(encoding="utf-8")
    assert "/xem-truoc/" in trang and ".heic" not in trang


def test_md5_luu_trong_chi_muc_va_tinh_lai_khi_anh_doi(ct, monkeypatch):
    dem = []
    goc = aht._md5_anh
    monkeypatch.setattr(aht, "_md5_anh", lambda p: (dem.append(p), goc(p))[1])
    _chay(ct)
    assert len(dem) == 3
    chi_muc = json.loads(next((ct / "du-lieu/cache").glob("chi_muc_anh_*.json")).read_text(encoding="utf-8"))
    assert all(a["md5"] for a in chi_muc["anh"])
    _chay(ct)
    assert len(dem) == 3                       # lần hai không đọc lại ảnh nào
    tep = ct / "anh/a1.jpg"
    Image.new("RGB", (80, 40), "white").save(tep)
    os.utime(tep, (1, 1))
    _chay(ct)
    assert [os.path.basename(p) for p in dem[3:]] == ["a1.jpg"]


def test_chi_html_khong_xoa_gi(ct):
    for i in range(1, 5):
        (ct / f"PhuLuc_V{i}.xlsx").write_bytes(b"x")
    _chay(ct, "--chi-html")
    assert sorted(p.name for p in ct.glob("PhuLuc_V*")) == [
        "PhuLuc_V1.xlsx", "PhuLuc_V2.xlsx", "PhuLuc_V3.xlsx", "PhuLuc_V4.xlsx", "PhuLuc_V5.html"]


def test_don_ban_cu_chi_dem_ban_co_excel(ct):
    for ten in ("V1.xlsx", "V2.xlsx", "V3.html", "V4.html"):
        (ct / f"PhuLuc_{ten}").write_bytes(b"x")
    _chay(ct)                                  # tạo V5: phải giữ V2 là bản Excel liền trước
    assert sorted(p.name for p in ct.glob("PhuLuc_V*")) == [
        "PhuLuc_V2.xlsx", "PhuLuc_V3.html", "PhuLuc_V4.html", "PhuLuc_V5.html", "PhuLuc_V5.xlsx"]
