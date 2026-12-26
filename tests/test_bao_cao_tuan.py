from datetime import date, datetime
from pathlib import Path

import pytest
from docx import Document
from openpyxl import Workbook, load_workbook

from core_engines import bao_cao_tuan as bct
from core_engines.cau_hinh import doc_bo_cuc_tuan

BO_CUC = """
doan_word:
  - {khoa: a, muc: "1. Quy mô", doan: 6, bat_dau: "Quy mô", giu: "là: "}
phu_luc_03:
  - {loai: "vật liệu", ten: "vật liệu", hang_dau: 5, so_hang: 1, dong_phieu: 2}
  - {loai: "gói B", ten: "cọc gói B", hang_dau: 8, so_hang: 1, dong_phieu: 1}
"""


@pytest.mark.parametrize("nhap, ra", [
    (None, None), ("", None), (" ", None), (0, 0), (0.4, 0.4), (1, 1), (1.00005, 1.00005),
    ("40%", 0.4), ("12,5 %", 0.125), ("120%", 1.2), ("0,4", 0.4), ("1", 1),
])
def test_ty_le(nhap, ra):
    assert bct._ty_le(nhap) == (pytest.approx(ra) if ra is not None else None)


@pytest.mark.parametrize("nhap", [40, 2, 1.2, "40", "1,2", "gần xong", datetime(2026, 6, 1)])
def test_ty_le_khong_ro_thi_khong_doan(nhap):
    with pytest.raises((ValueError, TypeError)):
        bct._ty_le(nhap)


def test_so_bao_cao():
    assert bct.so_bao_cao_goi_y(date(2026, 6, 1), date(2000, 1, 1)) == "01.6"
    assert bct.so_bao_cao_goi_y(date(2026, 6, 22), date(2026, 6, 17)) == "02.6"
    with pytest.raises(ValueError, match="trước tuần đầu tiên"):
        bct.so_bao_cao_goi_y(date(2026, 6, 1), date(2026, 6, 22))


def test_bo_cuc_mac_dinh_va_rieng(tmp_path):
    mac_dinh = doc_bo_cuc_tuan(tmp_path / "mau.docx")
    assert len(mac_dinh["doan_word"]) == 18 and [n["hang_dau"] for n in mac_dinh["phu_luc_03"]] == [11, 14, 21]
    rieng = tmp_path / "bo_cuc_bao_cao_tuan.yaml"
    rieng.write_text(BO_CUC.split("phu_luc_03")[0], encoding="utf-8")   # chỉ khai một phần
    bc = doc_bo_cuc_tuan(tmp_path / "mau.docx")
    assert [d["khoa"] for d in bc["doan_word"]] == ["a"] and bc["phu_luc_03"] == mac_dinh["phu_luc_03"]
    rieng.write_text('doan_word: [{khoa: a, muc: "x", doan: "31", bat_dau: "y"}]', encoding="utf-8")
    with pytest.raises(ValueError, match="dòng 1: thiếu hoặc sai kiểu ở doan, giu"):
        doc_bo_cuc_tuan(tmp_path / "mau.docx")


@pytest.fixture
def ct(tmp_path, monkeypatch):
    """Công trình nhỏ với mẫu riêng: đủ để chạy trọn tuan phieu -> tuan lap."""
    monkeypatch.setenv("TVGS_DATA", str(tmp_path / "du-lieu"))
    goc = tmp_path / "ct"
    for con in ("01-dau-vao", "04-bao-cao", "00-thong-tin/mau/tien-do", "00-thong-tin/mau/bao-cao-dinh-ky"):
        (goc / con).mkdir(parents=True)
    (goc / "00-thong-tin/thong_tin_cong_trinh.yaml").write_text(
        "bao_cao:\n  dong_tien_do_phu_luc: [[10, 13]]\n", encoding="utf-8")
    mau = goc / "00-thong-tin/mau/bao-cao-dinh-ky"
    (mau / "bo_cuc_bao_cao_tuan.yaml").write_text(BO_CUC, encoding="utf-8")
    d = Document()
    b = d.add_table(rows=2, cols=2)
    b.cell(1, 0).text, b.cell(1, 1).text = "Số: 01.5/2026/ABC", "Hà Nội, ngày 01 tháng 5 năm 2026"
    for chu in ("", "", "", "", "Từ ngày 1 đến ngày 2", "Quy mô là: câu mẫu"):
        d.add_paragraph(chu)
    d.save(mau / "Báo cáo tuần.docx")

    wb = Workbook()
    wb.active.title = bct.PL01
    for ten in (bct.PL02, bct.PL03, bct.PL04, bct.PL05):
        wb.create_sheet(ten)
    for r, ky in ((10, 0.8), (11, 0.1), (12, 0.2), (13, None)):
        for cot, v in (("A", str(r)), ("B", f"Việc {r}"), ("F", ky), ("H", 46174), ("I", 46180)):   # 01–07/06/2026
            wb[bct.PL02][f"{cot}{r}"] = v
    wb.save(mau / "Phụ lục.xlsx")

    wb = Workbook()
    wb.active.title = "DANH MUC"
    wb.active.append(["STT", "Nội dung công việc", "Số BBNT", "Hạng mục/ Giai đoạn", "Vị trí thi công", "Ngày nghiệm thu"])
    wb.active.append([1, "Ép cọc", "12", "Nhà A", "Trục 1", datetime(2026, 6, 2)])
    wb.save(goc / "00-thong-tin/mau/tien-do/Danh Mục.xlsx")
    return goc


def _nhap(phieu: Path, o: dict):
    wb = load_workbook(phieu)
    for (sheet, dia_chi), v in o.items():
        wb[sheet][dia_chi] = v
    wb.save(phieu)


def test_lap_bao_cao_tron_quy_trinh(ct):
    phieu = bct.tao_phieu(ct, "01/06/2026")
    wb = load_workbook(phieu)
    assert [r[0].value for r in wb["Vat_lieu_TN"].iter_rows()] == ["Loại (vật liệu / gói B)", "vật liệu", "vật liệu", "gói B"]
    assert wb["Danh_gia"]["D2"].value == "câu mẫu"
    _nhap(phieu, {
        ("Tien_do", "H2"): 0.1, ("Tien_do", "H3"): 40, ("Tien_do", "G4"): 1.2, ("Tien_do", "H4"): "5%",
        ("Danh_gia", "C2"): "đạt",
        ("Vat_lieu_TN", "B2"): "Xi măng", ("Vat_lieu_TN", "B4"): "Cọc số 1",
        ("Vat_lieu_TN", "A5"): "loại lạ", ("Vat_lieu_TN", "B5"): "Dòng lạc",
    })
    word, phu_luc, ghi_chu = bct.lap_bao_cao(phieu)
    assert "Quy mô là: đạt" in [p.text for p in Document(word).paragraphs]
    ws = load_workbook(phu_luc)[bct.PL02]
    lay = lambda r: [ws[f"{c}{r}"].value for c in "EFG"]   # noqa: E731
    assert lay(10) == [0.8, 0.1, pytest.approx(0.9)]
    assert lay(11) == [0.1, None, None]        # 40: không đoán, không ghi lũy kế sai
    assert lay(12) == [None, 0.05, None]       # lũy kế trước 1.2: trước đây bị ghi thành 1,2%
    ws = load_workbook(phu_luc)[bct.PL03]
    assert (ws["B5"].value, ws["B8"].value) == ("Xi măng", "Cọc số 1")
    chu = ghi_chu.read_text(encoding="utf-8")
    assert "PL02 dòng 11: cột '% thực hiện KỲ NÀY' của phiếu đang là '40'" in chu
    assert "PL02 dòng 12: cột 'Lũy kế kỳ trước' của phiếu đang là '1.2'" in chu
    assert "PL02 dòng 13: có trong kế hoạch tuần nhưng chưa nhập" in chu
    assert "PL02 dòng 11: có trong" not in chu and "chưa nhập % thực hiện cho công việc nào" not in chu
    assert "'Dòng lạc' vì loại 'loại lạ'" in chu


def test_phieu_cu_dung_ten_loai_cu(ct):
    phieu = bct.tao_phieu(ct, "01/06/2026")
    _nhap(phieu, {("Vat_lieu_TN", "A1"): "Loại (vật liệu / XY-99)", ("Vat_lieu_TN", "A4"): "XY-99",
                  ("Vat_lieu_TN", "B4"): "Cọc số 1"})
    _, phu_luc, ghi_chu = bct.lap_bao_cao(phieu)
    assert load_workbook(phu_luc)[bct.PL03]["B8"].value == "Cọc số 1"
    assert "XY-99" not in ghi_chu.read_text(encoding="utf-8")


def test_lap_lai_khong_ghi_de_danh_sach_can_bo_sung(ct):
    phieu = bct.tao_phieu(ct, "01/06/2026")
    lan_1 = bct.lap_bao_cao(phieu)
    noi_dung = lan_1[-1].read_text(encoding="utf-8")
    _nhap(phieu, {("Danh_gia", "C2"): "đạt"})
    lan_2 = bct.lap_bao_cao(phieu)
    assert [t.name for t in (lan_1[-1], lan_2[-1])] == ["2026-06-01_can-bo-sung.md", "2026-06-01_can-bo-sung_v2.md"]
    assert lan_2[0].name == "2026-06-01_bao-cao-tuan_v2.docx"
    assert lan_1[-1].read_text(encoding="utf-8") == noi_dung


def test_dong_phieu_sau_khi_doc(ct, monkeypatch):
    phieu = bct.tao_phieu(ct, "01/06/2026")
    dong = []
    from openpyxl.workbook.workbook import Workbook as WB
    goc = WB.close
    monkeypatch.setattr(WB, "close", lambda self: (dong.append(1), goc(self)))
    bct._doc_phieu(phieu)
    assert dong == [1]
