"""Báo cáo tuần của tư vấn giám sát.

Bước 1 `tao_phieu`: từ Danh mục nghiệm thu và phụ lục kỳ trước, sinh phiếu Excel để kỹ sư nhập.
Bước 2 `lap_bao_cao`: từ phiếu đã nhập, điền báo cáo .docx và phụ lục .xlsx trên chính file mẫu.

Nguyên tắc: kết quả nghiệm thu, đánh giá, khối lượng, ảnh chỉ lấy từ phiếu; ô trống thì
ghi "[chưa có – cần bổ sung]", không tự suy ra.
"""

from __future__ import annotations

import io
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from .duong_dan import thu_muc_du_lieu
from .xlsx_goc import TepXlsx

CHUA_CO = "[chưa có – cần bổ sung]"
NHU_MAU = "như mẫu"
PL01, PL02, PL03, PL04, PL05 = "PL01_Nhân sự", "PL02_KL-TĐ", "PL03_VLĐV-TN", "PL04_NTCV", "PL05_Hình ảnh"
O_ANH = [("B8", "B9"), ("C8", "C9"), ("B10", "B11"), ("C10", "C11")]

# (khóa, mục trong báo cáo, số thứ tự đoạn trong mẫu, đoạn phải bắt đầu bằng, phần chữ giữ nguyên đến hết)
TRUONG_WORD = [
    ("m1", "1. Sự phù hợp về quy mô, công năng", 31, "Quy mô, công năng", ""),
    ("m2_hh_nhansu", "2.1b HH-01: năng lực chỉ huy trưởng, cán bộ", 38, "Chỉ huy trưởng", ""),
    ("m2_hh_may", "2.1c HH-01: máy móc, thiết bị", 40, "Máy móc", ""),
    ("m2_tv_nhansu", "2.2b TV-10: năng lực cán bộ", 46, "Chủ trì thí nghiệm", ""),
    ("m2_tv_may", "2.2c TV-10: máy móc, thiết bị", 48, "Máy móc", ""),
    ("m3_hh_tiendo", "3.1a HH-01: đánh giá khối lượng, tiến độ", 52, "Đánh giá về khối lượng", "thực hiện: "),
    ("m3_hh_cham", "3.1a HH-01: nguyên nhân chậm tiến độ", 53, "Nguyên nhân chậm", "tiến độ: "),
    ("m3_hh_tochuc", "3.1b HH-01: tổ chức thi công", 55, "Công tác tổ chức", ""),
    ("m3_hh_antoan", "3.1c HH-01: an toàn, vệ sinh môi trường", 57, "Nhà thầu tuân thủ", ""),
    ("m3_tv_tiendo", "3.2a TV-10: đánh giá khối lượng, tiến độ", 60, "Đánh giá về khối lượng", "thực hiện: "),
    ("m3_tv_cham", "3.2a TV-10: nguyên nhân chậm tiến độ", 61, "Nguyên nhân chậm", "tiến độ: "),
    ("m3_tv_tochuc", "3.2b TV-10: tổ chức thi công", 63, "Phù hợp so với", ""),
    ("m3_tv_antoan", "3.2c TV-10: an toàn", 65, "Nhà thầu tuân thủ", ""),
    ("m4", "4. Công tác thí nghiệm, kiểm tra vật liệu", 67, "Nhà thầu thực hiện", ""),
    ("m5", "5. Công việc được nghiệm thu", 69, "Các công việc", ""),
    ("m6", "6. Thay đổi thiết kế", 70, "6. Thống kê", "kỳ báo cáo: "),
    ("m7", "7. Tồn tại, khiếm khuyết, sự cố", 71, "7. Thống kê", "theo quy định: "),
    ("m8", "8. Đề xuất, kiến nghị với nhà thầu", 74, "Tập trung công tác", ""),
]


# ── Tiện ích ─────────────────────────────────────────────────────────────

def doc_ngay(chuoi: str) -> date:
    for dang in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(chuoi.strip(), dang).date()
        except ValueError:
            pass
    raise ValueError(f"Ngày không đúng dạng dd/mm/yyyy: {chuoi}")


def _tim_mau(thu_muc_con: str, mau_ten: str, duoi: str) -> Path:
    goc = thu_muc_du_lieu() / "mau" / thu_muc_con
    ds = sorted(p for p in goc.glob(f"*{duoi}") if mau_ten.lower() in p.name.lower() and not p.name.startswith("~$"))
    if not ds:
        raise FileNotFoundError(f"Không thấy mẫu '{mau_ten}*{duoi}' trong {goc}")
    if len(ds) > 1:
        raise ValueError(f"Có nhiều mẫu trong {goc}: {', '.join(p.name for p in ds)} – chỉ để lại một.")
    return ds[0]


def _ty_le(v: Any) -> float | None:
    if v in (None, ""):
        return None
    if isinstance(v, str):
        co_pt = "%" in v
        so = float(v.replace("%", "").replace(",", ".").strip())
        return so / 100 if co_pt or so > 1 else so
    return float(v) / 100 if v > 1 else float(v)


def _ngay_tu_so(v: Any) -> Any:
    return date(1899, 12, 30) + timedelta(days=int(v)) if isinstance(v, float) else v


def so_bao_cao_goi_y(tu: date, ngay_dau: date) -> str:
    """'01.6' = báo cáo tuần thứ 1 của tháng 6, tính từ tuần đầu tiên có báo cáo."""
    thu_hai = date(tu.year, tu.month, 1)
    thu_hai += timedelta(days=(7 - thu_hai.weekday()) % 7)
    thu_hai = max(thu_hai, ngay_dau - timedelta(days=ngay_dau.weekday()))
    return f"{(tu - thu_hai).days // 7 + 1:02d}.{tu.month}"


def cong_viec_nghiem_thu(tep_danh_muc: Path, tu: date, den: date) -> list[dict[str, Any]]:
    from openpyxl import load_workbook

    wb = load_workbook(tep_danh_muc, data_only=True, read_only=True)
    ws = wb["DANH MUC"]
    cot: dict[str, int] = {}
    ket_qua = []
    for hang in ws.iter_rows(values_only=True):
        if not cot:
            ten = [re.sub(r"\s+", " ", str(v or "")).strip().lower() for v in hang]
            if "stt" in ten and "ngày nghiệm thu" in ten:
                cot = {"ten": ten.index("nội dung công việc"), "so": ten.index("số bbnt"),
                       "hang_muc": ten.index("hạng mục/ giai đoạn"), "vi_tri": ten.index("vị trí thi công"),
                       "ngay": ten.index("ngày nghiệm thu")}
            continue
        ngay = hang[cot["ngay"]] if len(hang) > cot["ngay"] else None
        if isinstance(ngay, datetime) and tu <= ngay.date() <= den and hang[cot["so"]]:
            ket_qua.append({k: hang[i] for k, i in cot.items()} | {"ngay": ngay.date()})
    wb.close()
    if not cot:
        raise ValueError("Không tìm thấy dòng tiêu đề (STT, Ngày nghiệm thu) trong sheet DANH MUC.")
    return sorted(ket_qua, key=lambda c: (str(c["hang_muc"]).split("/")[0], c["ngay"]))


# ── Bước 1: phiếu nhập ───────────────────────────────────────────────────

def tao_phieu(cong_trinh: Path | str, tu_ngay: str, so: str | None = None, ky_truoc: str | None = None) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    cong_trinh = Path(cong_trinh)
    tu = doc_ngay(tu_ngay)
    tu -= timedelta(days=tu.weekday())
    den = tu + timedelta(days=6)
    danh_muc = _tim_mau("tien-do", "Danh Mục", ".xlsx")
    mau_word = _tim_mau("bao-cao-dinh-ky", "Báo cáo tuần", ".docx")
    phu_luc = Path(ky_truoc) if ky_truoc else _tim_mau("bao-cao-dinh-ky", "Phụ lục", ".xlsx")
    ra = cong_trinh / "01-dau-vao" / f"phieu-tuan_{tu:%Y-%m-%d}.xlsx"
    if ra.exists():
        raise ValueError(f"Phiếu đã có, không ghi đè (tránh mất dữ liệu đã nhập): {ra}")

    from docx import Document

    mau = Document(str(mau_word))
    so_mau = mau.tables[0].rows[1].cells[0].text   # "Số: 01.5/2026/<ký hiệu>" -> giữ phần ký hiệu
    khop = re.search(r"/\d{4}/(\S+)", so_mau)
    ky_hieu = khop.group(1) if khop else "BCT"

    wb = Workbook()
    vien = Border(*(Side(style="thin"),) * 4)
    o_nhap = PatternFill("solid", fgColor="FFF2CC")

    def bang(ws: Any, tieu_de: list[str], hang: list[list[Any]], rong: list[int], cot_nhap: set[int]) -> None:
        ws.append(tieu_de)
        for h in hang:
            ws.append(h)
        for r, dong in enumerate(ws.iter_rows(), 1):
            for c, o in enumerate(dong, 1):
                o.border = vien
                o.alignment = Alignment(wrap_text=True, vertical="top")
                if r == 1:
                    o.font = Font(bold=True)
                elif c in cot_nhap:
                    o.fill = o_nhap
                if isinstance(o.value, date):
                    o.number_format = "DD/MM/YYYY"
        for i, r in enumerate(rong):
            ws.column_dimensions[chr(65 + i)].width = r
        ws.freeze_panes = "A2"

    ws = wb.active
    ws.title = "Thong_tin"
    goi_y = so or so_bao_cao_goi_y(tu, date(2026, 5, 25))
    bang(ws, ["Khóa", "Nội dung", "Giá trị"], [
        ["tu_ngay", "Từ ngày", tu], ["den_ngay", "Đến ngày", den], ["ngay_ky", "Ngày ký báo cáo", den],
        ["so", "Số báo cáo (kiểm tra lại)", f"{goi_y}/{tu.year}/{ky_hieu}"],
        ["phu_luc_ky_truoc", "Phụ lục kỳ trước (để cộng lũy kế)", str(phu_luc)],
    ], [20, 40, 90], {3})

    cau_mau = _doan_mau(mau.element.body)
    ws = wb.create_sheet("Danh_gia")
    bang(ws, ["Khóa", "Mục trong báo cáo", f"NHẬP KỲ NÀY (gõ '{NHU_MAU}' để dùng câu bên phải)", "Câu của báo cáo mẫu"],
         [[khoa, muc, "", _phan_sua(cau_mau[i], giu)] for khoa, muc, i, _, giu in TRUONG_WORD],
         [16, 45, 60, 60], {3})

    cv = cong_viec_nghiem_thu(danh_muc, tu, den)
    ws = wb.create_sheet("Nghiem_thu")
    bang(ws, ["Số BB", "Nội dung công việc", "Hạng mục/Giai đoạn", "Ngày NT", "Kết quả (Đạt/Không đạt)", "Ghi chú"],
         [[c["so"], c["ten"], c["hang_muc"], c["ngay"], "", ""] for c in cv], [12, 70, 38, 13, 22, 25], {5, 6})

    x = TepXlsx(phu_luc)
    hang = []
    for r in list(range(11, 189)) + list(range(194, 199)):
        ten = x.doc(PL02, f"B{r}")
        if not ten:
            continue
        truoc = (_so(x.doc(PL02, f"E{r}")) or 0) + (_so(x.doc(PL02, f"F{r}")) or 0)
        bd, kt = _ngay_tu_so(x.doc(PL02, f"H{r}")), _ngay_tu_so(x.doc(PL02, f"I{r}"))
        trong_ky = isinstance(bd, date) and isinstance(kt, date) and bd <= den and kt >= tu
        hang.append([r, x.doc(PL02, f"A{r}"), ten, "x" if trong_ky else "", bd, kt, truoc or None,
                     "", _ngay_tu_so(x.doc(PL02, f"J{r}")), _ngay_tu_so(x.doc(PL02, f"K{r}")), "", ""])
    ws = wb.create_sheet("Tien_do")
    bang(ws, ["Dòng PL02", "STT", "Nội dung công việc", "Có trong kế hoạch tuần", "KH bắt đầu", "KH kết thúc",
              "Lũy kế kỳ trước", "% thực hiện KỲ NÀY", "TT bắt đầu", "TT kết thúc", "Đạt/Không đạt", "Ghi chú"],
         hang, [9, 8, 62, 12, 12, 12, 11, 14, 12, 12, 13, 20], {8, 9, 10, 11, 12})
    for dong in ws.iter_rows(min_row=2, min_col=7, max_col=8):
        for o in dong:
            o.number_format = "0%"
    ws.auto_filter.ref = ws.dimensions

    ws = wb.create_sheet("Vat_lieu_TN")
    bang(ws, ["Loại (vật liệu / thí nghiệm / TV-10)", "Nội dung", "Đơn vị", "Khối lượng", "Ngày NT", "Đánh giá"],
         [["vật liệu", "", "", "", "", ""] for _ in range(6)] + [["thí nghiệm", "", "", "", "", ""] for _ in range(4)]
         + [["TV-10", "", "", "", "", ""]], [32, 55, 10, 14, 13, 18], {2, 3, 4, 5, 6})

    ws = wb.create_sheet("Hinh_anh")
    bang(ws, ["Ô ảnh", "Đường dẫn file ảnh", "Chú thích"], [[i, "", ""] for i in range(1, 5)], [8, 90, 60], {2, 3})

    ra.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ra)
    print(f"Công việc nghiệm thu trong tuần {tu:%d/%m}–{den:%d/%m/%Y}: {len(cv)}")
    return ra


def _so(v: Any) -> float | None:
    return v if isinstance(v, float) else None


def _doan_mau(than: Any) -> list[str]:
    """Chữ của từng phần tử trong thân văn bản (đúng thứ tự dùng trong TRUONG_WORD)."""
    from docx.oxml.ns import qn

    return ["".join(t.text or "" for t in p.iter(qn("w:t"))) for p in than.iterchildren()]


def _phan_sua(cau: str, giu: str) -> str:
    return cau.split(giu, 1)[1].strip() if giu and giu in cau else cau.strip()


# ── Bước 2: lập báo cáo ──────────────────────────────────────────────────

def _doc_phieu(tep: Path) -> dict[str, Any]:
    from openpyxl import load_workbook

    wb = load_workbook(tep, data_only=True)

    def hang(ten: str) -> list[list[Any]]:
        return [list(h) for h in wb[ten].iter_rows(min_row=2, values_only=True)]

    def ngay(v: Any) -> Any:
        if isinstance(v, datetime):
            return v.date()
        return doc_ngay(v) if isinstance(v, str) and v.strip() else None

    tt = {h[0]: h[2] for h in hang("Thong_tin")}
    for k in ("tu_ngay", "den_ngay", "ngay_ky"):
        tt[k] = ngay(tt[k])
    return {
        "tt": tt,
        "danh_gia": {h[0]: str(h[2] or "").strip() for h in hang("Danh_gia")},
        "nghiem_thu": [h for h in hang("Nghiem_thu") if h[1]],
        "tien_do": hang("Tien_do"),
        "vat_lieu": [h for h in hang("Vat_lieu_TN") if h[1]],
        "anh": [h for h in hang("Hinh_anh")],
        "ngay": ngay,
    }


def _dat_chu(doan: Any, chu: str, to_vang: bool = False) -> None:
    """Thay chữ của đoạn, giữ định dạng của đoạn và của run đầu tiên."""
    from docx.enum.text import WD_COLOR_INDEX

    runs = doan.runs
    if not runs:
        runs = [doan.add_run()]
    runs[0].text = chu
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    if to_vang:
        runs[0].font.highlight_color = WD_COLOR_INDEX.YELLOW


def _lap_word(mau: Path, p: dict[str, Any], ra: Path, thieu: list[str]) -> None:
    from docx import Document
    from docx.text.paragraph import Paragraph

    doc = Document(str(mau))
    than = list(doc.element.body.iterchildren())
    chu_goc = _doan_mau(doc.element.body)
    tt = p["tt"]

    o_dau = doc.tables[0].rows[1].cells
    _dat_chu(o_dau[0].paragraphs[0], f"Số: {tt['so']}")
    k = tt["ngay_ky"]
    _dat_chu(o_dau[-1].paragraphs[0], f"Đà Nẵng, ngày {k.day:02d} tháng {k.month:02d} năm {k.year}")

    def lay(i: int, bat_dau: str) -> Paragraph:
        if not chu_goc[i].strip().lstrip("- ").startswith(bat_dau):
            raise ValueError(f"Mẫu Word đã đổi bố cục: đoạn {i} không bắt đầu bằng '{bat_dau}'.")
        return Paragraph(than[i], doc._body)

    _dat_chu(lay(5, "Từ ngày"), f"Từ ngày {tt['tu_ngay']:%d/%m/%Y} đến ngày {tt['den_ngay']:%d/%m/%Y}")
    for khoa, muc, i, bat_dau, giu in TRUONG_WORD:
        doan = lay(i, bat_dau)
        nhap = p["danh_gia"].get(khoa, "")
        if nhap.lower() == NHU_MAU:
            continue
        if not nhap:
            thieu.append(f"Word – mục {muc}")
        dau = doan.text.split(giu, 1)[0] + giu if giu else ""
        _dat_chu(doan, dau + (nhap or CHUA_CO), to_vang=not nhap)
    ra.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(ra))


def _anh_png(tep: Path | None) -> bytes:
    from PIL import Image, ImageDraw

    if tep is None:
        anh = Image.new("RGB", (800, 600), "#eeeeee")
        ImageDraw.Draw(anh).text((340, 295), "CHUA CO ANH", fill="#666666")
    else:
        from .ocr import mo_anh

        anh = mo_anh(tep).convert("RGB")
        anh.thumbnail((1600, 1600))
    bo_dem = io.BytesIO()
    anh.save(bo_dem, format="PNG", optimize=True)
    return bo_dem.getvalue()


def _lap_phu_luc(mau: Path, p: dict[str, Any], ra: Path, thieu: list[str], goc_anh: Path) -> None:
    x = TepXlsx(mau)
    tt = p["tt"]

    # Số báo cáo ở đầu các phụ lục
    cau = f"(Kèm theo Báo cáo định kỳ số: {tt['so']})"
    x.ghi(PL01, "A3", cau)
    for sheet, o in ((PL02, "A3"), (PL03, "A3"), (PL04, "A3"), (PL05, "B3")):
        x.ghi(sheet, o, cau, giu_cong_thuc=x.co_cong_thuc(sheet, o))

    # PL02: lũy kế kỳ trước + kỳ này
    so_co_nhap = 0
    for h in p["tien_do"]:
        r, _, _, trong_ky, _, _, truoc, ky_nay, bd, kt, danh_gia, ghi_chu = h
        r = int(r)
        truoc, ky_nay = _ty_le(truoc) or 0, _ty_le(ky_nay)
        x.ghi(PL02, f"E{r}", truoc or None)
        x.ghi(PL02, f"F{r}", ky_nay)
        tong = truoc + (ky_nay or 0)
        if tong > 1.0001:
            thieu.append(f"PL02 dòng {r}: lũy kế {tong:.0%} vượt 100% – kiểm tra lại")
        if x.co_cong_thuc(PL02, f"G{r}"):
            x.ghi(PL02, f"G{r}", tong, giu_cong_thuc=True)
        else:
            x.ghi(PL02, f"G{r}", tong or None)
        for cot, v in (("J", p["ngay"](bd)), ("K", p["ngay"](kt))):
            if v:
                x.ghi(PL02, f"{cot}{r}", v)
        for cot in ("L", "M"):
            if x.doc(PL02, f"{cot}{r}") == "✓":
                x.ghi(PL02, f"{cot}{r}", None)
        dg = str(danh_gia or "").strip().lower()
        if dg:
            khong = dg.startswith("không")
            x.ghi(PL02, f"{'M' if khong else 'L'}{r}", "✓")
            x.ghi(PL02, f"{'L' if khong else 'M'}{r}", None)
        if ghi_chu:
            x.ghi(PL02, f"N{r}", ghi_chu)
        so_co_nhap += ky_nay is not None
        if trong_ky == "x" and ky_nay is None and truoc < 1:
            thieu.append(f"PL02 dòng {r}: có trong kế hoạch tuần nhưng chưa nhập % thực hiện")
    if not so_co_nhap:
        thieu.append("PL02: chưa nhập % thực hiện cho công việc nào")

    # PL03: làm từ dưới lên để số hàng phía trên không bị xê dịch
    def nhom(ten: str) -> list[list[Any]]:
        return [h for h in p["vat_lieu"] if str(h[0]).strip().lower() == ten.lower()]

    def dien_nhom(dau: int, cho_san: int, ds: list[list[Any]], ten: str) -> None:
        x.chen_hang(PL03, dau + cho_san - 1, len(ds) - cho_san)
        if not ds:
            thieu.append(f"PL03: chưa nhập {ten} (nếu không có, ghi 'Không' trong phiếu)")
        for i in range(max(len(ds), cho_san)):
            r = dau + i
            if i < len(ds):
                _, nd, dv, kl, ng, dg = ds[i]
                gia_tri = [i + 1, nd, dv, kl, p["ngay"](ng) if not isinstance(ng, str) else ng, dg]
            else:
                gia_tri = [None, CHUA_CO if not ds and i == 0 else None, None, None, None, None]
            for cot, v in zip("ABCDEF", gia_tri):
                x.ghi(PL03, f"{cot}{r}", v)

    dien_nhom(21, 1, nhom("TV-10"), "cọc thí nghiệm TV-10")
    dien_nhom(14, 1, nhom("thí nghiệm"), "thí nghiệm hiện trường")
    dien_nhom(11, 2, nhom("vật liệu"), "vật liệu nhập về")

    # PL04: công việc nghiệm thu
    ds = p["nghiem_thu"]
    x.chen_hang(PL04, 13, len(ds) - 4)
    chua_kq = 0
    for i in range(max(len(ds), 4)):
        r = 10 + i
        if i < len(ds):
            so, ten, hang_muc, _, ket_qua, ghi_chu = ds[i]
            chua_kq += not ket_qua
            gia_tri = [i + 1, ten, hang_muc, ket_qua or CHUA_CO, " – ".join(str(v) for v in (f"BB {so}", ghi_chu) if v)]
        else:
            gia_tri = [None] * 5
        for cot, v in zip("ABCDE", gia_tri):
            x.ghi(PL04, f"{cot}{r}", v)
    if chua_kq:
        thieu.append(f"PL04: {chua_kq}/{len(ds)} công việc chưa có kết quả nghiệm thu")

    # PL05: thay ảnh trong ô; ô không có ảnh mới thì để ảnh trống, không giữ ảnh kỳ trước
    for (o_anh, o_chu), h in zip(O_ANH, p["anh"] + [[None, None, None]] * 4):
        duong_dan = str(h[1] or "").strip().strip('"')
        tep = None
        if duong_dan:
            tep = Path(duong_dan) if Path(duong_dan).is_absolute() else goc_anh / duong_dan
            if not tep.exists():
                raise FileNotFoundError(f"Không thấy ảnh: {tep}")
        else:
            thieu.append(f"PL05: thiếu ảnh ô {o_anh}")
        trong_zip = x.anh_trong_o(PL05, o_anh)
        if trong_zip:
            x.thay_tep(trong_zip, _anh_png(tep))
        x.ghi(PL05, o_chu, (h[2] or CHUA_CO) if tep else CHUA_CO)

    thieu.append("PL01 (nhân sự, máy móc) giữ nguyên từ kỳ trước – kiểm tra có thay đổi không")
    x.luu(ra)


def lap_bao_cao(phieu: Path | str) -> list[Path]:
    phieu = Path(phieu).resolve()
    p = _doc_phieu(phieu)
    mau_word = _tim_mau("bao-cao-dinh-ky", "Báo cáo tuần", ".docx")
    ky_truoc = Path(str(p["tt"]["phu_luc_ky_truoc"]))
    if not ky_truoc.exists():
        raise FileNotFoundError(f"Không thấy phụ lục kỳ trước: {ky_truoc}")
    thu_muc = phieu.parent.parent / "04-bao-cao"
    ten = f"{p['tt']['tu_ngay']:%Y-%m-%d}"
    ra_word = thu_muc / f"{ten}_bao-cao-tuan.docx"
    ra_pl = thu_muc / f"{ten}_phu-luc-tuan.xlsx"
    for t in (ra_word, ra_pl):
        n = 2
        while t.exists():
            t = t.with_name(f"{t.stem.split('_v')[0]}_v{n}{t.suffix}")
            n += 1
        if t.suffix == ".docx":
            ra_word = t
        else:
            ra_pl = t
    thieu: list[str] = []
    _lap_word(mau_word, p, ra_word, thieu)
    _lap_phu_luc(ky_truoc, p, ra_pl, thieu, phieu.parent)
    ket_qua = [ra_word, ra_pl]
    from .nhat_ky import _ten_moi, tim_file_nhat_ky, xuat_nhat_ky
    try:
        tep_nk = tim_file_nhat_ky(phieu.parent.parent)
    except FileNotFoundError as loi:
        thieu.append(f"Chưa xuất nhật ký: {loi}")
    else:
        ra_nk = _ten_moi(thu_muc / f"{ten}_nhat-ky-tvgs.docx")
        ket_qua.append(xuat_nhat_ky(tep_nk, p["tt"]["tu_ngay"], p["tt"]["den_ngay"], ra_nk, thieu,
                                    _tim_mau("tien-do", "Danh Mục", ".xlsx")))
    ghi_chu = thu_muc / f"{ten}_can-bo-sung.md"
    ghi_chu.write_text("# Cần bổ sung, kiểm tra trước khi ký\n\n" + "\n".join(f"- {t}" for t in thieu) + "\n",
                       encoding="utf-8")
    print(f"Còn {len(thieu)} điểm cần bổ sung/kiểm tra – xem {ghi_chu.name}")
    return ket_qua + [ghi_chu]
