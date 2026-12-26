"""Khung HTML/JS của các trang ảnh hiện trường. Phần đọc dữ liệu và ghi file nằm ở anh_hien_truong.py.

Tên thư mục, tên file, chú thích là dữ liệu bên ngoài: nhúng vào <script> phải qua _json_for_script(),
chèn vào innerHTML phải qua escHtml().
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

_JS_ESC_HTML = """function escHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
}"""
_KY_TU_SCRIPT = {ord(c): f"\\u{ord(c):04x}" for c in "<>&\u2028\u2029"}


def _json_for_script(du_lieu: Any) -> str:
    """JSON nhúng thẳng vào <script>: không thể đóng thẻ sớm bằng '</script>'."""
    return json.dumps(du_lieu, ensure_ascii=False).translate(_KY_TU_SCRIPT)


def trang_anh(
    ds_anh_chon: list[dict[str, Any]], tieu_de: str, dang_lam: list[dict[str, Any]], tong_anh_bo_nho: int,
) -> str:
    tom_tat_pl02 = "".join(
        f"<li><strong>[{html.escape(c['stt'])}]</strong> {html.escape(c['ten'])} "
        f"(Thực hiện kỳ này: {c['ky_nay']*100:.0f}%)</li>"
        for c in dang_lam
    ) or "<li>Theo dõi các hạng mục tổng tiến độ trong PL02_KL-TĐ.</li>"

    cac_o = []
    for a in ds_anh_chon:
        uri = a.get("uri") or Path(a["duong_dan"]).as_uri()
        chu_thich = html.escape(a.get("chu_thich", ""))
        cac_o.append(
            f'<div class="card">'
            f'  <div class="img-wrap"><img src="{uri}" alt="{chu_thich}"></div>'
            f'  <div class="caption">{chu_thich}</div>'
            f'</div>'
        )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{html.escape(tieu_de)}</title>
<style>
  body {{ font-family: "Times New Roman", serif; margin: 24px auto; max-width: 1000px; color: #111; }}
  h1 {{ font-size: 20px; text-align: center; margin-bottom: 4px; }}
  .sub {{ text-align: center; color: #555; font-size: 13px; margin-bottom: 16px; }}
  .pl02-box {{ background: #f6f8fa; border: 1px solid #d0d7de; padding: 10px 14px; margin-bottom: 18px; font-size: 14px; }}
  .pl02-box ul {{ margin: 6px 0 0 18px; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }}
  .card {{ border: 1px solid #333; padding: 8px; break-inside: avoid; }}
  .img-wrap {{ height: 240px; display: flex; align-items: center; justify-content: center; background: #fafafa; overflow: hidden; }}
  .img-wrap img {{ width: 100%; height: 100%; object-fit: cover; }}
  .caption {{ text-align: center; font-size: 13px; margin-top: 6px; font-weight: bold; }}
  .meta {{ text-align: center; font-size: 11px; color: #666; margin-top: 2px; }}
</style>
</head>
<body>
  <h1>{html.escape(tieu_de)}</h1>
  <div class="sub">Đã lập chỉ mục không OCR: <strong>{tong_anh_bo_nho}</strong> ảnh trong bộ nhớ | Đang xuất: <strong>{len(ds_anh_chon)}</strong> ảnh</div>
  <div class="pl02-box">
    <strong>Công việc đang thực hiện tham chiếu từ PL02_KL-TĐ:</strong>
    <ul>{tom_tat_pl02}</ul>
  </div>
  <div class="grid">
    {"".join(cac_o)}
  </div>
</body>
</html>
"""


def trang_duyet_nhan(du_lieu_js: list[dict[str, Any]], ds_chon_nhanh: list[str], thu_muc_list: list[str]) -> str:
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Duyệt & Gắn nhãn ảnh hiện trường (PL02 → PL05)</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 16px 24px; background: #f5f7fa; color: #1f2328; }}
  .toolbar {{ position: sticky; top: 0; z-index: 10; background: #fff; border: 1px solid #d0d7de; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }}
  select, input[type=text] {{ padding: 6px 8px; border: 1px solid #bbb; border-radius: 4px; font-size: 13px; }}
  button {{ padding: 7px 12px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; font-size: 13px; }}
  .btn-primary {{ background: #0969da; color: #fff; }}
  .btn-green {{ background: #1a7f37; color: #fff; }}
  .btn-gray {{ background: #eaeef2; color: #24292f; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 12px; }}
  .card {{ background: #fff; border: 1px solid #d0d7de; border-radius: 8px; padding: 10px; display: flex; flex-direction: column; gap: 6px; }}
  .card.selected {{ border: 2px solid #1a7f37; background: #f6ffed; }}
  .thumb {{ height: 185px; display: flex; align-items: center; justify-content: center; background: #f0f2f5; border-radius: 4px; overflow: hidden; }}
  .thumb img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
  .meta {{ font-size: 11px; color: #57606a; }}
  .row {{ display: flex; align-items: center; gap: 6px; font-size: 13px; }}
  .caption-input {{ width: 100%; box-sizing: border-box; }}
</style>
</head>
<body>
  <div class="toolbar">
    <strong>Duyệt ảnh ({len(du_lieu_js)} ảnh)</strong>
    <label>Thư mục:
      <select id="filterDir" onchange="render()">
        <option value="__ALL__">-- Tất cả ({len(du_lieu_js)}) --</option>
        {"".join(f'<option value="{html.escape(d)}">{html.escape(d)}</option>' for d in thu_muc_list)}
      </select>
    </label>
    <input type="text" id="searchBox" placeholder="Tìm theo mô tả..." oninput="render()" style="width:180px">
    <select id="batchWork" style="max-width:260px">
      <option value="">-- Chọn công việc PL02 / Kho chung --</option>
      {"".join(f'<option value="{html.escape(w)}">{html.escape(w)}</option>' for w in ds_chon_nhanh)}
    </select>
    <label style="font-size:13px;"><input type="checkbox" id="hideUsed" checked onchange="render()"> Ẩn ảnh đã dùng kỳ trước</label>
    <button class="btn-gray" onclick="applyBatch()">Gán cho nhóm đang lọc</button>
    <button class="btn-gray" onclick="toggleSelectVisible(true)">Chọn tất cả đang hiện</button>
    <button class="btn-gray" onclick="toggleSelectVisible(false)">Bỏ chọn đang hiện</button>
    <span id="countSel" style="font-size:13px;color:#1a7f37;font-weight:bold;"></span>
    <button class="btn-green" onclick="downloadJson()">Lưu file nhãn (.json)</button>
  </div>
  <div id="grid" class="grid"></div>
<script>
{_JS_ESC_HTML}
const ITEMS = {_json_for_script(du_lieu_js)};
const PL02_LIST = {_json_for_script(ds_chon_nhanh)};

function filtered() {{
  const dir = document.getElementById('filterDir').value;
  const q = document.getElementById('searchBox').value.toLowerCase().trim();
  const hideUsed = document.getElementById('hideUsed').checked;
  return ITEMS.filter(x => (!hideUsed || !(x.da_dung_o && x.da_dung_o.length)) && (dir === '__ALL__' || x.thu_muc_con === dir) && (!q || x.chu_thich.toLowerCase().includes(q) || x.thu_muc_con.toLowerCase().includes(q)));
}}

function updateCount() {{
  const n = ITEMS.filter(x => x.chon).length;
  document.getElementById('countSel').textContent = `Đã chọn vào PL05: ${{n}} ảnh`;
}}

function render() {{
  const list = filtered();
  const grid = document.getElementById('grid');
  const slice = list.slice(0, 120);
  grid.innerHTML = slice.map(x => `
    <div class="card ${{x.chon ? 'selected' : ''}}" id="card_${{x.idx}}">
      <div class="thumb"><img loading="lazy" src="${{escHtml(x.uri)}}" alt=""></div>
      <div class="meta">#${{x.idx}} | Thư mục: <b>${{escHtml(x.thu_muc_con)}}</b> ${{x.da_dung_o && x.da_dung_o.length ? `<span style="color:#cf222e;font-weight:bold;">| Đã dùng: ${{escHtml(x.da_dung_o.join(', '))}}</span>` : ''}}</div>
      <label class="row"><input type="checkbox" ${{x.chon ? 'checked' : ''}} ${{x.da_dung_o && x.da_dung_o.length ? 'disabled' : ''}} onchange="setCheck(${{x.idx}}, this.checked)"> Đưa vào PL05</label>
      <select onchange="setWork(${{x.idx}}, this.value)">
        <option value="">-- Đổi theo PL02 --</option>
        ${{PL02_LIST.map(w => `<option value="${{escHtml(w)}}" ${{x.hang_muc_pl02 === w ? 'selected' : ''}}>${{escHtml(w)}}</option>`).join('')}}
      </select>
      <input type="text" class="caption-input" value="${{escHtml(x.chu_thich)}}" onchange="setCaption(${{x.idx}}, this.value)">
    </div>
  `).join('') + (list.length > 120 ? `<div style="grid-column:1/-1;padding:12px;color:#666;">Đang hiện 120/${{list.length}} ảnh. Hãy lọc theo thư mục con ở trên để xem chi tiết từng nhóm.</div>` : '');
  updateCount();
}}

function byIdx(idx) {{ return ITEMS.find(x => x.idx === idx); }}
function setCheck(idx, v) {{ byIdx(idx).chon = v; document.getElementById('card_'+idx).classList.toggle('selected', v); updateCount(); }}
function setCaption(idx, v) {{ byIdx(idx).chu_thich = v; }}
function setWork(idx, v) {{
  if (!v) return;
  const item = byIdx(idx);
  item.hang_muc_pl02 = v;
  item.chu_thich = v.replace(/^\\[[^\\]]+\\]\\s*/, '').replace(/^===\\s*|\\s*===$/g, '');
  render();
}}
function applyBatch() {{
  const w = document.getElementById('batchWork').value;
  if (!w) return alert('Hãy chọn công việc PL02 hoặc Kho chung trước.');
  const clean = w.replace(/^\\[[^\\]]+\\]\\s*/, '').replace(/^===\\s*|\\s*===$/g, '');
  filtered().forEach(x => {{ x.hang_muc_pl02 = w; x.chu_thich = clean; }});
  render();
}}
function toggleSelectVisible(val) {{
  filtered().forEach(x => {{ if (!(x.da_dung_o && x.da_dung_o.length)) x.chon = val; }});
  render();
}}
function downloadJson() {{
  const out = {{
    ngay_xuat: new Date().toISOString(),
    anh: ITEMS.map(x => ({{ duong_dan: x.duong_dan, thu_muc_con: x.thu_muc_con, chu_thich: x.chu_thich, hang_muc_pl02: x.hang_muc_pl02, chon: x.chon }}))
  }};
  const blob = new Blob([JSON.stringify(out, null, 2)], {{ type: 'application/json;charset=utf-8' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'nhan_anh_da_duyet.json';
  a.click();
}}
render();
</script>
</body>
</html>
"""


def trang_kho_chu_thich(
    ds: list[dict[str, Any]],
    da_dung_list: list[dict[str, Any]],
    chi_muc_list: list[dict[str, Any]],
    chu_thich_so_xuong: list[str],
    cache_dir: Path,
    tep_kho: Path,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Quản lý Bộ nhớ đệm & Kho Chú Thích</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 18px auto; max-width: 1360px; background: #f5f7fa; color: #1f2328; }}
  .tabs {{ display: flex; gap: 8px; margin-bottom: 14px; flex-wrap: wrap; }}
  .tab-btn {{ padding: 9px 15px; border: 1px solid #d0d7de; background: #fff; border-radius: 7px; cursor: pointer; font-weight: bold; font-size: 13px; color: #24292f; }}
  .tab-btn.active {{ background: #0969da; color: #fff; border-color: #0969da; }}
  .tab-pane {{ display: none; }}
  .tab-pane.active {{ display: block; }}
  .panel {{ background: #fff; border: 1px solid #d0d7de; border-radius: 8px; padding: 14px 16px; margin-bottom: 14px; box-shadow: 0 1px 4px rgba(0,0,0,0.05); }}
  h1 {{ font-size: 20px; margin: 0 0 4px; }}
  .path {{ font-size: 12px; color: #57606a; word-break: break-all; }}
  .row {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 10px; }}
  input[type=text], select, textarea {{ padding: 7px 9px; border: 1px solid #bbb; border-radius: 5px; font-size: 13px; font-family: inherit; }}
  textarea {{ width: 100%; box-sizing: border-box; resize: vertical; }}
  button {{ padding: 7px 13px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; font-size: 13px; }}
  .btn-primary {{ background: #0969da; color: #fff; }}
  .btn-green {{ background: #1a7f37; color: #fff; }}
  .btn-red {{ background: #cf222e; color: #fff; padding: 5px 9px; font-size: 12px; }}
  .btn-gray {{ background: #eaeef2; color: #24292f; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; border: 1px solid #d0d7de; }}
  th, td {{ border-bottom: 1px solid #e5e7eb; padding: 8px 10px; text-align: left; font-size: 13px; vertical-align: middle; }}
  th {{ background: #f6f8fa; font-weight: bold; }}
  .badge {{ display: inline-block; padding: 2px 7px; border-radius: 12px; font-size: 11px; font-weight: bold; background: #ddf4ff; color: #0969da; margin: 1px; }}
  .thumb-mini {{ width: 240px; height: 180px; object-fit: contain; border-radius: 6px; border: 1px solid #d0d7de; background: #f0f2f5; cursor: zoom-in; display: block; }}
  .lightbox {{ display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.82); z-index: 999; align-items: center; justify-content: center; cursor: zoom-out; }}
  .lightbox img {{ max-width: 92vw; max-height: 92vh; border-radius: 6px; box-shadow: 0 8px 32px rgba(0,0,0,0.5); }}
</style>
</head>
<body>
  <div class="panel">
    <h1>Quản lý Bộ nhớ đệm & Kho Chú Thích Dùng Chung</h1>
    <div class="path">Thư mục cache: <code>{html.escape(str(cache_dir))}</code></div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('tab1', this)">1. Kho chú thích (<span id="cntT1">{len(ds)}</span>)</button>
    <button class="tab-btn" onclick="switchTab('tab2', this)">2. Ảnh đã dùng chống trùng kỳ (<span id="cntT2">{len(da_dung_list)}</span>)</button>
    <button class="tab-btn" onclick="switchTab('tab3', this)">3. Chỉ mục thư mục ảnh ({len(chi_muc_list)} thư mục)</button>
  </div>

  <div id="tab1" class="tab-pane active">
    <div class="panel">
      <div class="path">File dữ liệu: <code>{html.escape(str(tep_kho))}</code></div>
      <div class="row">
        <input type="text" id="newText" placeholder="Nhập chú thích mới..." style="flex:1;min-width:260px">
        <select id="newSrc">
          <option value="ngoai_pl02">Ngoài PL02</option>
          <option value="pl02">Từ PL02</option>
        </select>
        <input type="text" id="newDir" placeholder="Nhóm thư mục gợi ý (tùy chọn)" style="width:200px">
        <button class="btn-primary" onclick="addOne()">+ Thêm 1 chú thích</button>
      </div>
      <details style="margin-top:10px;">
        <summary style="cursor:pointer;font-size:13px;font-weight:bold;color:#0969da;">+ Nhập nhanh nhiều dòng cùng lúc</summary>
        <div style="margin-top:8px;">
          <textarea id="bulkText" rows="4" placeholder="Dán danh sách chú thích (mỗi dòng 1 câu)..."></textarea>
          <div class="row"><button class="btn-primary" onclick="addBulk()">Thêm tất cả các dòng trên</button></div>
        </div>
      </details>
    </div>
    <div class="panel">
      <div class="row" style="margin-top:0;">
        <input type="text" id="q" placeholder="Tìm nhanh chú thích..." oninput="renderKho()" style="width:240px">
        <select id="fSrc" onchange="renderKho()">
          <option value="ALL">-- Tất cả nguồn --</option>
          <option value="ngoai_pl02">Ngoài PL02</option>
          <option value="pl02">Từ PL02</option>
        </select>
        <span id="totalLbl" style="font-size:13px;font-weight:bold;color:#1a7f37;"></span>
        <span style="flex:1;"></span>
        <button class="btn-gray" onclick="loadFromFile()">Mở JSON khác</button>
        <button class="btn-green" onclick="saveKho()">Lưu kho_chu_thich.json</button>
      </div>
    </div>
    <table>
      <thead>
        <tr>
          <th style="width:42px">#</th>
          <th>Nội dung chú thích</th>
          <th style="width:120px">Nguồn</th>
          <th style="width:180px">Nhóm thư mục</th>
          <th style="width:65px">Lượt</th>
          <th style="width:65px">Xóa</th>
        </tr>
      </thead>
      <tbody id="tbodyKho"></tbody>
    </table>
  </div>

  <div id="tab2" class="tab-pane">
    <div class="panel">
      <div class="path">File dữ liệu: <code>{html.escape(str(cache_dir / 'anh_da_dung.json'))}</code></div>
      <div class="row">
        <input type="text" id="qUsed" placeholder="Tìm theo tên file, MD5, kỳ báo cáo..." oninput="renderUsed()" style="width:280px">
        <span id="usedLbl" style="font-size:13px;font-weight:bold;color:#0969da;"></span>
        <span style="flex:1;"></span>
        <button class="btn-green" onclick="saveUsed()">Lưu anh_da_dung.json</button>
      </div>
    </div>
    <table>
      <thead>
        <tr>
          <th style="width:42px">#</th>
          <th>Tên file ảnh</th>
          <th style="width:250px">Mã MD5</th>
          <th>Đã dùng trong kỳ báo cáo</th>
          <th style="width:150px">Cập nhật lúc</th>
          <th style="width:75px">Gỡ bỏ</th>
        </tr>
      </thead>
      <tbody id="tbodyUsed"></tbody>
    </table>
  </div>

  <div id="tab3" class="tab-pane">
    <datalist id="khoOptions"></datalist>
    <div class="panel">
      <div class="row" style="margin-top:0;">
        <select id="selIdx" onchange="onSelectIndexFile()" style="max-width:440px;flex:1;"></select>
        <select id="dirIdx" onchange="renderIdx()" style="max-width:220px;"></select>
        <input type="text" id="qIdx" placeholder="Tìm tên file, chú thích..." oninput="renderIdx()" style="width:200px">
      </div>
      <div class="row">
        <select id="batchIdxSel" onchange="if(this.value) document.getElementById('batchIdxCap').value = this.value" style="max-width:340px;flex:1;"></select>
        <input type="text" id="batchIdxCap" list="khoOptions" placeholder="Hoặc gõ chú thích mới để gán hàng loạt..." style="flex:1;min-width:220px">
        <button class="btn-primary" onclick="batchAssignIdx()">Gán hàng loạt đang lọc</button>
        <button class="btn-red" style="padding:7px 13px;font-size:13px;" onclick="batchClearIdx()">Xóa chú thích đang lọc</button>
      </div>
      <div class="row">
        <button class="btn-green" onclick="saveCurrentIdx()">Lưu file chi_muc_anh_*.json</button>
        <button class="btn-primary" onclick="saveNewKhoFromIdx()">Lưu các chú thích đã chọn thành kho mới (kho_chu_thich.json)</button>
      </div>
      <div id="idxInfo" class="path" style="margin-top:8px;"></div>
    </div>
    <table>
      <thead>
        <tr>
          <th style="width:42px">#</th>
          <th style="width:255px">Ảnh (bấm để phóng to)</th>
          <th style="width:150px">Thư mục con</th>
          <th style="width:190px">Tên file</th>
          <th>Chú thích đã gắn</th>
          <th style="width:90px">Kích thước</th>
        </tr>
      </thead>
      <tbody id="tbodyIdx"></tbody>
    </table>
  </div>

<script>
{_JS_ESC_HTML}
let DATA = {_json_for_script(ds)};
let USED = {_json_for_script(da_dung_list)};
const INDICES = {_json_for_script(chi_muc_list)};
let DROPDOWN_LIST = {_json_for_script(chu_thich_so_xuong)};

function switchTab(id, btn) {{
  document.querySelectorAll('.tab-pane').forEach(e => e.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(e => e.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}

function norm(s) {{
  return (s || '').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, ' ').trim();
}}

function addItem(text, nguon, dir) {{
  const ct = (text || '').trim();
  if (!ct) return false;
  const k = norm(ct);
  if (DATA.some(x => norm(x.noi_dung) === k)) return false;
  DATA.unshift({{
    noi_dung: ct,
    nguon: nguon || 'ngoai_pl02',
    thu_muc_mau: dir ? [dir.trim()] : [],
    so_lan_dung: 1,
    cap_nhat_luc: new Date().toLocaleString('vi-VN')
  }});
  return true;
}}

function addOne() {{
  const el = document.getElementById('newText');
  const src = document.getElementById('newSrc').value;
  const dir = document.getElementById('newDir').value;
  if (!el.value.trim()) return;
  if (!addItem(el.value, src, dir)) return alert('Chú thích này đã có trong kho.');
  el.value = '';
  document.getElementById('newDir').value = '';
  renderKho();
}}

function addBulk() {{
  const box = document.getElementById('bulkText');
  const lines = box.value.split(/\\r?\\n/).map(s => s.trim()).filter(Boolean);
  let added = 0;
  lines.forEach(l => {{ if (addItem(l, 'ngoai_pl02', '')) added++; }});
  box.value = '';
  alert(`Đã thêm ${{added}} chú thích mới (bỏ qua dòng trùng).`);
  renderKho();
}}

function removeAt(idx) {{ DATA.splice(idx, 1); renderKho(); }}
function removeUsed(idx) {{ USED.splice(idx, 1); renderUsed(); }}

function renderKho() {{
  const q = norm(document.getElementById('q').value);
  const fSrc = document.getElementById('fSrc').value;
  const rows = [];
  DATA.forEach((x, idx) => {{
    if (fSrc !== 'ALL' && x.nguon !== fSrc) return;
    if (q && !norm(x.noi_dung).includes(q) && !norm((x.thu_muc_mau || []).join(' ')).includes(q)) return;
    rows.push({{ x, idx }});
  }});
  document.getElementById('cntT1').textContent = DATA.length;
  document.getElementById('totalLbl').textContent = `Tổng: ${{DATA.length}} chú thích (đang hiện: ${{rows.length}})`;
  document.getElementById('tbodyKho').innerHTML = rows.map((r, n) => `
    <tr>
      <td>${{n + 1}}</td>
      <td><input type="text" style="width:100%;box-sizing:border-box;" value="${{escHtml(r.x.noi_dung)}}" onchange="DATA[${{r.idx}}].noi_dung = this.value"></td>
      <td>
        <select onchange="DATA[${{r.idx}}].nguon = this.value; renderKho();">
          <option value="ngoai_pl02" ${{r.x.nguon === 'ngoai_pl02' ? 'selected' : ''}}>Ngoài PL02</option>
          <option value="pl02" ${{r.x.nguon === 'pl02' ? 'selected' : ''}}>Từ PL02</option>
        </select>
      </td>
      <td><input type="text" style="width:100%;box-sizing:border-box;" value="${{escHtml((r.x.thu_muc_mau || []).join(', '))}}" onchange="DATA[${{r.idx}}].thu_muc_mau = this.value.split(',').map(s => s.trim()).filter(Boolean)"></td>
      <td style="text-align:center;">${{escHtml(r.x.so_lan_dung || 1)}}</td>
      <td><button class="btn-red" onclick="removeAt(${{r.idx}})">Xóa</button></td>
    </tr>
  `).join('');
}}

function renderUsed() {{
  const q = norm(document.getElementById('qUsed').value);
  const rows = [];
  USED.forEach((x, idx) => {{
    const hay = norm(`${{x.ten_file}} ${{x.md5}} ${{(x.ky_bao_cao || []).join(' ')}}`);
    if (q && !hay.includes(q)) return;
    rows.push({{ x, idx }});
  }});
  document.getElementById('cntT2').textContent = USED.length;
  document.getElementById('usedLbl').textContent = `Tổng: ${{USED.length}} ảnh đã ghi nhận (đang hiện: ${{rows.length}})`;
  document.getElementById('tbodyUsed').innerHTML = rows.map((r, n) => `
    <tr>
      <td>${{n + 1}}</td>
      <td>${{escHtml(r.x.ten_file)}}</td>
      <td><code>${{escHtml(r.x.md5)}}</code></td>
      <td>${{(r.x.ky_bao_cao || []).map(k => `<span class="badge">${{escHtml(k)}}</span>`).join(' ')}}</td>
      <td>${{escHtml(r.x.lan_cuoi)}}</td>
      <td><button class="btn-red" onclick="removeUsed(${{r.idx}})">Gỡ</button></td>
    </tr>
  `).join('');
}}

function initIdxSelect() {{
  const sel = document.getElementById('selIdx');
  sel.innerHTML = INDICES.map((d, i) => `<option value="${{i}}">${{escHtml(d.file_json)}} — ${{d.tong_so_anh}} ảnh (${{escHtml(d.thu_muc_goc)}})</option>`).join('');
  onSelectIndexFile();
}}

function syncKhoDatalist() {{
  DATA.forEach(x => {{
    if (x.nguon !== 'pl02' && x.noi_dung && !DROPDOWN_LIST.some(c => norm(c) === norm(x.noi_dung))) {{
      DROPDOWN_LIST.push(x.noi_dung.trim());
    }}
  }});
  document.getElementById('khoOptions').innerHTML = DROPDOWN_LIST.map(c => `<option value="${{escHtml(c)}}">`).join('');
  const bSel = document.getElementById('batchIdxSel');
  if (bSel) {{
    const cur = bSel.value;
    bSel.innerHTML = `<option value="">-- Chọn từ ${{DROPDOWN_LIST.length}} chú thích đã ghi (không gồm PL02) --</option>` +
      DROPDOWN_LIST.map(c => `<option value="${{escHtml(c)}}">${{escHtml(c)}}</option>`).join('');
    bSel.value = cur;
  }}
}}

function onSelectIndexFile() {{
  const i = parseInt(document.getElementById('selIdx').value || '0', 10);
  const d = INDICES[i];
  const dirSel = document.getElementById('dirIdx');
  if (!d) {{
    dirSel.innerHTML = '<option value="__ALL__">-- Tất cả --</option>';
    renderIdx();
    return;
  }}
  const dirs = Array.from(new Set(d.anh.map(a => a.thu_muc_con || '.'))).sort();
  dirSel.innerHTML = `<option value="__ALL__">-- Tất cả thư mục (${{d.anh.length}}) --</option>` +
    dirs.map(dir => `<option value="${{escHtml(dir)}}">${{escHtml(dir)}}</option>`).join('');
  renderIdx();
}}

function filteredIdxPairs() {{
  const i = parseInt(document.getElementById('selIdx').value || '0', 10);
  const d = INDICES[i];
  if (!d) return {{ d: null, pairs: [] }};
  const dir = document.getElementById('dirIdx').value;
  const q = norm(document.getElementById('qIdx').value);
  const pairs = [];
  d.anh.forEach((a, idx) => {{
    if (dir !== '__ALL__' && (a.thu_muc_con || '.') !== dir) return;
    if (q && !norm(`${{a.ten_file}} ${{a.thu_muc_con}} ${{a.chu_thich}}`).includes(q)) return;
    pairs.push({{ a, idx }});
  }});
  return {{ d, pairs }};
}}

function renderIdx() {{
  syncKhoDatalist();
  const {{ d, pairs }} = filteredIdxPairs();
  if (!d) {{
    document.getElementById('idxInfo').textContent = 'Chưa có file chi_muc_anh_*.json nào.';
    document.getElementById('tbodyIdx').innerHTML = '';
    return;
  }}
  d.co_chu_thich = d.anh.filter(a => (a.chu_thich || '').trim()).length;
  const slice = pairs.slice(0, 120);
  document.getElementById('idxInfo').innerHTML = `Thư mục gốc: <b>${{escHtml(d.thu_muc_goc)}}</b> | Đã gắn chú thích: <b>${{d.co_chu_thich}}/${{d.tong_so_anh}}</b> | Đang hiện: ${{slice.length}}/${{pairs.length}}`;
  document.getElementById('tbodyIdx').innerHTML = slice.map((p, n) => `
    <tr>
      <td>${{n + 1}}</td>
      <td>${{p.a.uri ? `<img class="thumb-mini" loading="lazy" src="${{escHtml(p.a.uri)}}" alt="" onclick="openZoom(this.src)">` : ''}}</td>
      <td>${{escHtml(p.a.thu_muc_con)}}</td>
      <td style="word-break:break-all;">${{escHtml(p.a.ten_file)}}</td>
      <td>
        <select style="width:100%;box-sizing:border-box;margin-bottom:4px;" onchange="if(this.value) setIdxCaption(${{p.idx}}, this.value, true)">
          <option value="">-- Chọn chú thích sổ xuống (${{DROPDOWN_LIST.length}} mẫu) --</option>
          ${{DROPDOWN_LIST.map(c => `<option value="${{escHtml(c)}}" ${{p.a.chu_thich === c ? 'selected' : ''}}>${{escHtml(c)}}</option>`).join('')}}
        </select>
        <input type="text" list="khoOptions" style="width:100%;box-sizing:border-box;" placeholder="Hoặc gõ chú thích mới..." value="${{escHtml(p.a.chu_thich)}}" onchange="setIdxCaption(${{p.idx}}, this.value, false)">
      </td>
      <td>${{escHtml(p.a.rong_px)}}x${{escHtml(p.a.cao_px)}}</td>
    </tr>
  `).join('');
}}

function setIdxCaption(idx, val, rerender) {{
  const i = parseInt(document.getElementById('selIdx').value || '0', 10);
  const d = INDICES[i];
  if (!d) return;
  const sach = val.trim();
  d.anh[idx].chu_thich = sach;
  if (sach) {{
    if (!DROPDOWN_LIST.some(c => norm(c) === norm(sach))) DROPDOWN_LIST.push(sach);
    addItem(sach, 'ngoai_pl02', d.anh[idx].thu_muc_con || '');
  }}
  renderKho();
  if (rerender) renderIdx();
  else {{
    d.co_chu_thich = d.anh.filter(a => (a.chu_thich || '').trim()).length;
    document.getElementById('idxInfo').innerHTML = `Thư mục gốc: <b>${{escHtml(d.thu_muc_goc)}}</b> | Đã gắn chú thích: <b>${{d.co_chu_thich}}/${{d.tong_so_anh}}</b>`;
  }}
}}

function saveNewKhoFromIdx() {{
  const i = parseInt(document.getElementById('selIdx').value || '0', 10);
  const d = INDICES[i];
  if (!d) return;
  const map = new Map();
  d.anh.forEach(a => {{
    const ct = (a.chu_thich || '').trim();
    if (!ct) return;
    const k = norm(ct);
    if (!map.has(k)) {{
      map.set(k, {{
        noi_dung: ct,
        nguon: 'ngoai_pl02',
        thu_muc_mau: a.thu_muc_con ? [a.thu_muc_con] : [],
        so_lan_dung: 1,
        cap_nhat_luc: new Date().toLocaleString('vi-VN')
      }});
    }} else {{
      const muc = map.get(k);
      muc.so_lan_dung += 1;
      if (a.thu_muc_con && !muc.thu_muc_mau.includes(a.thu_muc_con)) muc.thu_muc_mau.push(a.thu_muc_con);
    }}
  }});
  DATA = Array.from(map.values());
  renderKho();
  saveKho();
}}

function batchAssignIdx() {{
  const val = document.getElementById('batchIdxCap').value.trim();
  if (!val) return alert('Hãy nhập hoặc chọn chú thích trước.');
  const {{ d, pairs }} = filteredIdxPairs();
  if (!d || !pairs.length) return;
  pairs.forEach(p => {{ p.a.chu_thich = val; }});
  addItem(val, 'ngoai_pl02', document.getElementById('dirIdx').value === '__ALL__' ? '' : document.getElementById('dirIdx').value);
  renderKho();
  renderIdx();
  alert(`Đã gán chú thích cho ${{pairs.length}} ảnh. Nhớ bấm "Lưu file chi_muc_anh_*.json" (và lưu Tab 1 nếu muốn giữ vào kho chung).`);
}}

function batchClearIdx() {{
  const {{ d, pairs }} = filteredIdxPairs();
  if (!d || !pairs.length) return;
  if (!confirm(`Xóa sạch chú thích của ${{pairs.length}} ảnh đang lọc?`)) return;
  pairs.forEach(p => {{ p.a.chu_thich = ''; }});
  renderIdx();
}}

function saveCurrentIdx() {{
  const i = parseInt(document.getElementById('selIdx').value || '0', 10);
  const d = INDICES[i];
  if (!d) return;
  const anhSach = d.anh.map(a => {{
    const copy = Object.assign({{}}, a);
    delete copy.uri;
    return copy;
  }});
  const text = JSON.stringify({{
    thu_muc_goc: d.thu_muc_goc,
    cap_nhat_luc: new Date().toLocaleString('vi-VN'),
    tong_so_anh: anhSach.length,
    anh: anhSach
  }}, null, 2);
  saveJsonFile(d.file_json, text);
}}

async function saveJsonFile(filename, text) {{
  if (window.showSaveFilePicker) {{
    try {{
      const handle = await window.showSaveFilePicker({{
        suggestedName: filename,
        types: [{{ description: 'JSON', accept: {{ 'application/json': ['.json'] }} }}]
      }});
      const w = await handle.createWritable();
      await w.write(text);
      await w.close();
      alert(`Đã lưu xong ${{filename}}!`);
      return;
    }} catch (e) {{
      if (e.name === 'AbortError') return;
    }}
  }}
  const blob = new Blob([text], {{ type: 'application/json;charset=utf-8' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
}}

function saveKho() {{
  const text = JSON.stringify({{ cap_nhat_luc: new Date().toLocaleString('vi-VN'), tong_chu_thich: DATA.length, chu_thich: DATA }}, null, 2);
  saveJsonFile('kho_chu_thich.json', text);
}}

function saveUsed() {{
  const obj = {{}};
  USED.forEach(x => {{ if (x.md5) obj[x.md5] = {{ ten_file: x.ten_file, ky_bao_cao: x.ky_bao_cao || [], lan_cuoi: x.lan_cuoi || '' }}; }});
  const text = JSON.stringify({{ cap_nhat_luc: new Date().toLocaleString('vi-VN'), tong_anh_da_dung: Object.keys(obj).length, anh: obj }}, null, 2);
  saveJsonFile('anh_da_dung.json', text);
}}

function loadFromFile() {{
  const inp = document.createElement('input');
  inp.type = 'file';
  inp.accept = '.json';
  inp.onchange = async () => {{
    const f = inp.files[0];
    if (!f) return;
    const obj = JSON.parse(await f.text());
    DATA = Array.isArray(obj) ? obj : (obj.chu_thich || []);
    renderKho();
  }};
  inp.click();
}}

renderKho();
renderUsed();
initIdxSelect();
function openZoom(src) {{
  const lb = document.getElementById('lightbox');
  document.getElementById('lbImg').src = src;
  lb.style.display = 'flex';
}}
</script>
<div id="lightbox" class="lightbox" onclick="this.style.display='none'"><img id="lbImg" src="" alt=""></div>
</body>
</html>
"""
