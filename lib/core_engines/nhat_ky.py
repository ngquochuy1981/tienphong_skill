"""Nhật ký TVGS: lấy từng dòng của bảng nhật ký Excel, in ra Word theo mẫu (mỗi ngày một trang).

Mẫu Word nằm ở mau/nhat-ky/ (tên có chữ "Nhật ký", đuôi .docx). Lệnh lấy bảng đầu tiên của mẫu
làm khung, nhân ra cho từng ngày và chỉ thay chữ, nên kiểu chữ, khung, logo giữ đúng như mẫu.
Bảng Excel do người dùng nhập; ô nào trống thì in "[chưa có – cần bổ sung]" tô vàng.
"""

from __future__ import annotations

import copy
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .bao_cao_tuan import CHUA_CO, cong_viec_nghiem_thu, doc_ngay
from .cau_hinh import tim_mau

# tên cột trong file Excel nhật ký -> khóa
COT = {
    "trang": "trang", "lịch": "ngay", "t.đoàn": "t_doan", "gsv": "gsv", "bch": "bch", "c.nhân": "c_nhan",
    "sáng": "sang", "nđ sáng": "nd_sang", "chiều": "chieu", "nđ chiều": "nd_chieu", "tối": "toi",
    "nđ tối": "nd_toi", "thiết bị": "thiet_bi", "vật liệu": "vat_lieu", "công việc thực hiện": "cong_viec",
    "nghiệm thu": "nghiem_thu", "nhận xét": "nhan_xet", "atlđ": "atld", "vsmt": "vsmt",
}
LUA_CHON = {"atld": ["Đạt", "Không đạt"], "vsmt": ["Tốt", "Trung bình", "Xấu"]}
CO, KHONG = "F0FE", "F06F"   # ô đánh dấu Wingdings: có / không
# Ước lượng số dòng nội dung của một ngày (đo trên bản in Word của mẫu): tới ~37 dòng vừa 1 trang,
# 2 trang chứa được khoảng 90 dòng. Người dùng chọn: mỗi ngày tối đa 2 trang.
DONG_HAI_TRANG = 85
CO_CHU_NHO = 20   # nửa point: 10 pt, dùng cho ngày quá dài


def uoc_so_dong(d: dict[str, Any]) -> int:
    def dong(chu: str, rong: int) -> int:
        return sum(max(1, -(-len(x) // rong)) for x in chu.split("\n")) if chu else 1
    nua = max(dong(_chu(d.get("thiet_bi")), 48), dong(_chu(d.get("vat_lieu")), 48))
    return nua + sum(dong(_chu(d.get(k)), 100) for k in ("cong_viec", "nghiem_thu", "nhan_xet"))


def tim_file_nhat_ky(cong_trinh: Path) -> Path:
    ds = sorted(p for p in (cong_trinh / "01-dau-vao").glob("*.xlsx")
                if "nhật ký" in p.name.lower() and not p.name.startswith("~$"))
    if len(ds) != 1:
        raise FileNotFoundError(
            f"Cần đúng một file Excel nhật ký (tên có chữ 'Nhật ký') trong {cong_trinh / '01-dau-vao'}, "
            f"đang có {len(ds)}. Chỉ rõ bằng --nhat-ky.")
    return ds[0]


def doc_ngay_o(v: Any) -> date | None:
    """Ngày trong ô Excel: ô kiểu ngày, hoặc chữ dd/mm/yyyy. Không phải ngày thì None."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return doc_ngay(v) if isinstance(v, str) else None
    except ValueError:
        return None


def doc_bang_nhat_ky(tep: Path) -> tuple[str, dict[str, int], list[tuple[int, dict[str, Any]]]]:
    """Đọc sheet đầu của Excel nhật ký: (tên sheet, khóa -> cột tính từ 0, [(số hàng, {khóa: giá trị})])."""
    from openpyxl import load_workbook

    # data_only: ô công thức cho kết quả Excel đã tính, không phải chữ "=B2+1"
    wb = load_workbook(tep, data_only=True, read_only=True)
    try:
        ws = wb.worksheets[0]
        cot: dict[str, int] = {}
        dong = []
        for so, hang in enumerate(ws.iter_rows(values_only=True), start=1):
            if cot:
                dong.append((so, {k: hang[i] if i < len(hang) else None for k, i in cot.items()}))
                continue
            ten = [re.sub(r"\s+", " ", str(v or "")).strip().lower() for v in hang]
            if "lịch" in ten and "công việc thực hiện" in ten:
                cot = {COT[t]: i for i, t in enumerate(ten) if t in COT}
        if not cot:
            raise ValueError(f"Không thấy dòng tiêu đề (Lịch, Công việc thực hiện) trong {tep.name}")
        return ws.title, cot, dong
    finally:
        wb.close()


def doc_nhat_ky(tep: Path, tu: date, den: date, thieu: list[str] | None = None) -> list[dict[str, Any]]:
    ngay_ds = []
    for so, d in doc_bang_nhat_ky(tep)[2]:
        ngay = doc_ngay_o(d["ngay"])
        if ngay is None:
            if thieu is not None and (_chu(d["ngay"]) or _chu(d["cong_viec"])):
                thieu.append(f"Nhật ký: bỏ qua dòng {so} vì ô Lịch không đọc được ngày ('{_chu(d['ngay'])}') – nhập "
                             "dd/mm/yyyy; ô là công thức thì mở file bằng Excel rồi lưu lại")
        elif tu <= ngay <= den:
            ngay_ds.append(d | {"ngay": ngay})
    return sorted(ngay_ds, key=lambda d: d["ngay"])


def _chu(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def xuat_nhat_ky(tep_excel: Path | str, tu: date, den: date, ra: Path, thieu: list[str],
                 danh_muc: Path | None = None, mac_dinh: dict[str, str] | None = None) -> Path:
    from docx import Document
    from docx.oxml.ns import qn
    from lxml import etree

    mac_dinh = mac_dinh or {}
    ngay_ds = doc_nhat_ky(Path(tep_excel), tu, den, thieu)
    if not ngay_ds:
        raise ValueError(f"File nhật ký không có ngày nào trong khoảng {tu:%d/%m/%Y} – {den:%d/%m/%Y}.")
    have = {d["ngay"] for d in ngay_ds}
    for i in range((den - tu).days + 1):
        n = date.fromordinal(tu.toordinal() + i)
        if n not in have:
            thieu.append(f"Nhật ký: chưa có dòng cho ngày {n:%d/%m/%Y}")

    doc = Document(str(tim_mau("nhat-ky", "Nhật ký", ".docx", ra.parent.parent)))
    than = doc.element.body
    khung = than.find(qn("w:tbl"))
    ngan = khung.getnext()
    if ngan is None or ngan.tag != qn("w:p"):   # mẫu chỉ có một bảng: phần tử kế là sectPr, không được nhân ra
        ngan = etree.Element(qn("w:p"))
    sect = than.find(qn("w:sectPr"))
    for con in list(than):
        if con is not sect:
            than.remove(con)

    # kiểu chữ lấy từ ô "Công tác nghiệm thu": đoạn 1 = nhãn đậm, đoạn 2 = nội dung thường
    o_nt = khung.findall(qn("w:tr"))[12].find(qn("w:tc"))
    doan_nt = o_nt.findall(qn("w:p"))
    rpr_dam = copy.deepcopy(doan_nt[0].find(qn("w:r")).find(qn("w:rPr")))
    rpr_thuong = copy.deepcopy(doan_nt[1].find(qn("w:r")).find(qn("w:rPr")))

    def chay(rpr: Any, chu: str, vang: bool = False, xuong: bool = False) -> Any:
        r = etree.Element(qn("w:r"))
        if rpr is not None:
            r.append(copy.deepcopy(rpr))
        if vang:
            rp = r.find(qn("w:rPr"))
            if rp is None:
                rp = etree.Element(qn("w:rPr"))
                r.insert(0, rp)
            etree.SubElement(rp, qn("w:highlight")).set(qn("w:val"), "yellow")
        if xuong:
            etree.SubElement(r, qn("w:br"))
        t = etree.SubElement(r, qn("w:t"))
        t.text = chu
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        return r

    def o(bang: Any, hang: int, cot: int) -> Any:
        """Ô thứ `cot` theo lưới (tính cả gridSpan) của hàng `hang`."""
        vt = 0
        for tc in bang.findall(qn("w:tr"))[hang].findall(qn("w:tc")):
            gs = tc.find(qn("w:tcPr") + "/" + qn("w:gridSpan"))
            rong = int(gs.get(qn("w:val"))) if gs is not None else 1
            if vt <= cot < vt + rong:
                return tc
            vt += rong
        raise IndexError((hang, cot))

    def dat_cuoi(tc: Any, chu: str, ghi_chu: str) -> None:
        """Thay chữ của run cuối cùng (giữ nhãn đứng trước, vd 'Ngày: ')."""
        runs = [r for r in tc.iter(qn("w:r")) if r.find(qn("w:t")) is not None]
        t = runs[-1].find(qn("w:t"))
        if chu:
            t.text = chu
        else:
            t.text = CHUA_CO
            rp = runs[-1].find(qn("w:rPr"))
            if rp is None:
                rp = etree.Element(qn("w:rPr"))
                runs[-1].insert(0, rp)
            etree.SubElement(rp, qn("w:highlight")).set(qn("w:val"), "yellow")
            thieu.append(ghi_chu)

    def dat_noi_dung(tc: Any, chu: str, ghi_chu: str) -> None:
        """Ô nhãn + nội dung: giữ đoạn nhãn, viết lại đoạn nội dung; dòng kết thúc bằng ':' in đậm."""
        doan = tc.findall(qn("w:p"))
        p = doan[1]
        for con in list(p):
            if con.tag != qn("w:pPr"):
                p.remove(con)
        for thua in doan[2:]:
            tc.remove(thua)
        if not chu:
            p.append(chay(rpr_thuong, CHUA_CO, vang=True))
            thieu.append(ghi_chu)
            return
        for i, dong in enumerate(chu.replace("\r", "").split("\n")):
            dam = dong.rstrip().endswith(":") and not dong.lstrip().startswith("-")
            p.append(chay(rpr_dam if dam else rpr_thuong, dong, xuong=i > 0))

    def danh_dau(tc: Any, loai: str, gia_tri: str, ngay: date) -> None:
        ky_hieu = list(tc.iter(qn("w:sym")))
        chon = gia_tri.strip().lower()
        ds = [x.lower() for x in LUA_CHON[loai]]
        if chon and chon not in ds:
            thieu.append(f"Nhật ký {ngay:%d/%m/%Y}: giá trị {loai.upper()} '{gia_tri}' không thuộc {LUA_CHON[loai]}")
        for k, s in zip(ds, ky_hieu):
            s.set(qn("w:char"), CO if k == chon else KHONG)

    nt_danh_muc: dict[date, set[str]] = {}
    if danh_muc:
        for cv in cong_viec_nghiem_thu(danh_muc, tu, den):
            nt_danh_muc.setdefault(cv["ngay"], set()).add(re.sub(r"\s", "", str(cv["so"])))

    for d in ngay_ds:
        n = d["ngay"]
        nhan = f"Nhật ký {n:%d/%m/%Y}"
        bang = copy.deepcopy(khung)
        dat_cuoi(o(bang, 0, 4), f"{n:%d/%m/%Y}", "")
        dat_cuoi(o(bang, 1, 4), _chu(d.get("trang")), f"{nhan}: số trang")
        for hang, khoa, ten in ((6, "t_doan", "trưởng đoàn"), (7, "gsv", "giám sát viên"),
                                (8, "bch", "ban chỉ huy"), (9, "c_nhan", "công nhân")):
            dat_cuoi(o(bang, hang, 1), _chu(d.get(khoa)), f"{nhan}: số {ten}")
        for hang, buoi, ten in ((7, "sang", "sáng"), (8, "chieu", "chiều"), (9, "toi", "tối")):
            dat_cuoi(o(bang, hang, 3), _chu(d.get(buoi)), f"{nhan}: thời tiết buổi {ten}")
            dat_cuoi(o(bang, hang, 5), _chu(d.get("nd_" + buoi)), f"{nhan}: nhiệt độ buổi {ten}")
        dat_noi_dung(o(bang, 10, 0), _chu(d.get("thiet_bi")), f"{nhan}: thiết bị máy móc")
        dat_noi_dung(o(bang, 10, 2), _chu(d.get("vat_lieu")), f"{nhan}: vật liệu nhập về")
        dat_noi_dung(o(bang, 11, 0), _chu(d.get("cong_viec")), f"{nhan}: công việc thực hiện")
        dat_noi_dung(o(bang, 12, 0), _chu(d.get("nghiem_thu")), f"{nhan}: công tác nghiệm thu")
        dat_noi_dung(o(bang, 15, 0), _chu(d.get("nhan_xet")), f"{nhan}: nhận xét")
        for loai, cot in (("atld", 0), ("vsmt", 2)):
            gia_tri = _chu(d.get(loai)) or mac_dinh.get(loai, "")   # trống thì để ô trống (người dùng chọn)
            danh_dau(o(bang, 14, cot), loai, gia_tri, n)
        if danh_muc:
            co = {re.sub(r"\s", "", x) for x in re.findall(r"\[([^\]]+)\]", _chu(d.get("nghiem_thu")))}
            can = nt_danh_muc.get(n, set())
            if co != can:
                thieu.append(f"{nhan}: nghiệm thu lệch Danh mục NTCV – nhật ký thừa {sorted(co - can) or 'không'}, "
                             f"thiếu {sorted(can - co) or 'không'}")
        if uoc_so_dong(d) > DONG_HAI_TRANG:
            for hang, cot in ((10, 0), (10, 2), (11, 0), (12, 0), (15, 0)):
                for doan in o(bang, hang, cot).findall(qn("w:p"))[1:]:
                    for r in doan.findall(qn("w:r")):
                        rp = r.find(qn("w:rPr"))
                        if rp is None:
                            rp = etree.Element(qn("w:rPr"))
                            r.insert(0, rp)
                        for cu in rp.findall(qn("w:sz")) + rp.findall(qn("w:szCs")):
                            rp.remove(cu)
                        etree.SubElement(rp, qn("w:sz")).set(qn("w:val"), str(CO_CHU_NHO))
                        etree.SubElement(rp, qn("w:szCs")).set(qn("w:val"), str(CO_CHU_NHO))
            thieu.append(f"{nhan}: nội dung dài, đã giảm cỡ chữ cho vừa 2 trang – mở bản in kiểm tra lại")
        _ngat_trang(bang, co=d is not ngay_ds[0])
        sect.addprevious(bang)
        sect.addprevious(copy.deepcopy(ngan))

    for i, dp in enumerate(than.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr"),
                           start=1):
        dp.set("id", str(i))
    ra.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(ra))
    return ra


def _ngat_trang(bang: Any, co: bool) -> None:
    """Mỗi ngày một trang: đoạn đầu tiên của bảng có 'ngắt trang trước', trừ ngày đầu tiên."""
    from docx.oxml.ns import qn
    from lxml import etree

    p = bang.find(".//" + qn("w:p"))
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = etree.Element(qn("w:pPr"))
        p.insert(0, ppr)
    for cu in ppr.findall(qn("w:pageBreakBefore")):
        ppr.remove(cu)
    if co:
        vt = sum(1 for c in ppr if c.tag in (qn("w:pStyle"), qn("w:keepNext"), qn("w:keepLines")))
        ppr.insert(vt, etree.Element(qn("w:pageBreakBefore")))


def _ten_moi(t: Path) -> Path:
    n = 2
    goc = t
    while t.exists():
        t = goc.with_name(f"{goc.stem}_v{n}{goc.suffix}")
        n += 1
    return t


def lenh_xuat(cong_trinh: str, tu: str, den: str, nhat_ky: str | None = None,
              atld: str | None = None, vsmt: str | None = None) -> list[Path]:
    ct = Path(cong_trinh).resolve()
    tu_n, den_n = doc_ngay(tu), doc_ngay(den)
    tep = Path(nhat_ky) if nhat_ky else tim_file_nhat_ky(ct)
    try:
        danh_muc: Path | None = tim_mau("tien-do", "Danh Mục", ".xlsx", ct)
    except (FileNotFoundError, ValueError):
        danh_muc = None
    thieu: list[str] = []
    thu_muc = ct / "04-bao-cao"
    ra = _ten_moi(thu_muc / f"{tu_n:%Y-%m-%d}_nhat-ky-tvgs.docx")
    mac_dinh = {k: v for k, v in (("atld", atld), ("vsmt", vsmt)) if v}
    xuat_nhat_ky(tep, tu_n, den_n, ra, thieu, danh_muc, mac_dinh)
    ghi = ra.with_name(ra.stem + "_can-bo-sung.md")
    ghi.write_text("# Nhật ký – cần bổ sung, kiểm tra trước khi ký\n\n"
                   + ("\n".join(f"- {t}" for t in thieu) or "Không có.") + "\n", encoding="utf-8")
    print(f"Còn {len(thieu)} điểm cần bổ sung/kiểm tra – xem {ghi.name}")
    return [ra, ghi]
