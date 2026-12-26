"""Chuẩn hóa báo cáo định kỳ (.docx) và phụ lục (.xlsx) + xuất HTML trọn bộ."""

from __future__ import annotations

import base64
import html
import os
import re
import shutil
import zipfile
import xml.etree.ElementTree as ET
from collections import OrderedDict
from copy import copy
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import docx
import openpyxl

from .cau_hinh import doc_cau_hinh
from .van_phong import chay_com
from .xlsx_goc import TepXlsx

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"

_PAT_TONG_CONG = re.compile(r"tổng cộng\s+\d+\s+công tác", flags=re.IGNORECASE)
_PAT_TRIEN_KHAI = re.compile(r"triển khai\s+\d+\s+công tác", flags=re.IGNORECASE)
_PAT_TUAN_PREFIX = re.compile(r"^Tuần\s*\d+\s*:\s*", flags=re.IGNORECASE)
_PAT_NGAY = re.compile(r"\d{2}/\d{2}/\d{4}")
_CHU_NGAY = {"", "ngày", "nt", "nt ngày", "ngày nt", "nghiệm thu ngày", "ngày nghiệm thu"}
_PAT_BAN = re.compile(r"(.+?)(?:_v(\d+))?", flags=re.IGNORECASE)   # anh-bao-cao đặt tên _V1, _V2


@dataclass
class QuyTac:
    """Quy tắc riêng của công trình, khai ở mục bao_cao.chuan_hoa trong thong_tin_cong_trinh.yaml."""

    thay_so_hieu: list[tuple[str, str]] = field(default_factory=list)
    sua_hang_muc: list[tuple[str, str]] = field(default_factory=list)
    bo_duoi_hang_muc: list[str] = field(default_factory=list)


def _doc_quy_tac(cong_trinh: Path) -> QuyTac:
    ch = (doc_cau_hinh(cong_trinh).get("bao_cao") or {}).get("chuan_hoa") or {}

    def cap(khoa: str) -> list[tuple[str, str]]:
        ds = ch.get(khoa) or []
        if not isinstance(ds, list) or not all(isinstance(d, dict) and d.get("tim") and d.get("thay") is not None for d in ds):
            raise ValueError(f"Mục bao_cao.chuan_hoa.{khoa} trong thong_tin_cong_trinh.yaml phải là danh sách "
                             'dạng - {tim: "chữ cũ", thay: "chữ mới"}')
        return [(str(d["tim"]), str(d["thay"])) for d in ds]

    duoi = ch.get("bo_duoi_hang_muc") or []
    if not isinstance(duoi, list):
        raise ValueError("Mục bao_cao.chuan_hoa.bo_duoi_hang_muc trong thong_tin_cong_trinh.yaml phải là danh sách")
    return QuyTac(cap("thay_so_hieu"), cap("sua_hang_muc"), [str(d) for d in duoi if d])


def _tim_cong_trinh(tep: Path) -> Path | None:
    """Thư mục công trình chứa file: thư mục cha gần nhất có 00-thong-tin/thong_tin_cong_trinh.yaml."""
    return next((t for t in tep.resolve().parents if (t / "00-thong-tin" / "thong_tin_cong_trinh.yaml").exists()), None)


def _chuan_hoa_hang_muc(v: Any, quy_tac: QuyTac) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    s = re.sub(r"\s*\(Đợt\s*\d+\)\s*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s*/\s*", "/", s)
    for duoi in quy_tac.bo_duoi_hang_muc:
        s = re.sub(re.escape(duoi) + "$", "", s, flags=re.IGNORECASE).strip()
    for tim, thay in quy_tac.sua_hang_muc:
        s = s.replace(tim, thay)
    return s


def _tach_ghi_chu(gc: Any) -> tuple[list[datetime], list[str]]:
    """Tách cột Ghi chú của PL04 thành các ngày và phần chữ còn lại (số biên bản, lưu ý)."""
    ngay: list[datetime] = []
    phan: list[str] = []
    for p in re.split(r"\s+[–-]\s+|[;\n]|,\s*(?=BB\b)", _fmt_val(gc)):
        for m in _PAT_NGAY.findall(p):
            try:
                ngay.append(datetime.strptime(m, "%d/%m/%Y"))
            except ValueError:   # ngày gõ sai: giữ nguyên chữ để người dùng thấy
                phan.append(m)
        if _PAT_NGAY.sub("", p).strip(" ,.:–-()").lower() not in _CHU_NGAY:
            phan.append(p.strip())
    return ngay, phan


def _gop_ghi_chu(cac_gc: list[Any]) -> str:
    """Ghi chú của các dòng gộp thành một: 'BB 12, BB 15 – 01/06/2026 - 03/06/2026'."""
    if len(cac_gc) == 1:
        return _fmt_val(cac_gc[0]).strip()
    tach = [_tach_ghi_chu(gc) for gc in cac_gc]
    phan = list(dict.fromkeys(p for _, ds in tach for p in ds))
    bien_ban = [p for p in phan if re.match(r"BB\b", p)]
    ra = ([", ".join(bien_ban)] if bien_ban else []) + [p for p in phan if p not in bien_ban]
    ngay = sorted({n for ds, _ in tach for n in ds})
    if ngay:
        ra.append(" - ".join(dict.fromkeys((ngay[0].strftime("%d/%m/%Y"), ngay[-1].strftime("%d/%m/%Y")))))
    return " – ".join(ra)


def _gop_cong_tac_pl04(rows: list[tuple[Any, Any, Any, Any]], quy_tac: QuyTac) -> list[tuple[str, str, Any, str]]:
    grouped: OrderedDict[tuple[str, str], dict[str, Any]] = OrderedDict()
    for nd, hm, kq, gc in rows:
        nd_s = re.sub(r"\s+", " ", str(nd or "")).strip()
        hm_s = _chuan_hoa_hang_muc(hm, quy_tac)
        if not nd_s:
            continue
        key = (nd_s.lower(), hm_s.lower())
        if key not in grouped:
            grouped[key] = {"nd": nd_s, "hm": hm_s, "kq": kq or "✓", "gc": [gc]}
        else:
            grouped[key]["gc"].append(gc)

    return [(item["nd"], item["hm"], item["kq"], _gop_ghi_chu(item["gc"])) for item in grouped.values()]


def _replace_in_paragraph(p: Any, pat: re.Pattern[str], thay: str) -> bool:
    def repl(_: re.Match[str]) -> str:   # hàm chứ không phải chuỗi: chữ thay lấy từ cấu hình có thể chứa dấu \
        return thay

    if not pat.search(p.text):
        return False
    replaced = False
    for run in p.runs:
        if pat.search(run.text):
            run.text = pat.sub(repl, run.text)
            replaced = True
    if not replaced:
        new_text = pat.sub(repl, p.text)
        if p.runs:
            p.runs[0].text = new_text
            for r in p.runs[1:]:
                r.text = ""
        else:
            p.text = new_text
    return True


def _xu_ly_docx(fp: Path, ra: Path | None, quy_tac: QuyTac) -> list[str]:
    """Trả về các điểm cần sửa; có `ra` thì ghi bản đã sửa vào đó (trùng fp là sửa tại chỗ)."""
    notes: list[str] = []
    doc = docx.Document(str(fp))

    for tbl in doc.tables[:2]:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for tim, thay in quy_tac.thay_so_hieu:
                        if _replace_in_paragraph(p, re.compile(re.escape(tim)), thay):
                            notes.append(f"Sửa số hiệu {tim} -> {thay}")

    for p in doc.paragraphs:
        if "Đánh giá về khối lượng và tiến độ thực hiện:" in p.text:
            if _replace_in_paragraph(p, _PAT_TONG_CONG, "các công tác nghiệm thu"):
                notes.append("Mục 3.1a: bỏ 'tổng cộng <N> công tác' -> 'các công tác nghiệm thu'")
            elif _replace_in_paragraph(p, _PAT_TRIEN_KHAI, "triển khai các công tác nghiệm thu"):
                notes.append("Mục 3.1a: bỏ 'triển khai <N> công tác' -> 'triển khai các công tác nghiệm thu'")

    if notes and ra:
        doc.save(str(ra))
    return notes


def _xu_ly_xlsx(fp: Path, ra: Path | None, quy_tac: QuyTac) -> list[str]:
    """Như _xu_ly_docx, cho phụ lục Excel."""
    notes: list[str] = []
    with zipfile.ZipFile(fp) as z:
        has_rich = any("richData" in n for n in z.namelist())

    wb_ro = openpyxl.load_workbook(fp, data_only=True)
    pl05_tuan_cells: list[tuple[int, int, str]] = []
    if "PL05_Hình ảnh" in wb_ro.sheetnames:
        ws5 = wb_ro["PL05_Hình ảnh"]
        for r in range(8, ws5.max_row + 1):
            for c in range(1, ws5.max_column + 1):
                v = ws5.cell(r, c).value
                if isinstance(v, str) and _PAT_TUAN_PREFIX.match(v.strip()):
                    pl05_tuan_cells.append((r, c, _PAT_TUAN_PREFIX.sub("", v.strip()).strip()))

    orig_rows: list[tuple[Any, Any, Any, Any]] = []
    new_rows: list[tuple[str, str, Any, str]] = []
    pl04_needs_update = False
    if "PL04_NTCV" in wb_ro.sheetnames:
        ws4 = wb_ro["PL04_NTCV"]
        for r in range(10, ws4.max_row + 1):
            nd = ws4.cell(r, 2).value
            if nd is None or str(nd).strip() == "":
                continue
            orig_rows.append((nd, ws4.cell(r, 3).value, ws4.cell(r, 4).value, ws4.cell(r, 5).value))
        new_rows = _gop_cong_tac_pl04(orig_rows, quy_tac)
        if len(new_rows) != len(orig_rows):
            pl04_needs_update = True
        else:
            for o, n in zip(orig_rows, new_rows):
                if str(o[1] or "").strip() != n[1]:
                    pl04_needs_update = True
                    break
    wb_ro.close()

    if pl05_tuan_cells:
        notes.append(f"PL05_Hình ảnh: bỏ tiền tố 'Tuần X:' ({len(pl05_tuan_cells)} ô)")
    if pl04_needs_update:
        notes.append(f"PL04_NTCV: chuẩn hóa & gộp trùng ({len(orig_rows)} -> {len(new_rows)} dòng)")

    if ra is None or not notes:
        return notes

    if has_rich:
        def sua(excel: Any) -> None:
            excel.DisplayAlerts = False
            # không mở ReadOnly: bên dưới lưu lại chính file này. COM cần đường dẫn đầy đủ.
            wb_com = excel.Workbooks.Open(str(ra.resolve()), UpdateLinks=0)
            if pl05_tuan_cells:
                ws5_c = wb_com.Worksheets("PL05_Hình ảnh")
                for r, c, txt in pl05_tuan_cells:
                    ws5_c.Cells(r, c).Value = txt
            if pl04_needs_update:
                ws4_c = wb_com.Worksheets("PL04_NTCV")
                last_r = ws4_c.Cells(ws4_c.Rows.Count, 2).End(-4162).Row
                if last_r >= 10:
                    ws4_c.Range(f"A10:E{last_r}").ClearContents()
                    if last_r > 9 + len(new_rows):
                        ws4_c.Rows(f"{10 + len(new_rows)}:{last_r}").Delete()
                for idx, (nd, hm, kq, gc) in enumerate(new_rows, start=1):
                    rr = 9 + idx
                    ws4_c.Cells(rr, 1).Value = idx
                    ws4_c.Cells(rr, 2).Value = nd
                    ws4_c.Cells(rr, 3).Value = hm
                    ws4_c.Cells(rr, 4).Value = kq
                    ws4_c.Cells(rr, 5).Value = gc
            wb_com.Save()
            wb_com.Close(False)

        if ra != fp:
            shutil.copyfile(fp, ra)
        try:
            chay_com("Excel.Application", sua)
        except Exception:
            if ra != fp:
                ra.unlink(missing_ok=True)   # không để lại bản _vN chưa sửa mà trông như đã sửa
            raise
    else:
        wb = openpyxl.load_workbook(fp)
        if pl05_tuan_cells:
            ws5 = wb["PL05_Hình ảnh"]
            for r, c, txt in pl05_tuan_cells:
                ws5.cell(r, c).value = txt
        if pl04_needs_update:
            ws4 = wb["PL04_NTCV"]
            tmpl_styles = [
                (copy(ws4.cell(10, c).font), copy(ws4.cell(10, c).border), copy(ws4.cell(10, c).fill), copy(ws4.cell(10, c).alignment))
                for c in range(1, 6)
            ]
            old_max = ws4.max_row
            for r in range(10, old_max + 1):
                for c in range(1, 6):
                    ws4.cell(r, c).value = None
            if old_max > 9 + len(new_rows):
                ws4.delete_rows(10 + len(new_rows), old_max - (9 + len(new_rows)))
            for idx, (nd, hm, kq, gc) in enumerate(new_rows, start=1):
                rr = 9 + idx
                vals = [idx, nd, hm, kq, gc]
                for c in range(1, 6):
                    cell = ws4.cell(rr, c)
                    cell.value = vals[c - 1]
                    f, b, fl, al = tmpl_styles[c - 1]
                    cell.font = copy(f)
                    cell.border = copy(b)
                    cell.fill = copy(fl)
                    cell.alignment = copy(al)
        wb.save(ra)
        wb.close()
    return notes


def _fmt_val(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else f"{v:.4f}".rstrip("0").rstrip(".")
    return str(v)


def _cell_style(cell: Any) -> str:
    styles = []
    if cell.font and cell.font.bold:
        styles.append("font-weight:bold")
    if cell.font and cell.font.italic:
        styles.append("font-style:italic")
    if cell.alignment and cell.alignment.horizontal in ("center", "right", "left"):
        styles.append(f"text-align:{cell.alignment.horizontal}")
    fill = cell.fill
    if fill and fill.fill_type == "solid" and fill.start_color and fill.start_color.rgb:
        rgb = str(fill.start_color.rgb)
        if len(rgb) == 8 and rgb.startswith("FF") and rgb not in ("FFFFFFFF", "00000000"):
            styles.append(f"background:#{rgb[2:]}")
    return ";".join(styles)


def _render_table_sheet(ws: Any) -> str:
    skip: set[tuple[int, int]] = set()
    merges: dict[tuple[int, int], tuple[int, int]] = {}
    for rng in ws.merged_cells.ranges:
        merges[(rng.min_row, rng.min_col)] = (rng.max_row - rng.min_row + 1, rng.max_col - rng.min_col + 1)
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                if (r, c) != (rng.min_row, rng.min_col):
                    skip.add((r, c))

    max_r, max_c = ws.max_row, ws.max_column
    while max_r > 1 and not any(ws.cell(max_r, c).value is not None for c in range(1, max_c + 1)):
        max_r -= 1

    rows_html = []
    for r in range(1, max_r + 1):
        tds = []
        for c in range(1, max_c + 1):
            if (r, c) in skip:
                continue
            cell = ws.cell(r, c)
            val_esc = html.escape(_fmt_val(cell.value)).replace("\n", "<br>")
            attrs = []
            if (r, c) in merges:
                rs, cs = merges[(r, c)]
                if rs > 1:
                    attrs.append(f'rowspan="{rs}"')
                if cs > 1:
                    attrs.append(f'colspan="{cs}"')
            st = _cell_style(cell)
            if r <= 5:
                st = (st + ";" if st else "") + "border:none"
            if st:
                attrs.append(f'style="{st}"')
            attr_str = (" " + " ".join(attrs)) if attrs else ""
            tds.append(f"<td{attr_str}>{val_esc}</td>")
        rows_html.append("<tr>" + "".join(tds) + "</tr>")
    return '<div class="table-wrap"><table>\n' + "\n".join(rows_html) + "\n</table></div>"


def _mime_for(name: str) -> str:
    ext = Path(name).suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


def _extract_pl05_images(xlsx_path: Path, ws: Any) -> list[tuple[bytes, str, str]]:
    results: list[tuple[bytes, str, str]] = []
    with zipfile.ZipFile(xlsx_path) as z:
        names = set(z.namelist())
        wb_xml = ET.fromstring(z.read("xl/workbook.xml"))
        pl05_rid = None
        for s in wb_xml.findall(f".//{{{NS_MAIN}}}sheet"):
            if s.attrib.get("name") == "PL05_Hình ảnh":
                pl05_rid = s.attrib.get(f"{{{NS_REL}}}id")
                break
        wb_rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        sheet_target = None
        for rel in wb_rels:
            if rel.attrib.get("Id") == pl05_rid:
                t = rel.attrib["Target"]
                sheet_target = t.lstrip("/") if t.startswith("/") else "xl/" + t.lstrip("/")
                break
        if not sheet_target:
            return results

        sheet_rels_path = str(Path(sheet_target).parent / "_rels" / (Path(sheet_target).name + ".rels")).replace("\\", "/")
        drawing_path = None
        if sheet_rels_path in names:
            srels = ET.fromstring(z.read(sheet_rels_path))
            for rel in srels:
                if rel.attrib.get("Type", "").endswith("/drawing"):
                    t = rel.attrib["Target"]
                    drawing_path = t.lstrip("/") if t.startswith("/") else os.path.normpath(os.path.join(os.path.dirname(sheet_target), t)).replace("\\", "/")
                    break

        if drawing_path and drawing_path in names:
            drels_path = str(Path(drawing_path).parent / "_rels" / (Path(drawing_path).name + ".rels")).replace("\\", "/")
            rid_to_media: dict[str, str] = {}
            if drels_path in names:
                for rel in ET.fromstring(z.read(drels_path)):
                    t = rel.attrib["Target"]
                    mpath = t.lstrip("/") if t.startswith("/") else os.path.normpath(os.path.join(os.path.dirname(drawing_path), t)).replace("\\", "/")
                    rid_to_media[rel.attrib["Id"]] = mpath
            d_xml = ET.fromstring(z.read(drawing_path))
            anchors = []
            for tag in ("twoCellAnchor", "oneCellAnchor"):
                for anc in d_xml.findall(f"{{{NS_XDR}}}{tag}"):
                    frm = anc.find(f"{{{NS_XDR}}}from")
                    if frm is None:
                        continue
                    row = int(frm.find(f"{{{NS_XDR}}}row").text) + 1  # type: ignore
                    col = int(frm.find(f"{{{NS_XDR}}}col").text) + 1  # type: ignore
                    blip = anc.find(f".//{{{NS_A}}}blip")
                    if blip is None:
                        continue
                    mpath = rid_to_media.get(blip.attrib.get(f"{{{NS_REL}}}embed", ""))
                    if mpath and mpath in names:
                        anchors.append((row, col, mpath))
            anchors.sort(key=lambda x: (x[0], x[1]))
            for row, col, mpath in anchors:
                cap = ""
                for rr in (row + 1, row + 2, row):
                    v = ws.cell(rr, col).value
                    if isinstance(v, str) and v.strip() and not v.startswith("#"):
                        cap = v.strip()
                        break
                results.append((z.read(mpath), _mime_for(mpath), cap))

        elif "xl/richData/richValueRel.xml" in names:
            with TepXlsx(xlsx_path) as x:
                for hang in ws.iter_rows():
                    for o in hang:
                        try:
                            mpath = x.anh_trong_o(ws.title, o.coordinate)
                        except (IndexError, KeyError, ValueError):   # ô lỗi, không phải ảnh
                            continue
                        if mpath and mpath in names:
                            v = ws.cell(o.row + 1, o.column).value
                            cap = v.strip() if isinstance(v, str) and not v.startswith("#") else ""
                            results.append((z.read(mpath), _mime_for(mpath), cap))
    return results


def xuat_html_phu_luc(xlsx_path: Path, html_path: Path | None = None) -> tuple[Path, int]:
    out_html = html_path or xlsx_path.with_suffix(".html")
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    buttons = []
    sections = []
    img_count = 0
    for i, sname in enumerate(wb.sheetnames):
        ws = wb[sname]
        active_cls = " active" if i == 0 else ""
        buttons.append(f'<button class="tab-btn{active_cls}" onclick="showTab(\'tab_{i}\', this)">{html.escape(sname)}</button>')
        if sname == "PL05_Hình ảnh":
            imgs = _extract_pl05_images(xlsx_path, ws)
            img_count = len(imgs)
            sub = _fmt_val(ws.cell(3, 1).value)
            cards = [
                f'<div class="card"><div class="img-wrap"><img src="data:{mime};base64,{base64.b64encode(b).decode("ascii")}" alt="{html.escape(cap)}"></div><div class="caption">{html.escape(cap)}</div></div>'
                for b, mime, cap in imgs
            ]
            body = f'<div class="pl05-head"><h2>Phụ lục 05. HÌNH ẢNH THI CÔNG</h2><div class="sub">{html.escape(sub)}</div></div>\n<div class="grid">\n' + "\n".join(cards) + "\n</div>"
        else:
            body = _render_table_sheet(ws)
        sections.append(f'<section id="tab_{i}" class="sheet-sec{active_cls}">{body}</section>')
    wb.close()

    title = xlsx_path.stem
    html_doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Times New Roman", serif; margin: 0; background: #f3f4f6; color: #111; }}
  .topbar {{ position: sticky; top: 0; z-index: 20; background: #1e293b; color: #fff; padding: 10px 18px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; box-shadow: 0 2px 6px rgba(0,0,0,.18); }}
  .brand {{ font-weight: bold; margin-right: 12px; font-size: 15px; }}
  .tab-btn {{ background: #334155; color: #e2e8f0; border: none; padding: 7px 12px; border-radius: 5px; cursor: pointer; font-family: inherit; font-size: 14px; }}
  .tab-btn:hover {{ background: #475569; }}
  .tab-btn.active {{ background: #2563eb; color: #fff; font-weight: bold; }}
  .container {{ max-width: 1280px; margin: 18px auto; padding: 0 16px 32px; }}
  .sheet-sec {{ display: none; background: #fff; padding: 20px; border-radius: 6px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
  .sheet-sec.active {{ display: block; }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
  td {{ border: 1px solid #94a3b8; padding: 5px 7px; vertical-align: middle; line-height: 1.35; }}
  .pl05-head h2 {{ text-align: center; margin: 0 0 4px; font-size: 20px; }}
  .sub {{ text-align: center; color: #475569; font-size: 14px; margin-bottom: 12px; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }}
  .card {{ border: 1px solid #334155; padding: 8px; break-inside: avoid; background: #fff; }}
  .img-wrap {{ height: 260px; display: flex; align-items: center; justify-content: center; background: #fafafa; overflow: hidden; }}
  .img-wrap img {{ width: 100%; height: 100%; object-fit: contain; }}
  .caption {{ text-align: center; font-size: 14px; margin-top: 8px; font-weight: bold; line-height: 1.35; }}
  @media print {{
    .topbar {{ display: none; }}
    body {{ background: #fff; }}
    .container {{ max-width: none; margin: 0; padding: 0; }}
    .sheet-sec {{ display: block !important; box-shadow: none; page-break-after: always; padding: 8mm; }}
  }}
</style>
</head>
<body>
  <div class="topbar">
    <span class="brand">{html.escape(title)}</span>
    {"".join(buttons)}
    <button class="tab-btn" onclick="showAll(this)">Xem tất cả</button>
  </div>
  <div class="container">
    {"".join(sections)}
  </div>
<script>
function showTab(id, btn) {{
  document.querySelectorAll('.sheet-sec').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  if (btn) btn.classList.add('active');
}}
function showAll(btn) {{
  document.querySelectorAll('.sheet-sec').forEach(s => s.classList.add('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
}}
</script>
</body>
</html>
"""
    out_html.write_text(html_doc, encoding="utf-8")
    return out_html, img_count


def _la_bao_cao_tuan(fp: Path) -> bool:
    return any("báo cáo tuần" in p.lower() for p in fp.parts)


def _tach_ban(fp: Path) -> tuple[str, int]:
    """'x_v3.docx' -> ('x', 3); 'x.docx' -> ('x', 0)."""
    goc, so = _PAT_BAN.fullmatch(fp.stem).groups()
    return goc, int(so or 0)


def _ban_ke_tiep(fp: Path) -> Path:
    goc, so = _tach_ban(fp)
    so = max(so, 1)   # file không hậu tố là bản thứ nhất, bản sửa đầu tiên là _v2
    while True:
        so += 1
        ra = fp.with_name(f"{goc}_v{so}{fp.suffix}")
        if not ra.exists():
            return ra


def _cac_tep(root: Path) -> list[Path]:
    """Các file .docx/.xlsx cần xét. Báo cáo có nhiều bản (_v2, _v3…) thì chỉ lấy bản mới nhất, để chạy lại
    lệnh không sinh thêm bản mới từ bản cũ."""
    ket_qua = []
    for dirpath, thu_muc_con, filenames in os.walk(root):
        thu_muc_con[:] = sorted(d for d in thu_muc_con if d != "sao-luu")
        moi_nhat: dict[tuple[str, str], Path] = {}
        for f in sorted(filenames):
            fp = Path(dirpath) / f
            if f.startswith("~$") or fp.suffix.lower() not in (".docx", ".xlsx"):
                continue
            goc, so = _tach_ban(fp)
            khoa = (goc.lower(), fp.suffix.lower())
            if khoa not in moi_nhat or so > _tach_ban(moi_nhat[khoa])[1]:
                moi_nhat[khoa] = fp
        ket_qua += moi_nhat.values()
    return ket_qua


def chuan_hoa_thu_muc(
    thu_muc: str | Path,
    chi_kiem_tra: bool = False,
    xuat_html: bool = False,
    gom_tuan: bool = False,
    ghi_de: bool = False,
) -> list[str]:
    """Chuẩn hóa báo cáo trong thư mục. Mặc định ghi bản mới _vN cạnh file cũ; ghi_de=True thì sửa tại chỗ."""
    root = Path(thu_muc)
    if not root.exists():
        raise FileNotFoundError(f"Không thấy thư mục: {root}")
    cac_tep = _cac_tep(root)
    if ghi_de and not chi_kiem_tra and any("01-dau-vao" in fp.resolve().parts for fp in cac_tep):
        raise ValueError("Không sửa tại chỗ file trong 01-dau-vao (dữ liệu gốc). Bỏ --ghi-de để xuất bản _v2, "
                         "hoặc chỉ định thư mục 04-bao-cao.")
    quy_tac: dict[Path | None, QuyTac] = {None: QuyTac()}
    logs: list[str] = []
    for fp in cac_tep:
        ct = _tim_cong_trinh(fp)
        if ct not in quy_tac:
            quy_tac[ct] = _doc_quy_tac(ct)
        ra = None if chi_kiem_tra else fp if ghi_de else _ban_ke_tiep(fp)
        la_docx = fp.suffix.lower() == ".docx"
        notes = (_xu_ly_docx if la_docx else _xu_ly_xlsx)(fp, ra, quy_tac[ct])
        ban_moi = ra if notes and ra else fp
        if notes:
            ten_ra = f" -> {ban_moi.name}" if ban_moi != fp else ""
            logs.append(f"[{'DOCX' if la_docx else 'XLSX'}] {fp.relative_to(root)}{ten_ra}: " + "; ".join(notes))
        if not la_docx and xuat_html and not chi_kiem_tra and (gom_tuan or not _la_bao_cao_tuan(fp)):
            hp, cnt = xuat_html_phu_luc(ban_moi)
            logs.append(f"[HTML] {hp.relative_to(root)} ({cnt} ảnh)")
    return logs
