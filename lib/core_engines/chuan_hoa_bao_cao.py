"""Chuẩn hóa báo cáo định kỳ (.docx) và phụ lục (.xlsx) + xuất HTML trọn bộ."""

from __future__ import annotations

import base64
import html
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import OrderedDict
from copy import copy
from datetime import date, datetime
from pathlib import Path
from typing import Any

import docx
import openpyxl

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_RD = "http://schemas.microsoft.com/office/spreadsheetml/2017/richdata"

_PAT_TONG_CONG = re.compile(r"tổng cộng\s+\d+\s+công tác", flags=re.IGNORECASE)
_PAT_TRIEN_KHAI = re.compile(r"triển khai\s+\d+\s+công tác", flags=re.IGNORECASE)
_PAT_NCV = re.compile(r"(\d+(?:\.\d+)?)/2025/NCV/IBST/BCT")
_PAT_TUAN_PREFIX = re.compile(r"^Tuần\s*\d+\s*:\s*", flags=re.IGNORECASE)


def _chuan_hoa_hang_muc(v: Any) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    s = re.sub(r"\s*\(Đợt\s*\d+\)\s*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"/Cọc BTCT 25x25cm$", "", s, flags=re.IGNORECASE)
    s = s.replace("Sân đường xung quang nhà là việc BTL", "Sân đường xung quanh nhà làm việc BTL")
    s = re.sub(r"\s*/\s*", "/", s)
    return s


def _gop_cong_tac_pl04(rows: list[tuple[Any, Any, Any, Any]]) -> list[tuple[str, str, Any, str]]:
    grouped: OrderedDict[tuple[str, str], dict[str, Any]] = OrderedDict()
    for nd, hm, kq, gc in rows:
        nd_s = re.sub(r"\s+", " ", str(nd or "")).strip()
        hm_s = _chuan_hoa_hang_muc(hm)
        if not nd_s:
            continue
        key = (nd_s.lower(), hm_s.lower())
        dates: list[datetime] = []
        for m in re.findall(r"(\d{2}/\d{2}/\d{4})", str(gc or "")):
            dates.append(datetime.strptime(m, "%d/%m/%Y"))
        if key not in grouped:
            grouped[key] = {"nd": nd_s, "hm": hm_s, "kq": kq or "✓", "dates": dates}
        else:
            grouped[key]["dates"].extend(dates)

    out: list[tuple[str, str, Any, str]] = []
    for item in grouped.values():
        ds = sorted(set(item["dates"]))
        if not ds:
            gc_str = ""
        elif len(ds) == 1:
            gc_str = ds[0].strftime("%d/%m/%Y")
        else:
            gc_str = f"{ds[0].strftime('%d/%m/%Y')} - {ds[-1].strftime('%d/%m/%Y')}"
        out.append((item["nd"], item["hm"], item["kq"], gc_str))
    return out


def _replace_in_paragraph(p: Any, pat: re.Pattern[str], repl: str) -> bool:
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


def _xu_ly_docx(fp: Path, chi_kiem_tra: bool) -> list[str]:
    notes: list[str] = []
    doc = docx.Document(str(fp))
    changed = False

    for tbl in doc.tables[:2]:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    if _PAT_NCV.search(p.text):
                        notes.append("Sửa số hiệu /2025/NCV/ -> /2026/SCHGĐ2/")
                        if not chi_kiem_tra:
                            _replace_in_paragraph(p, _PAT_NCV, r"\1/2026/SCHGĐ2/IBST/BCT")
                            changed = True

    for p in doc.paragraphs:
        if "Đánh giá về khối lượng và tiến độ thực hiện:" in p.text:
            if _PAT_TONG_CONG.search(p.text):
                notes.append("Mục 3.1a: bỏ 'tổng cộng <N> công tác' -> 'các công tác nghiệm thu'")
                if not chi_kiem_tra:
                    _replace_in_paragraph(p, _PAT_TONG_CONG, "các công tác nghiệm thu")
                    changed = True
            elif _PAT_TRIEN_KHAI.search(p.text):
                notes.append("Mục 3.1a: bỏ 'triển khai <N> công tác' -> 'triển khai các công tác nghiệm thu'")
                if not chi_kiem_tra:
                    _replace_in_paragraph(p, _PAT_TRIEN_KHAI, "triển khai các công tác nghiệm thu")
                    changed = True

    if changed and not chi_kiem_tra:
        doc.save(str(fp))
    return notes


def _xu_ly_xlsx(fp: Path, chi_kiem_tra: bool) -> list[str]:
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
        new_rows = _gop_cong_tac_pl04(orig_rows)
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

    if chi_kiem_tra or (not pl05_tuan_cells and not pl04_needs_update):
        return notes

    if has_rich:
        import win32com.client as win32  # type: ignore

        excel = win32.DispatchEx("Excel.Application")
        excel.Visible = False
        excel.DisplayAlerts = False
        try:
            wb_com = excel.Workbooks.Open(str(fp))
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
        finally:
            excel.Quit()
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
        wb.save(fp)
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
            rid_to_media = {}
            for rel in ET.fromstring(z.read("xl/richData/_rels/richValueRel.xml.rels")):
                t = rel.attrib["Target"]
                mpath = t.lstrip("/") if t.startswith("/") else os.path.normpath(os.path.join("xl/richData", t)).replace("\\", "/")
                rid_to_media[rel.attrib["Id"]] = mpath
            rel_idx_to_media = [
                rid_to_media.get(r_el.attrib.get(f"{{{NS_REL}}}id", ""))
                for r_el in ET.fromstring(z.read("xl/richData/richValueRel.xml"))
            ]
            rv_to_media: list[str | None] = []
            for rv in ET.fromstring(z.read("xl/richData/rdrichvalue.xml")).findall(f"{{{NS_RD}}}rv"):
                vs = rv.findall(f"{{{NS_RD}}}v")
                mpath = None
                if vs and vs[0].text is not None:
                    idx = int(vs[0].text)
                    if 0 <= idx < len(rel_idx_to_media):
                        mpath = rel_idx_to_media[idx]
                rv_to_media.append(mpath)

            s_xml = ET.fromstring(z.read(sheet_target))
            vm_cells = []
            for c_el in s_xml.findall(f".//{{{NS_MAIN}}}c"):
                vm = c_el.attrib.get("vm")
                ref = c_el.attrib.get("r", "")
                if vm and ref:
                    m = re.match(r"([A-Z]+)(\d+)", ref)
                    if m:
                        col_num = openpyxl.utils.column_index_from_string(m.group(1))
                        vm_idx = int(vm) - 1
                        if 0 <= vm_idx < len(rv_to_media) and rv_to_media[vm_idx]:
                            vm_cells.append((int(m.group(2)), col_num, rv_to_media[vm_idx]))
            vm_cells.sort(key=lambda x: (x[0], x[1]))
            for row, col, mpath in vm_cells:
                if mpath and mpath in names:
                    v = ws.cell(row + 1, col).value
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


def chuan_hoa_thu_muc(
    thu_muc: str | Path,
    chi_kiem_tra: bool = False,
    xuat_html: bool = False,
    gom_tuan: bool = False,
) -> list[str]:
    root = Path(thu_muc)
    if not root.exists():
        raise FileNotFoundError(f"Không thấy thư mục: {root}")
    logs: list[str] = []
    for dirpath, _, filenames in os.walk(root):
        for f in sorted(filenames):
            if f.startswith("~$"):
                continue
            fp = Path(dirpath) / f
            rel = fp.relative_to(root)
            if f.lower().endswith(".docx"):
                notes = _xu_ly_docx(fp, chi_kiem_tra)
                if notes:
                    logs.append(f"[DOCX] {rel}: " + "; ".join(notes))
            elif f.lower().endswith(".xlsx"):
                notes = _xu_ly_xlsx(fp, chi_kiem_tra)
                if notes:
                    logs.append(f"[XLSX] {rel}: " + "; ".join(notes))
                if xuat_html and not chi_kiem_tra and (gom_tuan or not _la_bao_cao_tuan(fp)):
                    hp, cnt = xuat_html_phu_luc(fp)
                    logs.append(f"[HTML] {hp.relative_to(root)} ({cnt} ảnh)")
    return logs
