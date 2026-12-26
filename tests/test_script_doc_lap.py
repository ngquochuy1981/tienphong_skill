"""Script chạy riêng (ngoài `python -m core_engines`): console Windows, đóng file, giữ nội dung ô."""

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

import pandas as pd
import pytest
from openpyxl import Workbook, load_workbook
from PIL import Image

from conftest import GOC
from core_engines import ImageEngine, xuat_ban
from core_engines.anh_hien_truong import _chuan_hoa_text
from core_engines.so_sanh_excel import chuan_gia_tri, so_sanh_theo_khoa

CAC_SCRIPT = sorted(p.relative_to(GOC).as_posix() for g in ("lib", "skills") for p in (GOC / g).glob("**/scripts/*.py"))
XD_EXCEL = "skills/xd-excel/scripts/"
LIB_EXCEL = "lib/core_engines/Skill_EXCEL/scripts/"


def _chay(script, *tham_so, cwd=None):
    """Chạy như trên console Windows tiếng Anh: bảng mã cp1252, không bật UTF-8."""
    env = {**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": "cp1252", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, str(GOC / script), *map(str, tham_so)], capture_output=True, env=env, cwd=cwd, timeout=60)


@pytest.mark.parametrize("script", CAC_SCRIPT)
def test_in_tieng_viet_tren_console_cp1252(script):
    r = _chay(script, "--help")
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    r.stdout.decode("utf-8")
    assert b"UnicodeEncodeError" not in _chay(script).stderr   # thiếu tham số: báo cách dùng ra stderr


# ── hai compare_excel dùng chung một lõi ──

def test_hai_ban_compare_excel_chay_doc_lap_tu_thu_muc_khac(tmp_path):
    for ten, v in (("a", 1234567890.5), ("b", 1234569999.5)):
        wb = Workbook()
        wb.active.append(["ma", "tien"])
        wb.active.append(["X", v])
        wb.save(tmp_path / f"{ten}.xlsx")
    r = _chay(XD_EXCEL + "compare_excel.py", "a.xlsx", "b.xlsx", "-o", "ra.md", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "| 1 | `Sheet` | `B2` | 1234567890.5 | 1234569999.5 |" in (tmp_path / "ra.md").read_text(encoding="utf-8")
    r = _chay(LIB_EXCEL + "compare_excel.py", "--file1", "a.xlsx", "--file2", "b.xlsx", "--key", "ma", "--output", "ra.xlsx", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert [d[-1] for d in load_workbook(tmp_path / "ra.xlsx").active.values] == ["_ly_do"] + ["Khác ở cột: tien"] * 2


def test_loi_so_sanh():
    assert [chuan_gia_tri(v) for v in (None, float("nan"), pd.NaT, " a ", 5.0, 0.1 + 0.2, True)] == ["", "", "", "a", "5", "0.3", "True"]
    assert chuan_gia_tri(dt.datetime(2026, 6, 1)) == chuan_gia_tri(dt.date(2026, 6, 1)) == "01/06/2026"
    assert chuan_gia_tri(dt.datetime(2026, 6, 1, 8, 30)) == "01/06/2026 08:30:00"

    def lech(a, b):
        return bool(so_sanh_theo_khoa([{"k": "A", "v": a}], [{"k": "A", "v": b}], ["k", "v"], "k"))
    assert not lech(0.1 + 0.2, 0.3) and not lech(None, "") and not lech(5, 5.0)
    assert lech(5, "5")                                         # số gõ dạng chữ: SUM bỏ qua, phải báo
    assert lech(0.0000000001, 0.0000000002) and lech(1234567890.5, 1234567890.6)


# ── clean_excel, audit_excel ──

def test_don_giu_xuong_dong(nap_script, tmp_path):
    wb = Workbook()
    wb.active.append(["  Bê tông   móng \n\n  - M300\u00a0 đá 1x2  \r\n- đợt 2 \n", "=A1", " 01/06/2026\n", "   "])
    wb.save(tmp_path / "a.xlsx")
    nap_script(XD_EXCEL + "clean_excel.py").clean_workbook(tmp_path / "a.xlsx", tmp_path / "ra.xlsx")
    dong = next(load_workbook(tmp_path / "ra.xlsx").active.values)
    assert dong == ("Bê tông móng\n\n- M300 đá 1x2\n- đợt 2", "=A1", dt.datetime(2026, 6, 1), None)


@pytest.mark.parametrize("script, ham, buoc, so_file", [
    ("audit_excel.py", lambda m, a, ra: m.audit_workbook(a), "_audit", 2),
    ("clean_excel.py", lambda m, a, ra: m.clean_workbook(a, ra), "_clean", 1),
    ("compare_excel.py", lambda m, a, ra: m.compare_workbooks(a, a, 10), "so_sanh_o", 2),
])
def test_dong_workbook_ke_ca_khi_loi(nap_script, tmp_path, monkeypatch, script, ham, buoc, so_file):
    wb = Workbook()
    wb.active["A1"] = "x"
    wb.save(tmp_path / "a.xlsx")
    mod = nap_script(XD_EXCEL + script)
    dong = []
    monkeypatch.setattr(Workbook, "close", lambda self: dong.append(1))
    ham(mod, tmp_path / "a.xlsx", tmp_path / "ra.xlsx")
    assert len(dong) == so_file
    monkeypatch.setattr(mod, buoc, lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        ham(mod, tmp_path / "a.xlsx", tmp_path / "ra.xlsx")
    assert len(dong) == 2 * so_file


def test_image_engine_dong_va_mo_lai(tmp_path):
    Image.new("RGB", (8, 4)).save(tmp_path / "a.png")
    with ImageEngine(tmp_path / "a.png", dung_ocr=False) as eng:
        assert eng.extract_metadata().extra["rong_px"] == 8
    assert eng._anh is None
    eng.close()
    assert eng.extract_metadata().extra["cao_px"] == 4          # dùng tiếp thì tự mở lại như PdfEngine


# ── md2xlsx: chữ giống công thức ──

def test_md2xlsx_khong_tao_cong_thuc_tu_noi_dung(tmp_path):
    chu = ['=HYPERLINK("http://x","bấm")', "+84 912", "- Bê tông lót", "@ghi chú", "=1+1"]
    md = "| =A1 | số |\n|---|---|\n" + "".join(f"| {c} | -5 |\n" for c in chu)
    ws = load_workbook(xuat_ban.md_sang_xlsx(md, tmp_path / "a.xlsx")).active
    o = [ws.cell(r, 1) for r in range(1, 7)]
    assert [x.value for x in o] == ["=A1", *chu]
    assert all(x.data_type == "s" and x.quotePrefix for x in o)
    assert [ws.cell(r, 2).value for r in range(2, 7)] == [-5] * 5 and not ws["B2"].quotePrefix


# ── biểu đồ, tìm kiếm trong trang HTML ──

def test_bieu_do_khong_can_man_hinh(tmp_path):
    (tmp_path / "d.json").write_text(json.dumps([{"x": "Móng", "y": 2}, {"x": "Cột", "y": 3}]), encoding="utf-8")
    env = {**os.environ, "MPLBACKEND": "TkAgg"}
    r = subprocess.run([sys.executable, "-c", (
        "import runpy, sys; sys.argv = ['x', '--input', 'd.json', '--x', 'x', '--y', 'y', '--output', 'ra.png'];"
        f"runpy.run_path({str(GOC / LIB_EXCEL / 'plot_charts.py')!r}, run_name='__main__');"
        "import matplotlib; assert matplotlib.get_backend().lower() == 'agg'")], capture_output=True, env=env, cwd=tmp_path, timeout=60)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    assert (tmp_path / "ra.png").stat().st_size > 1000


@pytest.mark.skipif(not shutil.which("node"), reason="cần Node để chạy hàm JS")
def test_norm_trong_trang_html_khop_voi_python():
    nguon = (GOC / "lib/core_engines/anh_html.py").read_text(encoding="utf-8")
    ham = re.search(r"function norm\(s\) \{\{.*?\n\}\}", nguon, re.S).group(0).replace("{{", "{").replace("}}", "}").replace("\\\\", "\\")
    mau = ["Đổ bê tông đài cọc Đ1", "đào ĐẤT hố móng", "Ốp   lát (đợt 2)", ""]
    ra = subprocess.run(["node", "-e", f"{ham}; console.log(JSON.stringify({json.dumps(mau)}.map(norm)))"],
                        capture_output=True, check=True, timeout=30).stdout
    assert json.loads(ra) == [_chuan_hoa_text(m) for m in mau]
