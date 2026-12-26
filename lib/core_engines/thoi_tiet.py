"""Lấy dữ liệu thời tiết theo địa chỉ công trình từ Open-Meteo (hỗ trợ cả hiện tại và lịch sử).

Dùng cho nhật ký công trình:
- Quy đổi theo 3 buổi: Sáng (06:00-11:00), Chiều (12:00-17:00), Tối (18:00-23:00).
- Khoảng nhiệt độ dạng ``24–29°C``.
- Có thể xuất ra Markdown hoặc điền trực tiếp vào các ô trống của file Excel nhật ký.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from openpyxl.utils import get_column_letter

from .bao_cao_tuan import doc_ngay
from .cau_hinh import doc_cau_hinh
from .nhat_ky import _ten_moi, doc_bang_nhat_ky, doc_ngay_o, tim_file_nhat_ky
from .xlsx_goc import TepXlsx

BUOI_GIO = {
    "sang": range(6, 12),
    "chieu": range(12, 18),
    "toi": range(18, 24),
}

MA_MUA_NHO = {51, 53, 55, 56, 57, 61, 66, 67, 80}
MA_MUA_VUA = {63, 81}
MA_MUA_TO = {65, 82}
MA_DONG = {95, 96, 99}
MA_SUONG_MU = {45, 48}


def _goi_json(url: str, timeout: int = 20) -> Any:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "xd-core-engines/3.0 (TVGS-XayDung)"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Không kết nối được dịch vụ thời tiết ({exc.reason}). Kiểm tra mạng rồi thử lại.") from exc


def _tach_dia_chi(dia_chi: str) -> list[str]:
    """Tạo danh sách truy vấn từ chi tiết đến tổng quát để tăng tỷ lệ tìm thấy tọa độ."""
    sach = re.sub(r"\s+", " ", dia_chi).strip()
    if not sach:
        return []
    phan = [p.strip() for p in sach.split(",") if p.strip()]
    ds = [sach]
    for i in range(1, len(phan)):
        cum = ", ".join(phan[i:])
        if cum not in ds:
            ds.append(cum)
    return ds


def _dms_sang_thap_phan(text: str) -> tuple[float, float] | None:
    """Chuyển tọa độ dạng DMS (vd: 21°01'42.0\"N 105°51'15.0\"E) sang (lat, lon)."""
    mau = re.compile(
        r"(\d+(?:\.\d+)?)\s*[°]\s*(\d+(?:\.\d+)?)\s*['′’]\s*(\d+(?:\.\d+)?)\s*[\"″”]?\s*([NSEW])",
        re.IGNORECASE,
    )
    matches = mau.findall(text)
    if len(matches) != 2:
        return None
    lat: float | None = None
    lon: float | None = None
    for d, m, s, huong in matches:
        val = float(d) + float(m) / 60.0 + float(s) / 3600.0
        h = huong.upper()
        if h in ("S", "W"):
            val = -val
        if h in ("N", "S"):
            lat = val
        else:
            lon = val
    if lat is not None and lon is not None:
        return lat, lon
    return None


def _doc_toa_do_yaml(gia_tri: Any) -> tuple[float, float] | None:
    if isinstance(gia_tri, (list, tuple)) and len(gia_tri) == 2:
        try:
            return float(gia_tri[0]), float(gia_tri[1])
        except (TypeError, ValueError):
            return None
    if isinstance(gia_tri, str):
        dms = _dms_sang_thap_phan(gia_tri)
        if dms is not None:
            return dms
        if "," in gia_tri:
            parts = [p.strip() for p in gia_tri.split(",")]
            if len(parts) == 2:
                try:
                    return float(parts[0]), float(parts[1])
                except ValueError:
                    return None
    return None


def tim_toa_do(dia_chi: str) -> tuple[float, float, str]:
    """Đổi địa chỉ sang (lat, lon, ten_dia_diem_khop) qua Open-Meteo Geocoding rồi fallback Nominatim."""
    for truy_van in _tach_dia_chi(dia_chi):
        q = urllib.parse.quote(truy_van)
        url = f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=vi&format=json"
        data = _goi_json(url)
        kq = data.get("results") or []
        if kq:
            r = kq[0]
            ten = ", ".join(x for x in (r.get("name"), r.get("admin1"), r.get("country")) if x)
            return float(r["latitude"]), float(r["longitude"]), ten

    for truy_van in _tach_dia_chi(dia_chi):
        q = urllib.parse.quote(truy_van)
        url = f"https://nominatim.openstreetmap.org/search?q={q}&format=json&limit=1"
        data = _goi_json(url)
        if data:
            r = data[0]
            return float(r["lat"]), float(r["lon"]), str(r.get("display_name") or truy_van)

    raise ValueError(
        f"Không xác định được tọa độ cho địa chỉ '{dia_chi}'. "
        "Kiểm tra lại `dia_diem` hoặc bổ sung `toa_do: [lat, lon]` trong thong_tin_cong_trinh.yaml."
    )


def _tai_khoang_open_meteo(url_goc: str, lat: float, lon: float, tu: date, den: date) -> dict[date, dict[int, tuple[float | None, int | None, float | None]]]:
    url = (
        f"{url_goc}?latitude={lat:.5f}&longitude={lon:.5f}"
        f"&hourly=temperature_2m,precipitation,weather_code"
        f"&timezone=Asia%2FHo_Chi_Minh&start_date={tu:%Y-%m-%d}&end_date={den:%Y-%m-%d}"
    )
    data = _goi_json(url)
    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    precs = hourly.get("precipitation") or []
    codes = hourly.get("weather_code") or []

    kq: dict[date, dict[int, tuple[float | None, int | None, float | None]]] = {}
    for i, ts in enumerate(times):
        dt = datetime.fromisoformat(ts)
        ngay = dt.date()
        t = temps[i] if i < len(temps) else None
        p = precs[i] if i < len(precs) else None
        c = codes[i] if i < len(codes) else None
        kq.setdefault(ngay, {})[dt.hour] = (t, int(c) if c is not None else None, float(p) if p is not None else None)
    return kq


def tai_du_lieu_gio(lat: float, lon: float, tu: date, den: date) -> dict[date, dict[int, tuple[float | None, int | None, float | None]]]:
    """Lấy dữ liệu theo giờ cho khoảng [tu, den], tự chọn forecast hoặc archive Open-Meteo."""
    if tu > den:
        raise ValueError(f"Ngày bắt đầu ({tu:%d/%m/%Y}) lớn hơn ngày kết thúc ({den:%d/%m/%Y}).")

    hom_nay = date.today()
    moc_gan = hom_nay - timedelta(days=60)
    moc_archive = hom_nay - timedelta(days=2)

    if tu >= moc_gan:
        try:
            return _tai_khoang_open_meteo("https://api.open-meteo.com/v1/forecast", lat, lon, tu, den)
        except RuntimeError:
            if den <= moc_archive:
                return _tai_khoang_open_meteo("https://archive-api.open-meteo.com/v1/archive", lat, lon, tu, den)
            raise

    kq: dict[date, dict[int, tuple[float | None, int | None, float | None]]] = {}
    den_cu = min(den, moc_archive)
    if tu <= den_cu:
        kq.update(_tai_khoang_open_meteo("https://archive-api.open-meteo.com/v1/archive", lat, lon, tu, den_cu))
    tu_moi = max(tu, den_cu + timedelta(days=1))
    if tu_moi <= den:
        kq.update(_tai_khoang_open_meteo("https://api.open-meteo.com/v1/forecast", lat, lon, tu_moi, den))
    return kq


def _dinh_dang_nhiet_do(temps: list[float]) -> str:
    if not temps:
        return ""
    t_min = round(min(temps))
    t_max = round(max(temps))
    return f"{t_min}°C" if t_min == t_max else f"{t_min}–{t_max}°C"


def _gop_khung_gio_mua(gio_mua: list[int]) -> str:
    if not gio_mua:
        return ""
    gio_mua = sorted(set(gio_mua))
    if len(gio_mua) >= 5:
        return ""
    cac_doan: list[tuple[int, int]] = []
    dau = cuoi = gio_mua[0]
    for g in gio_mua[1:]:
        if g == cuoi + 1:
            cuoi = g
        else:
            cac_doan.append((dau, cuoi))
            dau = cuoi = g
    cac_doan.append((dau, cuoi))
    nhan = [f"{a}h–{b + 1}h" for a, b in cac_doan]
    return f" ({', '.join(nhan)})"


def _mo_ta_buoi(gio_map: dict[int, tuple[float | None, int | None, float | None]], buoi: str) -> tuple[str, str]:
    khung = BUOI_GIO[buoi]
    temps: list[float] = []
    codes: list[int] = []
    gio_mua: list[int] = []
    max_prec = 0.0
    co_dong = False
    co_mua_to = False
    co_mua_vua = False

    for g in khung:
        if g not in gio_map:
            continue
        t, c, p = gio_map[g]
        if t is not None:
            temps.append(t)
        if c is not None:
            codes.append(c)
        prec = p or 0.0
        max_prec = max(max_prec, prec)
        la_mua = (c in MA_DONG | MA_MUA_TO | MA_MUA_VUA | MA_MUA_NHO) or prec >= 0.2
        if la_mua:
            gio_mua.append(g)
            if c in MA_DONG:
                co_dong = True
            elif c in MA_MUA_TO or prec >= 7.6:
                co_mua_to = True
            elif c in MA_MUA_VUA or prec >= 2.5:
                co_mua_vua = True

    nd = _dinh_dang_nhiet_do(temps)
    if gio_mua:
        if co_dong:
            muc = "Mưa dông"
        elif co_mua_to:
            muc = "Mưa to"
        elif co_mua_vua:
            muc = "Mưa vừa"
        else:
            muc = "Mưa nhỏ"
        return f"{muc}{_gop_khung_gio_mua(gio_mua)}", nd

    if not codes:
        return "", nd

    # Không mưa: chọn trạng thái phổ biến nhất
    pho_bien = Counter(codes).most_common(1)[0][0]
    if pho_bien == 0:
        tt = "Quang mây" if buoi == "toi" else "Nắng"
    elif pho_bien in (1, 2):
        tt = "Ít mây"
    elif pho_bien == 3:
        tt = "Nhiều mây"
    elif pho_bien in MA_SUONG_MU:
        tt = "Sương mù"
    else:
        tt = "Nhiều mây"
    return tt, nd


def tong_hop_ngay(gio_map: dict[int, tuple[float | None, int | None, float | None]]) -> dict[str, str]:
    sang, nd_sang = _mo_ta_buoi(gio_map, "sang")
    chieu, nd_chieu = _mo_ta_buoi(gio_map, "chieu")
    toi, nd_toi = _mo_ta_buoi(gio_map, "toi")
    return {
        "sang": sang,
        "nd_sang": nd_sang,
        "chieu": chieu,
        "nd_chieu": nd_chieu,
        "toi": toi,
        "nd_toi": nd_toi,
    }


def lay_thoi_tiet(
    cong_trinh: str | Path | None = None,
    dia_chi: str | None = None,
    tu: str | date | None = None,
    den: str | date | None = None,
    toa_do: str | tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Lấy thời tiết cho công trình, tọa độ hoặc địa chỉ bất kỳ trong khoảng [tu, den]."""
    d_tu = doc_ngay(tu) if isinstance(tu, str) else (tu or date.today())
    d_den = doc_ngay(den) if isinstance(den, str) else (den or d_tu)

    toa_do_chon: tuple[float, float] | None = _doc_toa_do_yaml(toa_do) if toa_do is not None else None
    if toa_do is not None and toa_do_chon is None:
        raise ValueError(f"Không đọc được tọa độ '{toa_do}'. Dùng dạng 'lat, lon' hoặc DMS (vd: 21°01'42.0\"N 105°51'15.0\"E).")

    ten_khop = ""
    dia_chi_dung = (dia_chi or "").strip()

    if cong_trinh:
        cfg = doc_cau_hinh(cong_trinh)
        ct = cfg.get("cong_trinh") or {}
        if not dia_chi_dung:
            dia_chi_dung = str(ct.get("dia_diem") or "").strip()
        if toa_do_chon is None:
            toa_do_chon = _doc_toa_do_yaml(ct.get("toa_do"))

    if toa_do_chon is None:
        if not dia_chi_dung:
            raise ValueError("Chưa có địa chỉ dự án. Điền `cong_trinh.dia_diem` trong thong_tin_cong_trinh.yaml hoặc truyền --dia-chi / --toa-do.")
        lat, lon, ten_khop = tim_toa_do(dia_chi_dung)
    else:
        lat, lon = toa_do_chon
        ten_khop = f"Tọa độ trực tiếp ({lat:.6f}, {lon:.6f})"

    gio_theo_ngay = tai_du_lieu_gio(lat, lon, d_tu, d_den)
    ket_qua: dict[date, dict[str, str]] = {}
    for i in range((d_den - d_tu).days + 1):
        n = d_tu + timedelta(days=i)
        if n in gio_theo_ngay:
            ket_qua[n] = tong_hop_ngay(gio_theo_ngay[n])

    return {
        "dia_chi": dia_chi_dung,
        "khop_toa_do": ten_khop,
        "lat": lat,
        "lon": lon,
        "nguon": "Open-Meteo",
        "ngay": ket_qua,
    }


def _sao_luu(tep: Path) -> Path:
    """Chép file vào thư mục sao-luu của công trình (không để cạnh nhật ký: ở đó chỉ được có một file nhật ký)."""
    goc = tep.parent.parent if tep.parent.name == "01-dau-vao" else tep.parent
    thu_muc = goc / "sao-luu"
    thu_muc.mkdir(exist_ok=True)
    ban_sao = _ten_moi(thu_muc / f"{tep.stem}_{datetime.now():%Y-%m-%d_%H%M%S}{tep.suffix}")
    shutil.copy2(tep, ban_sao)
    return ban_sao


def dien_excel_nhat_ky(tep_excel: Path, du_lieu: dict[date, dict[str, str]], ghi_de: bool = False) -> tuple[int, int]:
    """Điền thời tiết vào các ô trống (Sáng, NĐ sáng, Chiều, NĐ chiều, Tối, NĐ tối) trong file Excel nhật ký.

    Sửa tại chỗ, sau khi đã sao lưu. Ghi bằng TepXlsx vì openpyxl làm mất kết quả đã tính của các ô công thức.
    """
    tep = Path(tep_excel).resolve()
    sheet, cot, dong = doc_bang_nhat_ky(tep)
    so_o = 0
    ngay_da_dien = set()
    tam = tep.with_name(tep.name + ".tmp")
    with TepXlsx(tep) as x:
        for so, d in dong:
            tt = du_lieu.get(doc_ngay_o(d["ngay"]))
            if not tt:
                continue
            for k in ("sang", "nd_sang", "chieu", "nd_chieu", "toi", "nd_toi"):
                if k not in cot or not tt.get(k):
                    continue
                o = f"{get_column_letter(cot[k] + 1)}{so}"
                # ô công thức chưa có kết quả đọc ra trống nhưng không phải ô trống
                rong = str(d[k] if d[k] is not None else "").strip() == "" and not x.co_cong_thuc(sheet, o)
                if rong or ghi_de:
                    x.ghi(sheet, o, tt[k])
                    so_o += 1
                    ngay_da_dien.add(so)
        if not so_o:
            return 0, 0
        print(f"Đã sao lưu nhật ký trước khi điền: {_sao_luu(tep)}", file=sys.stderr)
        x.luu(tam)
    try:
        os.replace(tam, tep)
    except PermissionError as loi:   # đang mở trong Excel: báo đúng tên file nhật ký, không báo tên file tạm
        raise PermissionError(loi.errno, loi.strerror, str(tep)) from loi
    finally:
        tam.unlink(missing_ok=True)
    return len(ngay_da_dien), so_o


def dinh_dang_markdown(ket_qua: dict[str, Any]) -> str:
    dong = [
        f"Nguồn: {ket_qua['nguon']} | Vị trí: {ket_qua['khop_toa_do']} ({ket_qua['lat']:.4f}, {ket_qua['lon']:.4f})",
        "",
        "| Ngày | Sáng | NĐ sáng | Chiều | NĐ chiều | Tối | NĐ tối |",
        "|---|---|---|---|---|---|---|",
    ]
    for n in sorted(ket_qua["ngay"]):
        d = ket_qua["ngay"][n]
        dong.append(
            f"| {n:%d/%m/%Y} | {d['sang']} | {d['nd_sang']} | {d['chieu']} | {d['nd_chieu']} | {d['toi']} | {d['nd_toi']} |"
        )
    if len(ket_qua["ngay"]) == 1:
        n, d = next(iter(ket_qua["ngay"].items()))
        dong.extend([
            "",
            f"- **Thời tiết** ({n:%d/%m/%Y}): sáng {d['sang'].lower()} ({d['nd_sang']}), "
            f"chiều {d['chieu'].lower()} ({d['nd_chieu']}), tối {d['toi'].lower()} ({d['nd_toi']}) "
            f"*(tham khảo Open-Meteo khu vực)*",
        ])
    return "\n".join(dong)


_THU_VN = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")


def _lop_trang_thai(mo_ta: str) -> str:
    low = mo_ta.lower()
    if "dông" in low or "mưa to" in low:
        return "tt-mua-nang"
    if "mưa" in low:
        return "tt-mua"
    if "nắng" in low or "quang mây" in low:
        return "tt-nang"
    return "tt-may"


def dinh_dang_html(ket_qua: dict[str, Any], tieu_de: str | None = None) -> str:
    """Xuất bảng tổng hợp thời tiết 3 buổi sang tài liệu HTML hoàn chỉnh, sẵn sàng in A4."""
    ngay_sorted = sorted(ket_qua["ngay"])
    tu_str = f"{ngay_sorted[0]:%d/%m/%Y}" if ngay_sorted else ""
    den_str = f"{ngay_sorted[-1]:%d/%m/%Y}" if ngay_sorted else ""
    title = tieu_de or (
        f"Bảng tổng hợp thời tiết ({tu_str} – {den_str})" if tu_str and den_str else "Bảng tổng hợp thời tiết"
    )
    dia_chi_hien_thi = ket_qua.get("dia_chi") or ket_qua.get("khop_toa_do") or ""
    khop = ket_qua.get("khop_toa_do") or ""

    so_ngay = len(ngay_sorted)
    so_ngay_mua = 0
    nhiet_do_all: list[int] = []
    rows_html: list[str] = []

    for idx, n in enumerate(ngay_sorted, start=1):
        d = ket_qua["ngay"][n]
        thu = _THU_VN[n.weekday()]
        co_mua_ngay = any("mưa" in (d.get(k) or "").lower() for k in ("sang", "chieu", "toi"))
        if co_mua_ngay:
            so_ngay_mua += 1
        for k in ("nd_sang", "nd_chieu", "nd_toi"):
            for m in re.findall(r"-?\d+", d.get(k) or ""):
                nhiet_do_all.append(int(m))

        tds = [
            f'<td class="c">{idx}</td>',
            f'<td class="c"><strong>{n:%d/%m/%Y}</strong><br><span class="thu">{thu}</span></td>',
        ]
        for k_tt, k_nd in (("sang", "nd_sang"), ("chieu", "nd_chieu"), ("toi", "nd_toi")):
            v_tt = d.get(k_tt) or ""
            v_nd = d.get(k_nd) or ""
            cls = _lop_trang_thai(v_tt)
            tds.append(f'<td class="{cls}">{html.escape(v_tt)}</td>')
            tds.append(f'<td class="c">{html.escape(v_nd)}</td>')
        rows_html.append("<tr>" + "".join(tds) + "</tr>")

    khoang_nd = f"{min(nhiet_do_all)}–{max(nhiet_do_all)}°C" if nhiet_do_all else "—"
    tu_iso = f"{ngay_sorted[0]:%Y-%m-%d}" if ngay_sorted else ""
    den_iso = f"{ngay_sorted[-1]:%Y-%m-%d}" if ngay_sorted else ""

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Times New Roman", Times, serif; margin: 0; padding: 24px; background: #f3f4f6; color: #111827; }}
  .sheet {{ max-width: 1080px; margin: 0 auto; background: #fff; padding: 28px 32px; border-radius: 6px; box-shadow: 0 2px 8px rgba(0,0,0,.08); }}
  .lookup-bar {{ display: flex; flex-wrap: wrap; gap: 10px 14px; align-items: flex-end; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 6px; padding: 12px 14px; margin-bottom: 18px; font-family: system-ui, -apple-system, sans-serif; font-size: 13px; }}
  .lookup-field {{ display: flex; flex-direction: column; gap: 4px; }}
  .lookup-field label {{ font-weight: 600; color: #334155; font-size: 12px; }}
  .lookup-field input[type="date"] {{ padding: 6px 8px; border: 1px solid #94a3b8; border-radius: 4px; font-size: 13px; background: #fff; color: #0f172a; }}
  .lookup-actions {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .btn {{ padding: 7px 12px; border: 1px solid #cbd5e1; border-radius: 4px; background: #fff; color: #1e293b; cursor: pointer; font-size: 13px; font-weight: 500; }}
  .btn:hover {{ background: #e2e8f0; }}
  .btn-primary {{ background: #1d4ed8; border-color: #1d4ed8; color: #fff; font-weight: 600; }}
  .btn-primary:hover {{ background: #1e40af; }}
  .btn-print {{ background: #0f766e; border-color: #0f766e; color: #fff; margin-left: auto; }}
  .btn-print:hover {{ background: #115e59; }}
  .lookup-status {{ width: 100%; font-size: 12px; color: #475569; min-height: 16px; }}
  .lookup-status.err {{ color: #b91c1c; font-weight: 600; }}
  h1 {{ text-align: center; font-size: 20px; margin: 0 0 6px; text-transform: uppercase; letter-spacing: 0.3px; }}
  .subtitle {{ text-align: center; font-size: 15px; color: #374151; margin-bottom: 18px; }}
  .meta {{ background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 4px; padding: 10px 14px; margin-bottom: 16px; font-size: 14px; line-height: 1.55; }}
  .meta-row {{ display: flex; flex-wrap: wrap; gap: 8px 24px; }}
  .stats {{ display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 16px; }}
  .stat-card {{ flex: 1 1 180px; border: 1px solid #cbd5e1; border-radius: 4px; padding: 8px 12px; background: #fff; }}
  .stat-label {{ font-size: 12px; color: #64748b; text-transform: uppercase; }}
  .stat-val {{ font-size: 17px; font-weight: bold; color: #0f172a; margin-top: 2px; }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
  th, td {{ border: 1px solid #64748b; padding: 7px 8px; vertical-align: middle; line-height: 1.35; }}
  thead th {{ background: #e2e8f0; color: #0f172a; font-weight: bold; text-align: center; }}
  tbody tr:nth-child(even) {{ background: #fafafa; }}
  .c {{ text-align: center; white-space: nowrap; }}
  .thu {{ font-size: 12px; color: #475569; }}
  .tt-nang {{ color: #92400e; background: #fffbeb; }}
  .tt-may {{ color: #334155; }}
  .tt-mua {{ color: #1e3a8a; background: #cfe2ff; font-weight: 600; }}
  .tt-mua-nang {{ color: #b91c1c; background: #fef2f2; font-weight: bold; }}
  .note {{ margin-top: 12px; font-size: 13px; color: #475569; font-style: italic; }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .sheet {{ box-shadow: none; padding: 8mm; max-width: none; }}
    .lookup-bar {{ display: none !important; }}
    @page {{ size: A4 landscape; margin: 10mm; }}
  }}
</style>
</head>
<body>
  <div class="sheet">
    <div class="lookup-bar">
      <div class="lookup-field">
        <label for="inpTu">Từ ngày</label>
        <input type="date" id="inpTu" value="{tu_iso}">
      </div>
      <div class="lookup-field">
        <label for="inpDen">Đến ngày</label>
        <input type="date" id="inpDen" value="{den_iso}">
      </div>
      <div class="lookup-actions">
        <button class="btn btn-primary" onclick="traCuu()">Tra cứu</button>
        <button class="btn" onclick="chonNhanh(7)">7 ngày</button>
        <button class="btn" onclick="chonNhanh(10)">10 ngày</button>
        <button class="btn" onclick="chonNhanh(30)">30 ngày</button>
        <button class="btn" onclick="chonThangNay()">Tháng này</button>
      </div>
      <button class="btn btn-print" onclick="window.print()">In / Lưu PDF</button>
      <div class="lookup-status" id="lookupStatus"></div>
    </div>

    <h1>Bảng tổng hợp thời tiết công trình</h1>
    <div class="subtitle" id="subRange">Thời gian: từ ngày {html.escape(tu_str)} đến ngày {html.escape(den_str)}</div>
    <div class="meta">
      <div><strong>Địa chỉ công trình:</strong> {html.escape(dia_chi_hien_thi)}</div>
      <div class="meta-row">
        <span><strong>Vị trí đối chiếu tọa độ:</strong> {html.escape(khop)} ({ket_qua['lat']:.4f}, {ket_qua['lon']:.4f})</span>
        <span><strong>Nguồn dữ liệu:</strong> {html.escape(ket_qua['nguon'])} (theo giờ, múi giờ Asia/Ho_Chi_Minh)</span>
      </div>
    </div>
    <div class="stats">
      <div class="stat-card">
        <div class="stat-label">Tổng số ngày</div>
        <div class="stat-val" id="statTong">{so_ngay} ngày</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Số ngày có mưa</div>
        <div class="stat-val" id="statMua">{so_ngay_mua} / {so_ngay} ngày</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Biên độ nhiệt độ</div>
        <div class="stat-val" id="statNd">{html.escape(khoang_nd)}</div>
      </div>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th rowspan="2" style="width:44px">STT</th>
            <th rowspan="2" style="width:110px">Ngày</th>
            <th colspan="2">Sáng (06h–11h)</th>
            <th colspan="2">Chiều (12h–17h)</th>
            <th colspan="2">Tối (18h–23h)</th>
          </tr>
          <tr>
            <th>Thời tiết</th>
            <th style="width:82px">Nhiệt độ</th>
            <th>Thời tiết</th>
            <th style="width:82px">Nhiệt độ</th>
            <th>Thời tiết</th>
            <th style="width:82px">Nhiệt độ</th>
          </tr>
        </thead>
        <tbody id="weatherBody">
          {"".join(rows_html)}
        </tbody>
      </table>
    </div>
    <div class="note">Ghi chú: Sáng tính từ 06:00–11:59, Chiều từ 12:00–17:59, Tối từ 18:00–23:59. Khung giờ trong ngoặc thể hiện các giờ có mưa.</div>
  </div>
<script>
const LAT = {ket_qua['lat']:.6f};
const LON = {ket_qua['lon']:.6f};
const THU_VN = ["Chủ Nhật", "Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy"];
const MA_MUA_NHO = new Set([51, 53, 55, 56, 57, 61, 66, 67, 80]);
const MA_MUA_VUA = new Set([63, 81]);
const MA_MUA_TO = new Set([65, 82]);
const MA_DONG = new Set([95, 96, 99]);
const MA_SUONG_MU = new Set([45, 48]);
const BUOI_GIO = {{ sang: [6,7,8,9,10,11], chieu: [12,13,14,15,16,17], toi: [18,19,20,21,22,23] }};

function isoDate(d) {{
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${{y}}-${{m}}-${{day}}`;
}}

function vnDate(iso) {{
  const [y, m, d] = iso.split("-");
  return `${{d}}/${{m}}/${{y}}`;
}}

function addDays(iso, delta) {{
  const [y, m, d] = iso.split("-").map(Number);
  const dt = new Date(y, m - 1, d);
  dt.setDate(dt.getDate() + delta);
  return isoDate(dt);
}}

function escHtml(s) {{
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}}

function setStatus(msg, isErr = false) {{
  const el = document.getElementById("lookupStatus");
  el.textContent = msg;
  el.className = isErr ? "lookup-status err" : "lookup-status";
}}

function chonNhanh(soNgay) {{
  const homNay = isoDate(new Date());
  document.getElementById("inpDen").value = homNay;
  document.getElementById("inpTu").value = addDays(homNay, -(soNgay - 1));
  traCuu();
}}

function chonThangNay() {{
  const now = new Date();
  const dauThang = new Date(now.getFullYear(), now.getMonth(), 1);
  document.getElementById("inpTu").value = isoDate(dauThang);
  document.getElementById("inpDen").value = isoDate(now);
  traCuu();
}}

async function fetchOpenMeteo(baseUrl, tuIso, denIso) {{
  const url = `${{baseUrl}}?latitude=${{LAT.toFixed(5)}}&longitude=${{LON.toFixed(5)}}&hourly=temperature_2m,precipitation,weather_code&timezone=Asia%2FHo_Chi_Minh&start_date=${{tuIso}}&end_date=${{denIso}}`;
  const resp = await fetch(url);
  if (!resp.ok) throw new Error(`HTTP ${{resp.status}}`);
  const data = await resp.json();
  const h = data.hourly || {{}};
  const times = h.time || [];
  const temps = h.temperature_2m || [];
  const precs = h.precipitation || [];
  const codes = h.weather_code || [];
  const map = {{}};
  for (let i = 0; i < times.length; i++) {{
    const [ngay, gioStr] = times[i].split("T");
    const gio = parseInt(gioStr.slice(0, 2), 10);
    if (!map[ngay]) map[ngay] = {{}};
    map[ngay][gio] = [temps[i] ?? null, codes[i] ?? null, precs[i] ?? null];
  }}
  return map;
}}

async function taiDuLieuGio(tuIso, denIso) {{
  const homNay = isoDate(new Date());
  const mocGan = addDays(homNay, -60);
  const mocArchive = addDays(homNay, -2);
  if (tuIso >= mocGan) {{
    try {{
      return await fetchOpenMeteo("https://api.open-meteo.com/v1/forecast", tuIso, denIso);
    }} catch (e) {{
      if (denIso <= mocArchive) {{
        return await fetchOpenMeteo("https://archive-api.open-meteo.com/v1/archive", tuIso, denIso);
      }}
      throw e;
    }}
  }}
  const kq = {{}};
  const denCu = denIso < mocArchive ? denIso : mocArchive;
  if (tuIso <= denCu) {{
    Object.assign(kq, await fetchOpenMeteo("https://archive-api.open-meteo.com/v1/archive", tuIso, denCu));
  }}
  const tuMoi = tuIso > addDays(denCu, 1) ? tuIso : addDays(denCu, 1);
  if (tuMoi <= denIso) {{
    Object.assign(kq, await fetchOpenMeteo("https://api.open-meteo.com/v1/forecast", tuMoi, denIso));
  }}
  return kq;
}}

function dinhDangNhietDo(temps) {{
  if (!temps.length) return "";
  const tMin = Math.round(Math.min(...temps));
  const tMax = Math.round(Math.max(...temps));
  return tMin === tMax ? `${{tMin}}°C` : `${{tMin}}–${{tMax}}°C`;
}}

function gopKhungGioMua(gioMua) {{
  const uniq = [...new Set(gioMua)].sort((a, b) => a - b);
  if (!uniq.length || uniq.length >= 5) return "";
  const doan = [];
  let dau = uniq[0], cuoi = uniq[0];
  for (let i = 1; i < uniq.length; i++) {{
    if (uniq[i] === cuoi + 1) cuoi = uniq[i];
    else {{ doan.push([dau, cuoi]); dau = cuoi = uniq[i]; }}
  }}
  doan.push([dau, cuoi]);
  return ` (${{doan.map(([a, b]) => `${{a}}h–${{b + 1}}h`).join(", ")}})`;
}}

function moTaBuoi(gioMap, buoi) {{
  const temps = [], codes = [], gioMua = [];
  let coDong = false, coMuaTo = false, coMuaVua = false;
  for (const g of BUOI_GIO[buoi]) {{
    if (!(g in gioMap)) continue;
    const [t, c, p] = gioMap[g];
    if (t !== null) temps.push(t);
    if (c !== null) codes.push(c);
    const prec = p || 0;
    const laMua = (c !== null && (MA_DONG.has(c) || MA_MUA_TO.has(c) || MA_MUA_VUA.has(c) || MA_MUA_NHO.has(c))) || prec >= 0.2;
    if (laMua) {{
      gioMua.push(g);
      if (MA_DONG.has(c)) coDong = true;
      else if (MA_MUA_TO.has(c) || prec >= 7.6) coMuaTo = true;
      else if (MA_MUA_VUA.has(c) || prec >= 2.5) coMuaVua = true;
    }}
  }}
  const nd = dinhDangNhietDo(temps);
  if (gioMua.length) {{
    const muc = coDong ? "Mưa dông" : coMuaTo ? "Mưa to" : coMuaVua ? "Mưa vừa" : "Mưa nhỏ";
    return [`${{muc}}${{gopKhungGioMua(gioMua)}}`, nd];
  }}
  if (!codes.length) return ["", nd];
  const counts = new Map();
  for (const c of codes) counts.set(c, (counts.get(c) || 0) + 1);
  let phoBien = codes[0], maxCnt = -1;
  for (const [c, cnt] of counts.entries()) {{
    if (cnt > maxCnt) {{ maxCnt = cnt; phoBien = c; }}
  }}
  let tt = "Nhiều mây";
  if (phoBien === 0) tt = buoi === "toi" ? "Quang mây" : "Nắng";
  else if (phoBien === 1 || phoBien === 2) tt = "Ít mây";
  else if (MA_SUONG_MU.has(phoBien)) tt = "Sương mù";
  return [tt, nd];
}}

function lopTrangThai(moTa) {{
  const low = moTa.toLowerCase();
  if (low.includes("dông") || low.includes("mưa to")) return "tt-mua-nang";
  if (low.includes("mưa")) return "tt-mua";
  if (low.includes("nắng") || low.includes("quang mây")) return "tt-nang";
  return "tt-may";
}}

async function traCuu() {{
  const tuIso = document.getElementById("inpTu").value;
  const denIso = document.getElementById("inpDen").value;
  if (!tuIso || !denIso) {{
    setStatus("Vui lòng chọn đủ Từ ngày và Đến ngày.", true);
    return;
  }}
  if (tuIso > denIso) {{
    setStatus("Ngày bắt đầu không được lớn hơn ngày kết thúc.", true);
    return;
  }}
  setStatus("Đang tải dữ liệu thời tiết từ Open-Meteo...");
  try {{
    const gioTheoNgay = await taiDuLieuGio(tuIso, denIso);
    const ngays = Object.keys(gioTheoNgay).sort();
    if (!ngays.length) {{
      setStatus("Không có dữ liệu cho khoảng thời gian đã chọn.", true);
      return;
    }}
    let soNgayMua = 0;
    const ndAll = [];
    const rows = [];
    ngays.forEach((iso, i) => {{
      const [y, m, d] = iso.split("-").map(Number);
      const thu = THU_VN[new Date(y, m - 1, d).getDay()];
      const gm = gioTheoNgay[iso];
      const [sang, ndSang] = moTaBuoi(gm, "sang");
      const [chieu, ndChieu] = moTaBuoi(gm, "chieu");
      const [toi, ndToi] = moTaBuoi(gm, "toi");
      if ([sang, chieu, toi].some(x => x.toLowerCase().includes("mưa"))) soNgayMua++;
      for (const s of [ndSang, ndChieu, ndToi]) {{
        const nums = s.match(/-?\\d+/g);
        if (nums) nums.forEach(n => ndAll.push(parseInt(n, 10)));
      }}
      rows.push(
        `<tr>` +
        `<td class="c">${{i + 1}}</td>` +
        `<td class="c"><strong>${{vnDate(iso)}}</strong><br><span class="thu">${{thu}}</span></td>` +
        `<td class="${{lopTrangThai(sang)}}">${{escHtml(sang)}}</td><td class="c">${{escHtml(ndSang)}}</td>` +
        `<td class="${{lopTrangThai(chieu)}}">${{escHtml(chieu)}}</td><td class="c">${{escHtml(ndChieu)}}</td>` +
        `<td class="${{lopTrangThai(toi)}}">${{escHtml(toi)}}</td><td class="c">${{escHtml(ndToi)}}</td>` +
        `</tr>`
      );
    }});
    document.getElementById("weatherBody").innerHTML = rows.join("");
    document.getElementById("subRange").textContent = `Thời gian: từ ngày ${{vnDate(ngays[0])}} đến ngày ${{vnDate(ngays[ngays.length - 1])}}`;
    document.getElementById("statTong").textContent = `${{ngays.length}} ngày`;
    document.getElementById("statMua").textContent = `${{soNgayMua}} / ${{ngays.length}} ngày`;
    document.getElementById("statNd").textContent = ndAll.length ? `${{Math.min(...ndAll)}}–${{Math.max(...ndAll)}}°C` : "—";
    document.title = `Bảng tổng hợp thời tiết (${{vnDate(ngays[0])}} – ${{vnDate(ngays[ngays.length - 1])}})`;
    setStatus(`Đã cập nhật ${{ngays.length}} ngày (${{vnDate(ngays[0])}} – ${{vnDate(ngays[ngays.length - 1])}}).`);
  }} catch (err) {{
    setStatus(`Không tải được dữ liệu thời tiết (${{err.message}}). Kiểm tra kết nối mạng rồi thử lại.`, true);
  }}
}}
</script>
</body>
</html>
"""


def lenh_thoi_tiet(
    cong_trinh: str | None = None,
    dia_chi: str | None = None,
    tu: str | None = None,
    den: str | None = None,
    dien_excel: bool = False,
    tep_excel: str | None = None,
    ghi_de: bool = False,
    toa_do: str | None = None,
) -> tuple[dict[str, Any], tuple[int, int] | None]:
    kq = lay_thoi_tiet(cong_trinh=cong_trinh, dia_chi=dia_chi, tu=tu, den=den, toa_do=toa_do)
    ket_qua_excel: tuple[int, int] | None = None
    if dien_excel or tep_excel:
        if tep_excel:
            p_excel = Path(tep_excel)
        elif cong_trinh:
            p_excel = tim_file_nhat_ky(Path(cong_trinh))
        else:
            raise ValueError("Cần truyền đường dẫn công trình hoặc --excel để điền file Excel nhật ký.")
        ket_qua_excel = dien_excel_nhat_ky(p_excel, kq["ngay"], ghi_de=ghi_de)
    return kq, ket_qua_excel
