"""Kiểm tra cách gọi COM bằng Office giả (chạy được trên mọi hệ điều hành). Không thay cho thử thật trên Windows."""

import sys
import types
from pathlib import Path

import pytest
from openpyxl import Workbook

from core_engines import chuan_hoa_bao_cao, van_phong


class UngDungGia:
    def __init__(self, nhat_ky, mo_loi=False, cam_macro_loi=False):
        object.__setattr__(self, "nk", nhat_ky)
        object.__setattr__(self, "mo_loi", mo_loi)
        object.__setattr__(self, "cam_macro_loi", cam_macro_loi)

    def __setattr__(self, ten, gia_tri):
        if ten == "AutomationSecurity" and self.cam_macro_loi:
            raise AttributeError(ten)
        self.nk.append((ten, gia_tri))

    Documents = Workbooks = Presentations = property(lambda self: self)

    def Open(self, duong_dan, **kw):
        self.nk.append(("Open", kw))
        if self.mo_loi:
            raise RuntimeError("hỏng")
        return self

    def _luu(self, dich, *a, **kw):
        Path(dich).write_bytes(b"x")

    SaveAs = SaveAs2 = _luu

    def ExportAsFixedFormat(self, kieu, dich):
        self._luu(dich)

    def Worksheets(self, ten):
        return self

    def Cells(self, r, c):
        return types.SimpleNamespace()

    def Save(self):
        self.nk.append(("Save", None))

    def Close(self, *a):
        self.nk.append(("Close", None))

    def Quit(self):
        self.nk.append(("Quit", None))


@pytest.fixture
def office(monkeypatch):
    nk = []

    def dung(**kw):
        client = types.ModuleType("win32com.client")
        client.DispatchEx = lambda ten: UngDungGia(nk, **kw)
        goi = types.ModuleType("win32com")
        goi.client = client
        pc = types.ModuleType("pythoncom")
        pc.CoInitialize = lambda: nk.append(("CoInitialize", None))
        pc.CoUninitialize = lambda: nk.append(("CoUninitialize", None))
        for ten, mod in (("win32com", goi), ("win32com.client", client), ("pythoncom", pc)):
            monkeypatch.setitem(sys.modules, ten, mod)
        monkeypatch.setattr(van_phong.sys, "platform", "win32")
        return nk

    return dung


@pytest.mark.parametrize("duoi, tham_so", [
    (".docx", {"ConfirmConversions": False, "ReadOnly": True, "AddToRecentFiles": False}),
    (".xlsx", {"UpdateLinks": 0, "ReadOnly": True}),
    (".pptx", {"ReadOnly": True, "WithWindow": False}),
])
def test_mo_file_an_toan(office, tmp_path, duoi, tham_so):
    nk = office()
    nguon = tmp_path / f"a{duoi}"
    nguon.touch()
    assert van_phong.office_to_pdf(nguon) == nguon.with_suffix(".pdf").resolve()
    ten = [k for k, _ in nk]
    assert dict(nk)["Open"] == tham_so
    assert ("AutomationSecurity", 3) in nk and ten.index("AutomationSecurity") < ten.index("Open")
    assert ten[0] == "CoInitialize" and ten[-2:] == ["Quit", "CoUninitialize"]


def test_mo_loi_van_giai_phong(office, tmp_path):
    nk = office(mo_loi=True)
    assert van_phong._word_luu(tmp_path / "a.doc", tmp_path / "a.docx", 16) is False
    assert [k for k, _ in nk][-2:] == ["Quit", "CoUninitialize"]


def test_khong_tat_duoc_macro_thi_khong_mo_file(office, tmp_path):
    nk = office(cam_macro_loi=True)
    assert van_phong._word_luu(tmp_path / "a.doc", tmp_path / "a.docx", 16) is False
    assert [k for k, _ in nk] == ["CoInitialize", "Quit", "CoUninitialize"]


def test_khong_co_office_thi_bao_ro():
    if sys.platform == "win32":
        pytest.skip("máy có thể có Office")
    assert van_phong.co_word() is False
    with pytest.raises(RuntimeError, match="Microsoft Office"):
        van_phong.chay_com("Excel.Application", lambda app: None)


@pytest.mark.parametrize("ten_ra, mo_loi", [("pl.xlsx", False), ("pl_v2.xlsx", False), ("pl_v2.xlsx", True)])
def test_chuan_hoa_phu_luc_co_anh_mo_de_ghi(office, tmp_path, ten_ra, mo_loi):
    """File phải lưu lại được nên không mở ReadOnly, nhưng vẫn tắt macro và không cập nhật liên kết."""
    import zipfile

    tep = tmp_path / "pl.xlsx"
    wb = Workbook()
    wb.active.title = "PL05_Hình ảnh"
    wb.active["B9"] = "Tuần 1: Đào móng"
    wb.save(tep)
    with zipfile.ZipFile(tep, "a") as z:
        z.writestr("xl/richData/rdrichvalue.xml", "<x/>")
    truoc = tep.read_bytes()
    nk = office(mo_loi=mo_loi)
    ra, quy_tac = tmp_path / ten_ra, chuan_hoa_bao_cao.QuyTac()
    if mo_loi:
        with pytest.raises(RuntimeError):
            chuan_hoa_bao_cao._xu_ly_xlsx(tep, ra, quy_tac)
        assert not ra.exists() and tep.read_bytes() == truoc   # không để lại bản _v2 chưa sửa
        return
    assert chuan_hoa_bao_cao._xu_ly_xlsx(tep, ra, quy_tac)
    assert ra.exists()
    assert dict(nk)["Open"] == {"UpdateLinks": 0}
    assert ("AutomationSecurity", 3) in nk
    assert [k for k, _ in nk][-4:] == ["Save", "Close", "Quit", "CoUninitialize"]
