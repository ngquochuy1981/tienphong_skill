import json
import sys
from datetime import date, datetime

import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook

THU_MUC = "lib/core_engines/Skill_EXCEL/scripts/"


def _ghi(tep, cac_dong, gop=()):
    wb = Workbook()
    for d in cac_dong:
        wb.active.append(d)
    for v in gop:
        wb.active.merge_cells(v)
    wb.save(tep)
    return str(tep)


def _chay(mod, monkeypatch, *tham_so):
    monkeypatch.setattr(sys, "argv", ["x", *map(str, tham_so)])
    try:
        mod.main()
    except SystemExit as e:
        return e.code or 0
    return 0


# ── compare_excel ──

@pytest.fixture
def so_sanh(nap_script, tmp_path):
    mod = nap_script(THU_MUC + "compare_excel.py")

    def chay(a, b, cot=("ma", "kl")):
        fa, fb = _ghi(tmp_path / "a.xlsx", [cot, *a]), _ghi(tmp_path / "b.xlsx", [cot, *b])
        mod.compare_files(fa, fb, cot[0], str(tmp_path / "ra.xlsx"))
        dong = list(load_workbook(tmp_path / "ra.xlsx").active.iter_rows(min_row=2, values_only=True))
        return [d for d in dong if len(d) == len(cot) + 2]   # khớp hoàn toàn thì file ra không có _source, _ly_do
    return chay


def test_so_sanh_theo_khoa_khong_phu_thuoc_thu_tu(so_sanh):
    assert so_sanh([["A", 1], ["B", 2]], [["B", 2], ["A", 1]]) == []
    assert so_sanh([["A", 1], ["B", 2], ["C", 3]], [["C", 3], ["B", 5], ["D", 9]]) == [
        ("A", 1, "File_A", "Chỉ có ở File_A"),
        ("B", 2, "File_A", "Khác ở cột: kl"), ("B", 5, "File_B", "Khác ở cột: kl"),
        ("D", 9, "File_B", "Chỉ có ở File_B")]


def test_so_sanh_thay_dong_lap_trong_mot_file(so_sanh):
    # drop_duplicates(keep=False) cũ xóa cả hai dòng lặp nên báo "khớp"
    assert so_sanh([["A", 1], ["B", 7], ["B", 7]], [["A", 1]]) == [("B", 7, "File_A", "Chỉ có ở File_A")] * 2
    assert so_sanh([["A", 1], ["A", 1]], [["A", 1]]) == [("A", 1, "File_A", "Khóa lặp: A có 2 dòng, B có 1 dòng")]


def test_so_sanh_o_trong_va_kieu_khoa(so_sanh):
    assert so_sanh([[1, None], ["x", 2]], [["1", None], ["x", 2.0]]) == [
        (1, None, "File_A", "Khác ở cột: ma"), ("1", None, "File_B", "Khác ở cột: ma")]
    assert so_sanh([["x ", 2]], [["x", 2.0]]) == []


def test_so_sanh_khong_ghi_de_file_goc(nap_script, tmp_path):
    a = _ghi(tmp_path / "a.xlsx", [["ma"], ["A"]])
    with pytest.raises(SystemExit):
        nap_script(THU_MUC + "compare_excel.py").compare_files(a, a, "ma", a)


# ── read_data ──

def test_doc_chi_dien_o_gop_that(nap_script, tmp_path):
    tep = _ghi(tmp_path / "a.xlsx", [
        ["nhóm", "ngày", "kl", "mã"],
        ["I", datetime(2026, 6, 1), 2024, "007"], [None, datetime(2026, 6, 2), None, "008"],
        [None, None, "Không", None], ["tổng", "03/06/2026", "5", "009"],
    ], gop=["A2:A3"])
    df = nap_script(THU_MUC + "read_data.py").read_sheet(tep, 0)
    assert df["nhóm"].tolist() == ["I", "I", None, "tổng"]
    # trước đây: ngày bị đảo thành 06/01, số 2024 thành ngày, ô trống lấy giá trị dòng trên
    assert df["ngày"].tolist() == [date(2026, 6, 1), date(2026, 6, 2), None, date(2026, 6, 3)]
    assert df["kl"].tolist() == [2024, None, "Không", 5]
    assert df["mã"].tolist() == ["007", "008", None, "009"]


def test_loc_coi_la_chu_thuong(nap_script, tmp_path, monkeypatch):
    tep = _ghi(tmp_path / "a.xlsx", [["ten"], ["Ống D110 (PVC)"], ["Ống D110 PVC"], [None]])
    ra = tmp_path / "ra.json"
    assert _chay(nap_script(THU_MUC + "read_data.py"), monkeypatch, "--input", tep, "--output", ra,
                 "--filter-col", "ten", "--filter-val", "(PVC)") == 0
    assert json.loads(ra.read_text(encoding="utf-8")) == [{"ten": "Ống D110 (PVC)"}]


# ── write_format ──

def test_ghi_khong_dung_file_tam_chung(nap_script, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "_tmp_ws.xlsx").write_bytes(b"cua nguoi khac")
    (tmp_path / "d.json").write_text(json.dumps([{"a": 1, "b": None}, {"a": 2, "b": "x"}]), encoding="utf-8")
    nap_script(THU_MUC + "write_format.py").json_to_excel("d.json", "ra.xlsx")
    assert list(load_workbook("ra.xlsx").active.values) == [("a", "b"), (1, None), (2, "x")]
    assert (tmp_path / "_tmp_ws.xlsx").read_bytes() == b"cua nguoi khac"


# ── recalc ──

@pytest.fixture
def recalc(nap_script, monkeypatch):
    mod = nap_script(THU_MUC + "recalc.py")
    monkeypatch.setattr(mod, "_find_soffice", lambda: "soffice-gia")

    def chay_gia(cmd, **kw):   # "LibreOffice": file kết quả có thêm chữ ở ô A9
        wb = load_workbook(cmd[-1])
        wb.active["A9"] = "đã tính"
        wb.save(cmd[cmd.index("--outdir") + 1] + "/" + cmd[-1].replace("\\", "/").rsplit("/", 1)[1])
    monkeypatch.setattr(mod.subprocess, "run", chay_gia)
    return mod


def test_recalc_mac_dinh_ghi_ban_moi(recalc, tmp_path, monkeypatch):
    tep = tmp_path / "a.xlsx"
    _ghi(tep, [[1]])
    goc = tep.read_bytes()
    assert _chay(recalc, monkeypatch, "--input", tep) == 0
    assert _chay(recalc, monkeypatch, "--input", tep) == 0
    assert tep.read_bytes() == goc
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.xlsx", "a_recalc.xlsx", "a_recalc_v2.xlsx"]
    assert _chay(recalc, monkeypatch, "--input", tep, "--ghi-de") == 0
    assert load_workbook(tep).active["A9"].value == "đã tính"


def test_recalc_khong_dung_vao_ho_so_goc(recalc, tmp_path, monkeypatch):
    vao, lam = tmp_path / "ct/01-dau-vao", tmp_path / "lam"
    vao.mkdir(parents=True)
    lam.mkdir()
    tep = vao / "a.xlsx"
    _ghi(tep, [[1]])
    goc = tep.read_bytes()
    assert _chay(recalc, monkeypatch, "--input", tep, "--in-place") == 1
    monkeypatch.chdir(vao)
    assert _chay(recalc, monkeypatch, "--input", tep) == 1
    monkeypatch.chdir(lam)
    assert _chay(recalc, monkeypatch, "--input", tep) == 0
    assert [p.name for p in vao.iterdir()] == ["a.xlsx"] and tep.read_bytes() == goc
    assert (lam / "a_recalc.xlsx").exists()


def test_recalc_quet_du_loai_loi(recalc, tmp_path):
    loi = ["#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NULL!", "#NUM!", "#CALC!", "#SPILL!"]
    assert recalc.scan_formula_errors(_ghi(tmp_path / "a.xlsx", [loi, ["bình thường", 1]])) == len(loi)


def test_so_sanh_co_cot_rieng(nap_script):
    f = nap_script(THU_MUC + "compare_excel.py").tim_sai_lech
    assert f(pd.DataFrame({"ma": ["A"], "x": [1]}), pd.DataFrame({"ma": ["A"], "y": [2]}), "ma") == []
