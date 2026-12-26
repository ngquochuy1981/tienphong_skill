"""Sửa file .xlsx trực tiếp ở tầng XML, giữ nguyên ảnh trong ô, định dạng, đầu/chân trang.

openpyxl làm mất ảnh đặt trong ô (rich data), nên các mẫu có ảnh phải sửa bằng lớp này.
"""

from __future__ import annotations

import copy
import posixpath
import re
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import Any

from lxml import etree
from openpyxl.formula import Tokenizer
from openpyxl.formula.tokenizer import Token, TokenizerError
from openpyxl.formula.translate import Translator

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
_REF = re.compile(r"^([A-Z]+)(\d+)$")
_VUNG = re.compile(r"(\$?[A-Z]{0,3}\$?)(\d+)(?:(:\$?[A-Z]{0,3}\$?)(\d+))?")   # A1, $A$1:B5, 3:9


def _doc_xml(du_lieu: bytes) -> Any:
    """Đọc XML trong file người khác gửi: không mở thực thể ngoài, không truy cập mạng."""
    return etree.fromstring(du_lieu, etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False))


def _t(ten: str) -> str:
    return f"{{{NS}}}{ten}"


def _so_cot(chu: str) -> int:
    n = 0
    for c in chu:
        n = n * 26 + ord(c) - 64
    return n


class TepXlsx:
    def __init__(self, duong_dan: Path | str) -> None:
        self.nguon = Path(duong_dan)
        self._moi: dict[str, bytes] = {}
        self._cay: dict[str, Any] = {}
        self._zip = zipfile.ZipFile(self.nguon)
        try:
            self._doc_workbook()
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        """Nhả file nguồn (trên Windows, file còn mở thì không xóa hay thay được)."""
        self._zip.close()

    def __enter__(self) -> TepXlsx:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _doc_workbook(self) -> None:
        self.workbook = self._xml("xl/workbook.xml")
        rels = self._xml("xl/_rels/workbook.xml.rels")
        dich = {r.get("Id"): r.get("Target") for r in rels}
        self.sheet: dict[str, str] = {}
        self.thu_tu: list[str] = []
        for s in self.workbook.find(_t("sheets")):
            muc_tieu = dich[s.get(f"{{{NS_R}}}id")]
            self.sheet[s.get("name")] = muc_tieu.lstrip("/") if muc_tieu.startswith("/") else f"xl/{muc_tieu}"
            self.thu_tu.append(s.get("name"))
        self._chuoi: list[str] | None = None

    def _xml(self, ten: str) -> Any:
        if ten not in self._cay:
            self._cay[ten] = _doc_xml(self._zip.read(ten))
        return self._cay[ten]

    def _chuoi_chung(self) -> list[str]:
        if self._chuoi is None:
            if "xl/sharedStrings.xml" not in self._zip.namelist():
                self._chuoi = []
                return self._chuoi
            goc = _doc_xml(self._zip.read("xl/sharedStrings.xml"))
            self._chuoi = ["".join(t.text or "" for t in si.iter(_t("t"))
                                   if t.getparent().tag != _t("rPh")) for si in goc]
        return self._chuoi

    def _du_lieu(self, sheet: str) -> Any:
        return self._xml(self.sheet[sheet]).find(_t("sheetData"))

    def _hang(self, sheet: str, so: int) -> Any:
        du_lieu = self._du_lieu(sheet)
        for hang in du_lieu:
            r = int(hang.get("r"))
            if r == so:
                return hang
            if r > so:
                moi = etree.Element(_t("row"), r=str(so))
                hang.addprevious(moi)
                return moi
        return etree.SubElement(du_lieu, _t("row"), r=str(so))

    def _o(self, sheet: str, dia_chi: str) -> Any:
        cot, so = _REF.match(dia_chi).groups()
        hang = self._hang(sheet, int(so))
        for o in hang.findall(_t("c")):
            c = _REF.match(o.get("r")).group(1)
            if c == cot:
                return o
            if _so_cot(c) > _so_cot(cot):
                moi = etree.Element(_t("c"), r=dia_chi)
                o.addprevious(moi)
                return moi
        return etree.SubElement(hang, _t("c"), r=dia_chi)

    def doc(self, sheet: str, dia_chi: str) -> Any:
        """Giá trị đang lưu của ô (số, chuỗi hoặc None). Ngày là số serial của Excel."""
        cot, so = _REF.match(dia_chi).groups()
        for hang in self._du_lieu(sheet):
            if hang.get("r") != so:
                continue
            for o in hang.findall(_t("c")):
                if o.get("r") != dia_chi:
                    continue
                kieu = o.get("t", "n")
                if kieu == "inlineStr":
                    return "".join(t.text or "" for t in o.iter(_t("t")))
                v = o.findtext(_t("v"))
                if v is None:
                    return None
                if kieu == "s":
                    return self._chuoi_chung()[int(v)]
                if kieu in ("str", "e", "b"):
                    return v
                return float(v)
        return None

    def co_cong_thuc(self, sheet: str, dia_chi: str) -> bool:
        return self._o(sheet, dia_chi).find(_t("f")) is not None

    def ghi(self, sheet: str, dia_chi: str, gia_tri: Any, giu_cong_thuc: bool = False) -> None:
        """Ghi giá trị vào ô, giữ nguyên kiểu dáng. giu_cong_thuc=True: chỉ cập nhật kết quả đã lưu."""
        o = self._o(sheet, dia_chi)
        cong_thuc = o.find(_t("f"))
        if cong_thuc is not None and not giu_cong_thuc and cong_thuc.get("t") == "shared":
            self._tach_cong_thuc_chung(sheet)   # ô này có thể là ô gốc mà các ô khác đang dùng công thức
        for con in list(o):
            if not (giu_cong_thuc and con is cong_thuc):
                o.remove(con)
        for thuoc_tinh in ("t", "vm", "cm"):
            o.attrib.pop(thuoc_tinh, None)
        if gia_tri is None or gia_tri == "":
            return
        if isinstance(gia_tri, (datetime, date)):
            ngay = gia_tri.date() if isinstance(gia_tri, datetime) else gia_tri
            gia_tri = (ngay - date(1899, 12, 30)).days
        if isinstance(gia_tri, bool):   # phải xét trước int: True cũng là int
            o.set("t", "b")
            etree.SubElement(o, _t("v")).text = "1" if gia_tri else "0"
        elif isinstance(gia_tri, (int, float)):
            etree.SubElement(o, _t("v")).text = repr(gia_tri)
        elif giu_cong_thuc and cong_thuc is not None:
            o.set("t", "str")
            etree.SubElement(o, _t("v")).text = str(gia_tri)
        else:
            o.set("t", "inlineStr")
            t = etree.SubElement(etree.SubElement(o, _t("is")), _t("t"))
            t.text = str(gia_tri)
            t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    def chen_hang(self, sheet: str, sau_hang: int, so_luong: int) -> None:
        """Chèn thêm hàng ngay dưới `sau_hang`, cùng kiểu dáng với hàng đó. Công thức ở mọi sheet được sửa theo."""
        if so_luong <= 0:
            return
        cac_sheet = [s for s in self.thu_tu if s == sheet or self._nhac_den(s, sheet)]
        for s in cac_sheet:
            self._tach_cong_thuc_chung(s)
        du_lieu = self._du_lieu(sheet)
        mau = self._hang(sheet, sau_hang)
        for hang in reversed(list(du_lieu)):
            r = int(hang.get("r"))
            if r > sau_hang:
                self._doi_so(hang, r + so_luong)
        vi_tri = mau
        for i in range(1, so_luong + 1):
            moi = copy.deepcopy(mau)
            self._doi_so(moi, sau_hang + i)
            for o in moi.findall(_t("c")):
                for con in list(o):
                    o.remove(con)
                for thuoc_tinh in ("t", "vm", "cm"):   # vm/cm: ảnh, mảng động của hàng mẫu
                    o.attrib.pop(thuoc_tinh, None)
            vi_tri.addnext(moi)
            vi_tri = moi
        for s in cac_sheet:
            self._sua_cong_thuc(s, sheet, sau_hang, so_luong)

        def doi(m: re.Match) -> str:
            so = int(m.group(2))
            return f"{m.group(1)}{so + so_luong if so > sau_hang else so}"

        goc = self._xml(self.sheet[sheet])
        for o_gop in goc.iter(_t("mergeCell")):
            o_gop.set("ref", re.sub(r"([A-Z]+)(\d+)", doi, o_gop.get("ref")))
        chi_so = str(self.thu_tu.index(sheet))
        for ten in self.workbook.iter(_t("definedName")):
            if ten.get("name") == "_xlnm.Print_Area" and ten.get("localSheetId") == chi_so and ten.text:
                dau, _, vung = ten.text.rpartition("!")
                cuoi = re.search(r"(\d+)$", vung)
                if cuoi and int(cuoi.group(1)) == sau_hang:   # vùng in kết thúc đúng ở hàng chèn
                    vung = vung[: cuoi.start()] + str(sau_hang + so_luong)
                else:
                    vung = re.sub(r"(\$[A-Z]+\$)(\d+)", doi, vung)
                ten.text = dau + "!" + vung

    def _cong_thuc(self, sheet: str) -> list[tuple[Any, Any]]:
        """(ô, thẻ <f>) của mọi ô có công thức. Sheet không có sheetData (biểu đồ) thì rỗng."""
        du_lieu = self._du_lieu(sheet)
        if du_lieu is None:
            return []
        return [(o, f) for o in du_lieu.iter(_t("c")) if (f := o.find(_t("f"))) is not None]

    def _nhac_den(self, sheet: str, ten: str) -> bool:
        ten = ten.replace("'", "''")
        return any(f"{ten}!" in f.text or f"{ten}'!" in f.text for _, f in self._cong_thuc(sheet) if f.text)

    def _tach_cong_thuc_chung(self, sheet: str) -> None:
        """Đổi công thức dùng chung (chỉ ô đầu có chữ) thành công thức riêng từng ô, để sửa tham chiếu được."""
        chung = [(o, f) for o, f in self._cong_thuc(sheet) if f.get("t") == "shared"]
        goc = {f.get("si"): (f.text, o.get("r")) for o, f in chung if f.text and f.get("ref")}
        for o, f in chung:
            if not f.text and f.get("si") in goc:
                chu, dau = goc[f.get("si")]
                f.text = Translator("=" + chu, origin=dau).translate_formula(o.get("r"))[1:]
            for thuoc_tinh in ("t", "si", "ref"):
                f.attrib.pop(thuoc_tinh, None)

    def _sua_cong_thuc(self, sheet: str, sheet_chen: str, sau_hang: int, so_luong: int) -> None:
        def dich(m: re.Match) -> str:
            dau, h1, giua, h2 = m.group(1), int(m.group(2)), m.group(3), m.group(4)
            moi1 = h1 + so_luong if h1 > sau_hang else h1
            if h2 is None:
                return f"{dau}{moi1}"
            cuoi = int(h2)
            # vùng nhiều hàng kết thúc đúng ở hàng mẫu (vd SUM của bảng) phải ôm cả hàng mới, giống vùng in
            if cuoi > sau_hang or (cuoi == sau_hang and h1 < cuoi):
                cuoi += so_luong
            return f"{dau}{moi1}{giua}{cuoi}"

        for o, f in self._cong_thuc(sheet):
            if sheet == sheet_chen and f.get("ref"):
                f.set("ref", _VUNG.sub(dich, f.get("ref")))
            if not f.text:
                continue
            try:
                tok = Tokenizer("=" + f.text)
            except TokenizerError as loi:
                raise ValueError(f"Không sửa được công thức ở {sheet}!{o.get('r')} khi chèn hàng: {f.text}") from loi
            for t in tok.items:
                if t.type != Token.OPERAND or t.subtype != Token.RANGE:
                    continue
                ten, cham_than, vung = t.value.rpartition("!")
                ten_sheet = ten.strip("'").replace("''", "'") if ten else sheet
                if ten_sheet == sheet_chen and _VUNG.fullmatch(vung):
                    t.value = ten + cham_than + _VUNG.sub(dich, vung)
            f.text = "".join(t.value for t in tok.items)

    @staticmethod
    def _doi_so(hang: Any, so: int) -> None:
        hang.set("r", str(so))
        for o in hang.findall(_t("c")):
            o.set("r", f"{_REF.match(o.get('r')).group(1)}{so}")

    def anh_trong_o(self, sheet: str, dia_chi: str) -> str | None:
        """Đường dẫn trong gói zip của ảnh đặt trong ô, hoặc None."""
        o = self._o(sheet, dia_chi)
        vm = o.get("vm")
        if not vm:
            return None
        ns_rd = "http://schemas.microsoft.com/office/spreadsheetml/2017/richdata"
        meta = _doc_xml(self._zip.read("xl/metadata.xml"))
        chi_so = int(meta.find(_t("valueMetadata"))[int(vm) - 1][0].get("v"))
        rvb = list(meta.iter(f"{{{ns_rd}}}rvb"))[chi_so]
        gia_tri = _doc_xml(self._zip.read("xl/richData/rdrichvalue.xml"))[int(rvb.get("i"))]
        so_rel = int(gia_tri[0].text)
        ds = _doc_xml(self._zip.read("xl/richData/richValueRel.xml"))
        rid = ds[so_rel].get(f"{{{NS_R}}}id")
        rels = _doc_xml(self._zip.read("xl/richData/_rels/richValueRel.xml.rels"))
        for r in rels.findall(f"{{{NS_PKG}}}Relationship"):
            if r.get("Id") == rid:
                return posixpath.normpath(posixpath.join("xl/richData", r.get("Target")))
        return None

    def thay_tep(self, ten_trong_zip: str, du_lieu: bytes) -> None:
        self._moi[ten_trong_zip] = du_lieu

    def luu(self, dich: Path | str) -> Path:
        dich = Path(dich)
        if dich.resolve() == self.nguon.resolve():
            raise ValueError("Không được ghi đè lên file mẫu.")
        calc = self.workbook.find(_t("calcPr"))
        if calc is None:
            calc = etree.SubElement(self.workbook, _t("calcPr"))
        calc.set("fullCalcOnLoad", "1")
        dich.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dich, "w", zipfile.ZIP_DEFLATED) as ra:
            for muc in self._zip.infolist():
                ten = muc.filename
                if ten == "xl/calcChain.xml":
                    continue
                if ten in self._moi:
                    du_lieu = self._moi[ten]
                elif ten in self._cay:
                    du_lieu = etree.tostring(self._cay[ten], xml_declaration=True, encoding="UTF-8", standalone=True)
                else:
                    du_lieu = self._zip.read(ten)
                if ten in ("[Content_Types].xml", "xl/_rels/workbook.xml.rels"):
                    du_lieu = re.sub(rb"<(?:Override|Relationship)\b[^>]*calcChain[^>]*/>", b"", du_lieu)
                ra.writestr(ten, du_lieu)
        return dich
