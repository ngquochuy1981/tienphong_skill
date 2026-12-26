import ast
import json
import re
import sys

import pytest
from openpyxl import Workbook, load_workbook
from packaging.requirements import Requirement

from core_engines import __main__ as cli

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib   # có sẵn theo pytest


def test_danh_sach_goi_dong_bo(nap_script):
    cai = [x for x in nap_script("scripts/cai_dat.py").THU_VIEN if x[0] != "win32com"]
    assert cai == cli.THU_VIEN
    assert ("seaborn", "seaborn") in cai


@pytest.mark.parametrize("python", ["3.10", "3.11", "3.12", "3.14"])
def test_moi_goi_duoc_ghim_dung_mot_phien_ban(goc, nap_script, python):
    chu = (goc / "requirements.txt").read_bytes().decode("ascii")   # pip cũ trên Windows đọc theo bảng mã máy
    ghim = [Requirement(d) for d in chu.splitlines() if d and not d.startswith("#")]
    assert all(re.fullmatch(r"==[\d.]+", str(r.specifier)) for r in ghim)
    may = {"python_version": python, "sys_platform": "win32"}
    dung = [r.name for r in ghim if r.marker is None or r.marker.evaluate(may)]
    can = [goi for _, goi in nap_script("scripts/cai_dat.py").THU_VIEN if goi != "pywin32"] + ["pywin32"]
    assert sorted(dung) == sorted(can)


def test_pyproject_khop_danh_sach_goi_va_plugin(goc, nap_script):
    da = tomllib.loads((goc / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    them = da["optional-dependencies"]
    ten = [Requirement(d).name for d in [*da["dependencies"], *them["charts"], *them["windows"]]]
    can = [goi for _, goi in nap_script("scripts/cai_dat.py").THU_VIEN if goi != "pywin32"] + ["pywin32"]
    assert sorted(ten) == sorted(can)
    assert not Requirement(them["windows"][0]).marker.evaluate({"sys_platform": "linux"})
    assert da["version"] == json.loads((goc / "plugin.json").read_text(encoding="utf-8"))["version"]
    assert da["requires-python"] == ">=3.10"


def test_yeu_cau_python_3_10(goc):
    for tep in ("CAI-DAT-WINDOWS.bat", "scripts/cai_dat.py"):
        assert "(3, 10)" in (goc / tep).read_text(encoding="utf-8"), tep
    assert "Python 3.10+" in (goc / "README.md").read_text(encoding="utf-8")


def test_khong_con_ham_bi_dinh_nghia_trung(goc):
    for tep in goc.glob("lib/**/*.py"):
        ten = [n.name for n in ast.parse(tep.read_text(encoding="utf-8")).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
        assert len(ten) == len(set(ten)), tep


def test_export_convert_dat_tieu_de_trang(nap_script, tmp_path):
    tep = tmp_path / "a.xlsx"
    wb = Workbook()
    wb.active.page_setup.orientation = "portrait"   # file đã có sẵn thiết lập in
    wb.save(tep)
    tam = nap_script("lib/core_engines/Skill_EXCEL/scripts/export_convert.py").setup_page(str(tep), "landscape", True, "Báo cáo tháng 11/2026")
    ws = load_workbook(tam).active
    assert ws.oddHeader.center.text == "Báo cáo tháng 11/2026"
    assert (ws.oddHeader.center.font, ws.oddHeader.center.size) == ("Arial,Bold", 10)
    assert (ws.oddFooter.right.font, ws.oddFooter.right.size) == ("Arial", 9)
    assert ws.page_setup.orientation == "landscape" and ws.sheet_properties.pageSetUpPr.fitToPage
