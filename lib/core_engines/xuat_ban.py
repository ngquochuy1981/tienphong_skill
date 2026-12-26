"""Xuất bản báo cáo từ Markdown: .md -> .docx, .pdf, .xlsx.

Cú pháp Markdown hỗ trợ (ngoài tiêu đề, đoạn văn, **đậm**, *nghiêng*, danh sách, bảng):

    ---                         <- phần cấu hình ở đầu file (không bắt buộc)
    huong: ngang                   dọc (mặc định) | ngang
    co_chu: 13
    ---

    :::quoc-hieu                <- khối tiêu ngữ 2 cột của văn bản hành chính
    co_quan_chu_quan: TÊN CƠ QUAN CHỦ QUẢN
    co_quan: TÊN ĐƠN VỊ TƯ VẤN GIÁM SÁT
    so: 12/BC-TVGS
    dia_danh_ngay: Hà Nội, ngày 05 tháng 12 năm 2026
    :::

    ![Chú thích ảnh](duong/dan/anh.jpg)      <- nhiều ảnh liền nhau tự xếp lưới 2 cột
    <!-- ngat-trang -->                       <- sang trang mới

    :::chu-ky                   <- khối chữ ký, mỗi dòng là một hàng, cột cách nhau bằng |
    ĐẠI DIỆN NHÀ THẦU | TƯ VẤN GIÁM SÁT
    (Ký, ghi rõ họ tên) | (Ký, ghi rõ họ tên)
    |
    Nguyễn Văn A | Trần Văn B
    :::
"""

from __future__ import annotations

import io
import re
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote
from xml.sax.saxutils import escape

QUOC_HIEU = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM"
TIEU_NGU = "Độc lập - Tự do - Hạnh phúc"
_NGAT_TRANG = re.compile(r"^(<!--\s*(ngat-trang|pagebreak)\s*-->|\\newpage)$", re.I)
_ANH = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\"<>]+?)>?\s*(?:\"([^\"]*)\")?\)")
_INLINE = re.compile(r"(\*\*\*.+?\*\*\*|\*\*.+?\*\*|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*])|<br\s*/?>)")


@dataclass
class Khoi:
    loai: str                      # tieu_de | doan | gach | so | bang | anh | ngat | quoc_hieu | chu_ky
    text: str = ""
    cap: int = 0
    hang: list[list[str]] = field(default_factory=list)
    canh: list[str] = field(default_factory=list)
    anh: list[tuple[str, str]] = field(default_factory=list)   # (chú thích, đường dẫn)
    du_lieu: dict[str, str] = field(default_factory=dict)


# ── Phân tích Markdown ───────────────────────────────────────────────────

def tach_cau_hinh(md: str) -> tuple[dict[str, str], str]:
    """Tách phần cấu hình `--- ... ---` ở đầu file (nếu có)."""
    cau_hinh: dict[str, str] = {}
    m = re.match(r"\ufeff?\s*---\s*\n(.*?)\n---\s*\n", md, re.S)
    if m and all(":" in d or not d.strip() for d in m.group(1).splitlines()):
        for dong in m.group(1).splitlines():
            if ":" in dong:
                k, v = dong.split(":", 1)
                cau_hinh[k.strip().lower()] = v.strip().strip("\"'")
        md = md[m.end():]
    return cau_hinh, md


def _tach_o(dong: str) -> list[str]:
    dong = dong.strip()
    if dong.startswith("|"):
        dong = dong[1:]
    if dong.endswith("|") and not dong.endswith("\\|"):
        dong = dong[:-1]
    return [o.strip().replace("\\|", "|") for o in re.split(r"(?<!\\)\|", dong)]


def phan_tich(md: str) -> list[Khoi]:
    dong = md.replace("\r\n", "\n").split("\n")
    khoi: list[Khoi] = []
    i = 0
    while i < len(dong):
        d = dong[i].rstrip()
        s = d.strip()
        if not s or re.fullmatch(r"[-*_]{3,}", s):
            i += 1
            continue
        if _NGAT_TRANG.match(s):
            khoi.append(Khoi("ngat"))
            i += 1
            continue
        m = re.match(r"^:::\s*([\w-]+)\s*$", s)
        if m:
            ten = m.group(1).lower().replace("_", "-")
            than: list[str] = []
            i += 1
            while i < len(dong) and dong[i].strip() != ":::":
                than.append(dong[i].rstrip())
                i += 1
            i += 1
            if ten == "quoc-hieu":
                du_lieu = {}
                for t in than:
                    if ":" in t:
                        k, v = t.split(":", 1)
                        du_lieu[k.strip().lower()] = v.strip()
                khoi.append(Khoi("quoc_hieu", du_lieu=du_lieu))
            elif ten == "chu-ky":
                khoi.append(Khoi("chu_ky", hang=[[o.strip() for o in t.split("|")] for t in than]))
            else:
                khoi.extend(phan_tich("\n".join(than)))
            continue
        if s.startswith("|") and i + 1 < len(dong) and re.fullmatch(r"\|?[\s:|-]+\|?", dong[i + 1].strip()) and "-" in dong[i + 1]:
            tieu_de = _tach_o(s)
            canh = []
            for o in _tach_o(dong[i + 1]):
                canh.append("giua" if o.startswith(":") and o.endswith(":") else "phai" if o.endswith(":") else "")
            hang = [tieu_de]
            i += 2
            while i < len(dong) and dong[i].strip().startswith("|"):
                hang.append(_tach_o(dong[i]))
                i += 1
            so_cot = max(len(h) for h in hang)
            hang = [h + [""] * (so_cot - len(h)) for h in hang]
            khoi.append(Khoi("bang", hang=hang, canh=canh + [""] * (so_cot - len(canh))))
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", s)
        if m:
            khoi.append(Khoi("tieu_de", text=m.group(2), cap=len(m.group(1))))
            i += 1
            continue
        cac_anh = _ANH.findall(s)
        if cac_anh and not _ANH.sub("", s).strip():
            nhom = [(a[0], a[1].strip()) for a in cac_anh]
            i += 1
            while i < len(dong):
                t = dong[i].strip()
                them = _ANH.findall(t)
                if them and not _ANH.sub("", t).strip():
                    nhom += [(a[0], a[1].strip()) for a in them]
                    i += 1
                elif not t and i + 1 < len(dong) and _ANH.match(dong[i + 1].strip()):
                    i += 1
                else:
                    break
            khoi.append(Khoi("anh", anh=nhom))
            continue
        m = re.match(r"^(\s*)[-*+]\s+(.*)$", d)
        if m:
            khoi.append(Khoi("gach", text=m.group(2), cap=len(m.group(1).replace("\t", "  ")) // 2))
            i += 1
            continue
        m = re.match(r"^(\s*)(\d+[.)]|[a-zđ][.)])\s+(.*)$", d)
        if m:
            khoi.append(Khoi("so", text=f"{m.group(2)} {m.group(3)}", cap=len(m.group(1).replace("\t", "  ")) // 2))
            i += 1
            continue
        if s.startswith(">"):
            s = s.lstrip("> ").strip()
            if not s:
                i += 1
                continue
        doan = [s]
        i += 1
        while i < len(dong):
            t = dong[i].strip()
            if (not t or t.startswith(("#", "|", ":::", ">", "![")) or _NGAT_TRANG.match(t)
                    or re.match(r"^([-*+]|\d+[.)])\s+", t) or re.fullmatch(r"[-*_]{3,}", t)):
                break
            doan.append(t)
            i += 1
        khoi.append(Khoi("doan", text=" ".join(doan)))
    return khoi


def tach_inline(text: str) -> list[tuple[str, bool, bool]]:
    """Tách chuỗi thành các đoạn (chữ, đậm, nghiêng); '\\n' nghĩa là xuống dòng."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"(?<!\!)\[([^\]]+)\]\([^)]+\)", r"\1", text)
    ket_qua: list[tuple[str, bool, bool]] = []
    for phan in _INLINE.split(text):
        if not phan:
            continue
        if re.fullmatch(r"<br\s*/?>", phan):
            ket_qua.append(("\n", False, False))
        elif phan.startswith("***") and phan.endswith("***") and len(phan) > 6:
            ket_qua.append((phan[3:-3], True, True))
        elif phan.startswith("**") and phan.endswith("**") and len(phan) > 4:
            ket_qua.append((phan[2:-2], True, False))
        elif phan.startswith("*") and phan.endswith("*") and len(phan) > 2:
            ket_qua.append((phan[1:-1], False, True))
        else:
            ket_qua.append((phan, False, False))
    return ket_qua


def _chu_tran(text: str) -> str:
    return "".join(t for t, _, _ in tach_inline(text)).replace("\n", " ")


def _tim_anh(duong_dan: str, thu_muc_goc: Path) -> Path | None:
    if duong_dan.lower().startswith("file:///"):
        duong_dan = duong_dan[8:] if re.match(r"file:///[A-Za-z]:", duong_dan) else duong_dan[7:]
    # thử nguyên văn trước: tên file thật có thể chứa dấu %, vd 'dat 50%25.jpg'
    for ten in dict.fromkeys((duong_dan, unquote(duong_dan))):
        p = Path(ten).expanduser()
        if not p.is_absolute():
            p = thu_muc_goc / p
        if p.exists():
            return p
    return None


def _anh_gon(tep: Path, canh_dai_px: int = 1600) -> tuple[io.BytesIO, float]:
    """Xoay ảnh đúng chiều, thu nhỏ ảnh điện thoại; trả về (dữ liệu JPEG, tỉ lệ cao/rộng)."""
    from .ocr import mo_anh

    bo_dem = io.BytesIO()
    with mo_anh(tep) as goc:
        anh = goc if goc.mode in ("RGB", "L") else goc.convert("RGB")
        anh.thumbnail((canh_dai_px, canh_dai_px))
        anh.save(bo_dem, format="JPEG", quality=85)
        ti_le = anh.size[1] / anh.size[0]
    bo_dem.seek(0)
    return bo_dem, ti_le


def _canh_bao(thong_bao: str) -> None:
    print(f"[CẢNH BÁO] {thong_bao}", file=sys.stderr)


# ── Markdown -> DOCX ─────────────────────────────────────────────────────

def md_sang_docx(
    md: str,
    tep_ra: Path | str,
    font: str = "Times New Roman",
    co_chu: int = 13,
    thu_muc_goc: Path | str | None = None,
) -> Path:
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    tep_ra = Path(tep_ra)
    thu_muc_goc = Path(thu_muc_goc) if thu_muc_goc else Path.cwd()
    cau_hinh, md = tach_cau_hinh(md)
    co_chu = int(cau_hinh.get("co_chu", co_chu))
    font = cau_hinh.get("font", font)
    ngang = cau_hinh.get("huong", "").lower() in ("ngang", "landscape")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    if ngang:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21)
    sec.top_margin = sec.bottom_margin = Cm(2)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)
    rong_trang = sec.page_width - sec.left_margin - sec.right_margin

    def dat_font(doi_tuong: Any, co: float | None = None, dam: bool | None = None, nghieng: bool | None = None) -> None:
        f = doi_tuong.font
        f.name = font
        rpr = doi_tuong.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for thuoc_tinh in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(thuoc_tinh), font)
        for chu_de in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rfonts.get(qn(chu_de)) is not None:
                del rfonts.attrib[qn(chu_de)]
        if co is not None:
            f.size = Pt(co)
        if dam is not None:
            f.bold = dam
        if nghieng is not None:
            f.italic = nghieng

    normal = doc.styles["Normal"]
    dat_font(normal, co_chu)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    for cap, (co, nghieng) in enumerate([(co_chu + 1, False), (co_chu, False), (co_chu, True), (co_chu, True)], 1):
        kieu = doc.styles[f"Heading {cap}"]
        dat_font(kieu, co, True, nghieng)
        kieu.font.color.rgb = RGBColor(0, 0, 0)
        kieu.paragraph_format.space_before = Pt(10 if cap > 1 else 6)
        kieu.paragraph_format.space_after = Pt(6)
        kieu.paragraph_format.keep_with_next = True

    def them_chu(para: Any, text: str, co: float | None = None, dam: bool = False, nghieng: bool = False) -> None:
        for chu, d, n in tach_inline(text):
            if chu == "\n":
                para.add_run().add_break(WD_BREAK.LINE)
                continue
            run = para.add_run(chu)
            dat_font(run, co, True if (d or dam) else None, True if (n or nghieng) else None)

    def o_gon(o: Any, canh: Any = None) -> Any:
        para = o.paragraphs[0]
        para.paragraph_format.space_after = Pt(2)
        para.paragraph_format.space_before = Pt(2)
        para.paragraph_format.line_spacing = 1.0
        if canh is not None:
            para.alignment = canh
        return para

    def bang_khong_vien(so_hang: int, so_cot: int) -> Any:
        bang = doc.add_table(rows=so_hang, cols=so_cot)
        bang.alignment = WD_TABLE_ALIGNMENT.CENTER
        return bang

    def chen_anh(para: Any, tep: Path, rong_toi_da: int) -> None:
        du_lieu, ti_le = _anh_gon(tep)
        rong = rong_toi_da
        if rong * ti_le > Cm(11):
            rong = int(Cm(11) / ti_le)
        para.add_run().add_picture(du_lieu, width=rong)

    co_bang = max(co_chu - 1, 10)
    for k in phan_tich(md):
        if k.loai == "tieu_de":
            para = doc.add_heading(level=min(k.cap, 4))
            them_chu(para, k.text)
            if k.cap == 1:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif k.loai == "doan":
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            para.paragraph_format.first_line_indent = Cm(1)
            them_chu(para, k.text)
        elif k.loai in ("gach", "so"):
            para = doc.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            lui = Cm(1 + 0.6 * k.cap)
            para.paragraph_format.left_indent = lui + Cm(0.6)
            para.paragraph_format.first_line_indent = -Cm(0.6)
            para.paragraph_format.space_after = Pt(3)
            them_chu(para, ("–\u00a0" if k.cap == 0 else "+\u00a0") + k.text if k.loai == "gach" else k.text)
        elif k.loai == "ngat":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif k.loai == "bang":
            bang = doc.add_table(rows=len(k.hang), cols=len(k.hang[0]))
            bang.style = "Table Grid"
            bang.alignment = WD_TABLE_ALIGNMENT.CENTER
            for r, hang in enumerate(k.hang):
                for c, gia_tri in enumerate(hang):
                    canh = WD_ALIGN_PARAGRAPH.CENTER if r == 0 or k.canh[c] == "giua" else (
                        WD_ALIGN_PARAGRAPH.RIGHT if k.canh[c] == "phai" or _la_so(gia_tri) else None)
                    them_chu(o_gon(bang.cell(r, c), canh), gia_tri, co_bang, dam=(r == 0))
            dau = bang.rows[0]._tr.get_or_add_trPr()
            lap = OxmlElement("w:tblHeader")
            lap.set(qn("w:val"), "true")
            dau.append(lap)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif k.loai == "anh":
            hop_le = []
            for chu_thich, duong_dan in k.anh:
                tep = _tim_anh(duong_dan, thu_muc_goc)
                if tep is None:
                    _canh_bao(f"Không tìm thấy ảnh: {duong_dan}")
                    them_chu(doc.add_paragraph(), f"[Thiếu ảnh: {duong_dan}]", nghieng=True)
                else:
                    hop_le.append((chu_thich, tep))
            so_cot = 1 if len(hop_le) == 1 else 2
            if hop_le:
                so_hang = (len(hop_le) + so_cot - 1) // so_cot
                bang = bang_khong_vien(so_hang * 2, so_cot)
                rong_o = int(rong_trang / so_cot) - Cm(0.5)
                if so_cot == 1:
                    rong_o = min(rong_o, Cm(14))
                for idx, (chu_thich, tep) in enumerate(hop_le):
                    r, c = (idx // so_cot) * 2, idx % so_cot
                    try:
                        chen_anh(o_gon(bang.cell(r, c), WD_ALIGN_PARAGRAPH.CENTER), tep, rong_o)
                    except Exception as exc:
                        _canh_bao(f"Không chèn được ảnh {tep.name}: {exc}")
                        them_chu(o_gon(bang.cell(r, c)), f"[Lỗi ảnh: {tep.name}]", nghieng=True)
                    if chu_thich:
                        them_chu(o_gon(bang.cell(r + 1, c), WD_ALIGN_PARAGRAPH.CENTER), chu_thich, co_bang, nghieng=True)
                doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif k.loai == "quoc_hieu":
            d = k.du_lieu
            bang = bang_khong_vien(1, 2)
            trai, phai = bang.cell(0, 0), bang.cell(0, 1)
            trai.width, phai.width = int(rong_trang * 0.42), int(rong_trang * 0.58)
            p = o_gon(trai, WD_ALIGN_PARAGRAPH.CENTER)
            if d.get("co_quan_chu_quan"):
                them_chu(p, d["co_quan_chu_quan"].upper() + "<br>", co_chu - 1)
            them_chu(p, d.get("co_quan", "").upper(), co_chu - 1, dam=True)
            if d.get("so"):
                them_chu(p, f"<br>Số: {d['so']}", co_chu)
            if d.get("trich_yeu"):
                them_chu(p, f"<br>V/v {d['trich_yeu']}", co_chu - 1)
            p = o_gon(phai, WD_ALIGN_PARAGRAPH.CENTER)
            them_chu(p, QUOC_HIEU + "<br>", co_chu - 1, dam=True)
            them_chu(p, TIEU_NGU, co_chu, dam=True)
            if d.get("dia_danh_ngay"):
                them_chu(p, f"<br>{d['dia_danh_ngay']}", co_chu, nghieng=True)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif k.loai == "chu_ky" and k.hang:
            so_cot = max(len(h) for h in k.hang)
            bang = bang_khong_vien(len(k.hang), so_cot)
            cuoi = len(k.hang) - 1
            for r, hang in enumerate(k.hang):
                for c in range(so_cot):
                    gia_tri = hang[c] if c < len(hang) else ""
                    trong_ngoac = gia_tri.startswith("(")
                    them_chu(o_gon(bang.cell(r, c), WD_ALIGN_PARAGRAPH.CENTER), gia_tri, co_chu,
                             dam=(r in (0, cuoi) and not trong_ngoac), nghieng=trong_ngoac)

    # Số trang ở giữa chân trang
    chan = sec.footer.paragraphs[0]
    chan.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = chan.add_run()
    dat_font(run, co_chu - 1)
    for loai, noi_dung in (("begin", None), (None, "PAGE"), ("end", None)):
        if loai:
            ky_tu = OxmlElement("w:fldChar")
            ky_tu.set(qn("w:fldCharType"), loai)
            run._r.append(ky_tu)
        else:
            lenh = OxmlElement("w:instrText")
            lenh.set(qn("xml:space"), "preserve")
            lenh.text = noi_dung
            run._r.append(lenh)

    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(tep_ra))
    return tep_ra


# ── Markdown -> PDF ──────────────────────────────────────────────────────

def md_sang_pdf(md: str, tep_ra: Path | str, thu_muc_goc: Path | str | None = None, giu_docx: bool = False) -> Path:
    """Ưu tiên dựng qua Word/LibreOffice (giống hệt bản .docx); không có thì tự dựng bằng ReportLab."""
    from .van_phong import office_to_pdf

    tep_ra = Path(tep_ra)
    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tam:
        tep_docx = tep_ra.with_suffix(".docx") if giu_docx else Path(tam) / (tep_ra.stem + ".docx")
        md_sang_docx(md, tep_docx, thu_muc_goc=thu_muc_goc)
        if office_to_pdf(tep_docx, tep_ra):
            return tep_ra
    return _md_sang_pdf_reportlab(md, tep_ra, Path(thu_muc_goc) if thu_muc_goc else Path.cwd())


_FONT_PDF = [
    ("C:/Windows/Fonts/times.ttf", "C:/Windows/Fonts/timesbd.ttf", "C:/Windows/Fonts/timesi.ttf", "C:/Windows/Fonts/timesbi.ttf"),
    ("/System/Library/Fonts/Supplemental/Times New Roman.ttf", "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
     "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf", "/System/Library/Fonts/Supplemental/Times New Roman Bold Italic.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"),
]


def _dang_ky_font_pdf() -> str:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if "VN" in pdfmetrics.getRegisteredFontNames():
        return "VN"
    for bo in _FONT_PDF:
        if all(Path(p).exists() for p in bo):
            for ten, tep in zip(("VN", "VN-Bold", "VN-Italic", "VN-BoldItalic"), bo):
                pdfmetrics.registerFont(TTFont(ten, tep))
            pdfmetrics.registerFontFamily("VN", normal="VN", bold="VN-Bold", italic="VN-Italic", boldItalic="VN-BoldItalic")
            return "VN"
    _canh_bao("Không tìm thấy font Times New Roman – PDF có thể lỗi dấu tiếng Việt.")
    return "Helvetica"


def _markup(text: str) -> str:
    phan = []
    for chu, dam, nghieng in tach_inline(text):
        if chu == "\n":
            phan.append("<br/>")
            continue
        chu = escape(chu)
        if nghieng:
            chu = f"<i>{chu}</i>"
        if dam:
            chu = f"<b>{chu}</b>"
        phan.append(chu)
    return "".join(phan)


def _md_sang_pdf_reportlab(md: str, tep_ra: Path, thu_muc_goc: Path) -> Path:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    cau_hinh, md = tach_cau_hinh(md)
    co = int(cau_hinh.get("co_chu", 13))
    ngang = cau_hinh.get("huong", "").lower() in ("ngang", "landscape")
    kho = landscape(A4) if ngang else A4
    font = _dang_ky_font_pdf()
    dam = "VN-Bold" if font == "VN" else "Helvetica-Bold"
    rong = kho[0] - 5 * cm

    co_so = ParagraphStyle("co_so", fontName=font, fontSize=co, leading=co * 1.3, spaceAfter=6)
    doan = ParagraphStyle("doan", parent=co_so, alignment=TA_JUSTIFY, firstLineIndent=1 * cm)
    giua = ParagraphStyle("giua", parent=co_so, alignment=TA_CENTER, spaceAfter=0)
    o_trai = ParagraphStyle("o", parent=co_so, fontSize=co - 1, leading=(co - 1) * 1.2, spaceAfter=0)
    o_giua = ParagraphStyle("o_giua", parent=o_trai, alignment=TA_CENTER)
    o_phai = ParagraphStyle("o_phai", parent=o_trai, alignment=TA_RIGHT)

    def tieu_de(cap: int) -> ParagraphStyle:
        return ParagraphStyle(
            f"h{cap}", parent=co_so, fontName=dam, fontSize=co + (1 if cap == 1 else 0), leading=(co + 1) * 1.3,
            alignment=TA_CENTER if cap == 1 else 0, spaceBefore=10 if cap > 1 else 4, keepWithNext=1)

    def khong_vien(du_lieu: list[list[Any]], rong_cot: list[float]) -> Table:
        bang = Table(du_lieu, colWidths=rong_cot)
        bang.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return bang

    truyen: list[Any] = []
    for k in phan_tich(md):
        if k.loai == "tieu_de":
            chu = _markup(k.text)
            truyen.append(Paragraph(f"<i>{chu}</i>" if k.cap >= 3 else chu, tieu_de(min(k.cap, 4))))
        elif k.loai == "doan":
            truyen.append(Paragraph(_markup(k.text), doan))
        elif k.loai in ("gach", "so"):
            lui = (1 + 0.6 * k.cap) * cm
            kieu = ParagraphStyle("ds", parent=co_so, alignment=TA_JUSTIFY, leftIndent=lui + 0.6 * cm,
                                  firstLineIndent=-0.6 * cm, spaceAfter=3)
            dau = ("–&nbsp;" if k.cap == 0 else "+&nbsp;") if k.loai == "gach" else ""
            truyen.append(Paragraph(dau + _markup(k.text), kieu))
        elif k.loai == "ngat":
            truyen.append(PageBreak())
        elif k.loai == "bang":
            du_lieu = []
            for r, hang in enumerate(k.hang):
                dong = []
                for c, gia_tri in enumerate(hang):
                    kieu = o_giua if r == 0 or k.canh[c] == "giua" else o_phai if k.canh[c] == "phai" or _la_so(gia_tri) else o_trai
                    dong.append(Paragraph(f"<b>{_markup(gia_tri)}</b>" if r == 0 else _markup(gia_tri), kieu))
                du_lieu.append(dong)
            do_dai = [max(len(_chu_tran(h[c])) for h in k.hang) for c in range(len(k.hang[0]))]
            trong_so = [min(max(d, 7), 40) for d in do_dai]
            bang = Table(du_lieu, colWidths=[rong * t / sum(trong_so) for t in trong_so], repeatRows=1)
            bang.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            truyen += [bang, Spacer(1, 8)]
        elif k.loai == "anh":
            o_anh = []
            so_cot = 1 if len(k.anh) == 1 else 2
            rong_o = min(rong / so_cot - 0.5 * cm, 14 * cm)
            for chu_thich, duong_dan in k.anh:
                tep = _tim_anh(duong_dan, thu_muc_goc)
                if tep is None:
                    _canh_bao(f"Không tìm thấy ảnh: {duong_dan}")
                    o_anh.append([Paragraph(f"<i>[Thiếu ảnh: {escape(duong_dan)}]</i>", o_giua)])
                    continue
                try:
                    du_lieu, ti_le = _anh_gon(tep)
                    r_anh = rong_o if rong_o * ti_le <= 11 * cm else 11 * cm / ti_le
                    noi_dung: list[Any] = [Image(du_lieu, width=r_anh, height=r_anh * ti_le)]
                except Exception as exc:
                    _canh_bao(f"Không chèn được ảnh {tep.name}: {exc}")
                    noi_dung = [Paragraph(f"<i>[Lỗi ảnh: {escape(tep.name)}]</i>", o_giua)]
                if chu_thich:
                    noi_dung.append(Paragraph(f"<i>{_markup(chu_thich)}</i>", o_giua))
                o_anh.append(noi_dung)
            hang = [o_anh[i:i + so_cot] for i in range(0, len(o_anh), so_cot)]
            if hang:
                hang[-1] += [""] * (so_cot - len(hang[-1]))
                truyen += [khong_vien(hang, [rong / so_cot] * so_cot), Spacer(1, 8)]
        elif k.loai == "quoc_hieu":
            d = k.du_lieu
            trai = (_markup(d["co_quan_chu_quan"].upper()) + "<br/>" if d.get("co_quan_chu_quan") else "")
            trai += f"<b>{_markup(d.get('co_quan', '').upper())}</b>"
            if d.get("so"):
                trai += f"<br/>{_markup('Số: ' + d['so'])}"
            if d.get("trich_yeu"):
                trai += f"<br/>{_markup('V/v ' + d['trich_yeu'])}"
            phai = f"<b>{QUOC_HIEU}<br/>{TIEU_NGU}</b>"
            if d.get("dia_danh_ngay"):
                phai += f"<br/><i>{_markup(d['dia_danh_ngay'])}</i>"
            nho = ParagraphStyle("qh", parent=giua, fontSize=co - 1, leading=co * 1.3)
            truyen += [khong_vien([[Paragraph(trai, nho), Paragraph(phai, nho)]], [rong * 0.42, rong * 0.58]), Spacer(1, 12)]
        elif k.loai == "chu_ky" and k.hang:
            so_cot = max(len(h) for h in k.hang)
            cuoi = len(k.hang) - 1
            du_lieu = []
            for r, hang in enumerate(k.hang):
                dong = []
                for c in range(so_cot):
                    gia_tri = _markup(hang[c]) if c < len(hang) else ""
                    if gia_tri.startswith("("):
                        gia_tri = f"<i>{gia_tri}</i>"
                    elif r in (0, cuoi):
                        gia_tri = f"<b>{gia_tri}</b>"
                    dong.append(Paragraph(gia_tri or "&nbsp;", giua))
                du_lieu.append(dong)
            truyen.append(khong_vien(du_lieu, [rong / so_cot] * so_cot))

    def so_trang(canvas: Any, tai_lieu: Any) -> None:
        canvas.setFont(font, co - 1)
        canvas.drawCentredString(kho[0] / 2, 1 * cm, str(canvas.getPageNumber()))

    tai_lieu = SimpleDocTemplate(str(tep_ra), pagesize=kho, leftMargin=3 * cm, rightMargin=2 * cm,
                                 topMargin=2 * cm, bottomMargin=2 * cm)
    tai_lieu.build(truyen or [Spacer(1, 1)], onFirstPage=so_trang, onLaterPages=so_trang)
    return tep_ra


# ── Markdown -> XLSX ─────────────────────────────────────────────────────

_SO_NGUYEN = re.compile(r"^-?\d+$")
_SO_VN = re.compile(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$|^-?\d+,\d+$")
_PHAN_TRAM = re.compile(r"^-?\d+([.,]\d+)?\s*%$")
_GIONG_CONG_THUC = ("=", "+", "-", "@")   # nội dung lấy từ tài liệu ngoài không được chạy như công thức
_NGAY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _la_so(text: str) -> bool:
    t = _chu_tran(text).strip()
    return bool(t) and bool(_SO_NGUYEN.match(t) or _SO_VN.match(t) or _PHAN_TRAM.match(t))


def _gia_tri_o(text: str) -> tuple[Any, str | None]:
    """Đổi chữ trong ô thành số/ngày nếu chắc chắn; trả về (giá trị, định dạng số)."""
    t = _chu_tran(text).strip()
    if _SO_NGUYEN.match(t) and not (len(t) > 1 and t.lstrip("-").startswith("0")) and len(t) < 16:
        return int(t), "#,##0"
    if _SO_VN.match(t):
        so = float(t.replace(".", "").replace(",", "."))
        return (int(so), "#,##0") if "," not in t else (so, "#,##0.00")
    if _PHAN_TRAM.match(t):
        return float(t.rstrip("% ").replace(",", ".")) / 100, "0.0%"
    m = _NGAY.match(t)
    if m:
        try:
            return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))), "DD/MM/YYYY"
        except ValueError:
            pass
    return t, None


def md_sang_xlsx(md: str, tep_ra: Path | str) -> Path:
    """Mỗi bảng Markdown thành một sheet; tên sheet lấy theo tiêu đề gần nhất phía trên bảng."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    tep_ra = Path(tep_ra)
    _, md = tach_cau_hinh(md)
    wb = Workbook()
    wb.remove(wb.active)
    vien = Border(*(Side(style="thin"),) * 4)
    nen = PatternFill("solid", fgColor="D9E1F2")
    tieu_de_gan_nhat, da_dung = "", set()

    for k in phan_tich(md):
        if k.loai == "tieu_de":
            tieu_de_gan_nhat = _chu_tran(k.text)
            continue
        if k.loai != "bang":
            continue
        ten = re.sub(r"[\[\]:*?/\\]", " ", tieu_de_gan_nhat or f"Bảng {len(wb.worksheets) + 1}").strip()[:28] or "Bảng"
        goc, n = ten, 2
        while ten.lower() in da_dung:
            ten = f"{goc[:25]} ({n})"
            n += 1
        da_dung.add(ten.lower())
        ws = wb.create_sheet(ten)
        for r, hang in enumerate(k.hang, 1):
            for c, chu in enumerate(hang, 1):
                o = ws.cell(row=r, column=c)
                o.border = vien
                if r == 1:
                    o.value = _chu_tran(chu)
                    o.font = Font(name="Times New Roman", size=12, bold=True)
                    o.fill = nen
                    o.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                else:
                    o.value, dinh_dang = _gia_tri_o(chu.replace("<br>", "\n"))
                    o.font = Font(name="Times New Roman", size=12)
                    o.alignment = Alignment(vertical="top", wrap_text=True)
                    if dinh_dang:
                        o.number_format = dinh_dang
                if isinstance(o.value, str) and o.value.startswith(_GIONG_CONG_THUC):
                    o.data_type = "s"        # openpyxl coi chữ bắt đầu bằng "=" là công thức
                    o.quotePrefix = True     # như gõ dấu ' ở đầu: sửa ô trong Excel vẫn là chữ
        for c in range(1, len(k.hang[0]) + 1):
            dai = max(len(_chu_tran(h[c - 1])) for h in k.hang)
            ws.column_dimensions[get_column_letter(c)].width = min(max(dai + 2, 8), 60)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True

    if not wb.worksheets:
        raise ValueError("File Markdown không có bảng nào để xuất sang Excel.")
    tep_ra.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(tep_ra))
    return tep_ra
