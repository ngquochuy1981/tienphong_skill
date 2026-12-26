import json
import os
import sys

import pytest
from PIL import Image

from core_engines import __main__ as cli
from core_engines import ocr, xuat_ban
from core_engines import thu_vien_luat as tv
from core_engines.exceptions import TemplateError


def _cli(monkeypatch, *tham_so):
    monkeypatch.setattr(sys, "argv", ["core_engines", *map(str, tham_so)])
    try:
        cli.main()
    except SystemExit as e:
        return e.code
    return None


# ── PDF tự dựng ──

def _chu_pdf(tep):
    import pymupdf as fitz
    with fitz.open(str(tep)) as d:
        return " ".join("".join(p.get_text() for p in d).split())


def test_pdf_quoc_hieu_co_ky_tu_xml_va_trich_yeu(tmp_path):
    md = ("::: quoc-hieu\nco_quan_chu_quan: Tập đoàn R&D\nco_quan: Ban A <B> & C\nso: 01/BC<X>\n"
          "trich_yeu: báo cáo khối lượng < 50% & tiến độ\ndia_danh_ngay: Hà Nội & ngày 1\n:::\n\nNội dung\n")
    chu = _chu_pdf(xuat_ban._md_sang_pdf_reportlab(md, tmp_path / "a.pdf", tmp_path))
    for mong in ("TẬP ĐOÀN R&D", "BAN A <B> & C", "Số: 01/BC<X>", "V/v báo cáo khối lượng < 50% & tiến độ", "Hà Nội & ngày 1"):
        assert mong in chu


def test_pdf_anh_hong_anh_thieu_khong_lam_dung_lenh(tmp_path):
    (tmp_path / "hong.jpg").write_bytes(b"khong phai anh")
    chu = _chu_pdf(xuat_ban._md_sang_pdf_reportlab("![a](hong.jpg)\n\n![b](thieu&lt;b&gt;.jpg)\n\nCuối", tmp_path / "a.pdf", tmp_path))
    assert "[Lỗi ảnh: hong.jpg]" in chu and "[Thiếu ảnh: thieu&lt;b&gt;.jpg]" in chu and "Cuối" in chu


def test_tim_anh_giai_ma_url(tmp_path):
    for ten in ("Ảnh móng.jpg", "dat 50%25.jpg"):
        (tmp_path / ten).write_bytes(b"x")
    assert xuat_ban._tim_anh("%E1%BA%A2nh%20m%C3%B3ng.jpg", tmp_path).name == "Ảnh móng.jpg"
    assert xuat_ban._tim_anh("dat 50%25.jpg", tmp_path).name == "dat 50%25.jpg"
    assert xuat_ban._tim_anh("khong-co.jpg", tmp_path) is None


def test_mo_anh_dong_tep(tmp_path):
    Image.new("RGB", (4, 4)).save(tmp_path / "a.png")
    with pytest.MonkeyPatch.context() as mp:
        mo = []
        goc = Image.open
        mp.setattr(Image, "open", lambda *a: mo.append(goc(*a)) or mo[-1])
        assert ocr.mo_anh(tmp_path / "a.png").getpixel((0, 0)) == (0, 0, 0)
    assert mo[0].fp is None


# ── OCR ──

def test_san_sang_can_ca_vie_va_eng(monkeypatch):
    for co, ok in ((["vie"], False), (["eng"], False), (["vie", "eng", "osd"], True)):
        monkeypatch.setattr(ocr, "_chuan_bi", lambda co=co: type("PT", (), {"get_languages": staticmethod(lambda config: co)}))
        assert ocr.san_sang()[0] is ok
    monkeypatch.setattr(ocr, "_chuan_bi", lambda: type("PT", (), {"get_languages": staticmethod(lambda config: ["vie"])}))
    assert "eng.traineddata" in ocr.san_sang()[1]


def test_pdf_scan_chi_mo_fitz_mot_lan(tmp_path, monkeypatch):
    import pymupdf as fitz

    from core_engines import PdfEngine
    d = fitz.open()
    for _ in range(4):
        d.new_page()
    d.save(tmp_path / "scan.pdf")
    d.close()
    dem, goc = [], fitz.open
    monkeypatch.setattr(fitz, "open", lambda *a: dem.append(a) or goc(*a))
    monkeypatch.setattr(ocr, "ocr_anh", lambda anh, bang=False: f"chữ {anh.size[0] > 1000}" + "x" * 30)
    with PdfEngine(tmp_path / "scan.pdf") as eng:
        assert eng.extract_text().count("chữ True") == 4 and eng.so_trang_ocr == 4
        assert eng.ocr_vietnamese().count("chữ True") == 4
    assert len(dem) == 1 and eng._fitz is None


# ── Dòng lệnh ──

def test_render_json_dai_va_loi_engine(tmp_path, monkeypatch):
    from docx import Document
    d = Document()
    d.add_paragraph("{{ a }}")
    d.save(tmp_path / "mau.docx")
    ra = tmp_path / "ra.docx"
    assert _cli(monkeypatch, "render", tmp_path / "mau.docx", json.dumps({"a": "x" * 5000}), ra) is None
    assert Document(ra).paragraphs[0].text == "x" * 5000

    def loi(a):
        raise TemplateError("mẫu hỏng")
    monkeypatch.setattr(cli, "_lenh_render", loi)
    assert _cli(monkeypatch, "render", "a", "b", "c") == "[LỖI] mẫu hỏng"


# ── Thư viện luật ──

CSV = ("nhom,so_hieu,ten\n02-nghi-dinh,207/2026/NĐ-CP,NĐ hai trăm lẻ bảy\n02-nghi-dinh,7/2026/NĐ-CP,NĐ bảy\n"
       "03-thong-tu,7/2026/TT-BXD,TT bảy\n")


@pytest.fixture
def luat(tmp_path, monkeypatch):
    """Thư viện nhỏ; `doc` ghi lại những file gốc bị đọc (OCR) thật."""
    monkeypatch.setenv("TVGS_DATA", str(tmp_path))
    monkeypatch.setattr(tv, "khoi_tao", lambda: tv.goc_thu_vien())
    goc = tv.goc_thu_vien()
    (goc / "goc/02").mkdir(parents=True)
    (goc / "md").mkdir()
    (goc / "DANH_MUC.csv").write_text(CSV, encoding="utf-8")
    doc = []
    from core_engines import cong_trinh
    that = cong_trinh.doc_sang_md
    monkeypatch.setattr(cong_trinh, "doc_sang_md", lambda t: doc.append(t.name) or that(t))
    return goc, doc


def _them(goc, ten, chu, gio=1_000_000):
    t = goc / "goc/02" / ten
    t.write_text(chu, encoding="utf-8")
    os.utime(t, (gio, gio))
    return t


def _md(goc):
    return sorted(t.name for t in (goc / "md").iterdir())


def test_nap_khong_doc_lai_file_ten_khong_co_so_hieu(luat):
    goc, doc = luat
    _them(goc, "scan001.txt", "Nghị định số 207/2026/NĐ-CP\nĐiều 5. Quản lý")
    _them(goc, "scan002.txt", "Bản khác của 207/2026/NĐ-CP\nĐiều 5. Quản lý")
    _them(goc, "la.txt", "Không có số hiệu")
    assert tv.nap()["moi"] == 3
    ten = ["207-2026-ND-CP.md", "207-2026-ND-CP__SCAN002.md", "LA.md"]
    assert _md(goc) == ten
    noi_dung = {t: (goc / "md" / t).read_text(encoding="utf-8") for t in ten}
    dem = tv.nap()
    assert (dem["moi"], dem["bo_qua"], len(doc)) == (0, 3, 3)
    assert {t: (goc / "md" / t).read_text(encoding="utf-8") for t in _md(goc)} == noi_dung
    # file gốc đổi thì đọc lại đúng file đó, vào đúng bản cũ
    _them(goc, "scan002.txt", "207/2026/NĐ-CP bản mới", gio=9_999_999_999)
    assert tv.nap()["moi"] == 1 and doc[3:] == ["scan002.txt"] and _md(goc) == ten


def test_nap_them_danh_muc_thi_doi_ten_khong_doc_lai(luat):
    goc, doc = luat
    _them(goc, "la.txt", "Thông tư 9/2026/TT-BXD\nĐiều 1. X")
    tv.nap()
    assert _md(goc) == ["LA.md"]
    (goc / "DANH_MUC.csv").write_text(CSV + "03-thong-tu,9/2026/TT-BXD,TT chín\n", encoding="utf-8")
    assert tv.nap()["moi"] == 0 and len(doc) == 1
    assert _md(goc) == ["9-2026-TT-BXD.md"]
    assert tv.lay_dieu("9/2026/TT-BXD", "1")[0].so_hieu == "9/2026/TT-BXD"


def test_nap_file_moi_thay_file_da_xoa(luat):
    goc, doc = luat
    _them(goc, "207_2026_ND-CP scan.txt", "cũ")
    tv.nap()
    (goc / "goc/02/207_2026_ND-CP scan.txt").unlink()
    _them(goc, "207_2026_ND-CP dep.txt", "Điều 5. mới")
    tv.nap()
    assert _md(goc) == ["207-2026-ND-CP.md"]
    assert "mới" in (goc / "md/207-2026-ND-CP.md").read_text(encoding="utf-8")


def test_lay_dieu_khop_tron_so_hieu(luat):
    goc, _ = luat
    _them(goc, "207_2026_NĐ-CP.txt", "Điều 5. của 207")
    tv.nap()
    with pytest.raises(FileNotFoundError):
        tv.lay_dieu("7/2026/NĐ-CP", "5")      # trước đây trả về Điều 5 của 207/2026
    assert tv.lay_dieu("207/2026", "5")[0].so_hieu == "207/2026/NĐ-CP"
    _them(goc, "7_2026_NĐ-CP.txt", "Điều 5. NĐ")
    _them(goc, "7_2026_TT-BXD.txt", "Điều 5. TT")
    tv.nap()
    with pytest.raises(ValueError, match="khớp nhiều văn bản"):
        tv.lay_dieu("7/2026", "5")
    assert [k[1].so_hieu for k in tv.tim("điều 5", so_hieu="7/2026/TT-BXD")] == ["7/2026/TT-BXD"]


def test_tim_giu_tu_khoa_mot_chu_so(luat):
    goc, _ = luat
    _them(goc, "207_2026_NĐ-CP.txt", "Điều 4. A\nĐiều 5. B\nĐiều 15. C\nĐiều 50. D")
    tv.nap()
    assert [d.nhan for _, d, _ in tv.tim("Điều 5")] == ["Điều 5. B"]
