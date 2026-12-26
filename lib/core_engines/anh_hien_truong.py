"""Quét nhanh ảnh hiện trường (không OCR), lưu chỉ mục vào bộ nhớ đệm,
đối chiếu công việc ở PL02, xuất HTML trung gian rồi dán vào PL05_Hình ảnh.
"""

from __future__ import annotations

import hashlib
import html
import io
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .duong_dan import ten_khong_dau, thu_muc_du_lieu
from .ocr import DUOI_ANH

_EXIF_NGAY_CHUP = 36867
_EXIF_NGAY = 306


def _tep_bo_nho(thu_muc_anh: Path) -> Path:
    ma = hashlib.md5(str(thu_muc_anh.resolve()).lower().encode("utf-8")).hexdigest()[:12]
    thu_muc_cache = thu_muc_du_lieu() / "cache"
    thu_muc_cache.mkdir(parents=True, exist_ok=True)
    return thu_muc_cache / f"chi_muc_anh_{ma}.json"


def _tep_anh_da_dung() -> Path:
    thu_muc_cache = thu_muc_du_lieu() / "cache"
    thu_muc_cache.mkdir(parents=True, exist_ok=True)
    return thu_muc_cache / "anh_da_dung.json"


def _tep_kho_chu_thich() -> Path:
    thu_muc_cache = thu_muc_du_lieu() / "cache"
    thu_muc_cache.mkdir(parents=True, exist_ok=True)
    return thu_muc_cache / "kho_chu_thich.json"


def _md5_anh(duong_dan: Path | str) -> str:
    p = Path(duong_dan)
    if not p.is_file():
        return ""
    h = hashlib.md5()
    with p.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _ten_ky_bao_cao(tep_mau: Path | str) -> str:
    return re.sub(r"_V\d+$", "", Path(tep_mau).stem, flags=re.I).strip()


def doc_anh_da_dung() -> dict[str, dict[str, Any]]:
    tep = _tep_anh_da_dung()
    if not tep.exists():
        return {}
    try:
        data = json.loads(tep.read_text(encoding="utf-8"))
        return data.get("anh", {}) if isinstance(data, dict) else {}
    except Exception:
        return {}


def anh_da_dung_o_ky_khac(
    anh_info: dict[str, Any],
    ky_hien_tai: str | None,
    kho_da_dung: dict[str, dict[str, Any]] | None = None,
) -> list[str]:
    if kho_da_dung is None:
        kho_da_dung = doc_anh_da_dung()
    md5 = anh_info.get("md5") or _md5_anh(anh_info.get("duong_dan", ""))
    if not md5 or md5 not in kho_da_dung:
        return []
    anh_info["md5"] = md5
    cac_ky = kho_da_dung[md5].get("ky_bao_cao", [])
    if not ky_hien_tai:
        return list(cac_ky)
    return [k for k in cac_ky if k != ky_hien_tai]


def ghi_nhan_anh_da_dung(ds_anh_chon: list[dict[str, Any]], tep_mau: Path | str) -> Path:
    tep = _tep_anh_da_dung()
    kho = doc_anh_da_dung()
    ky = _ten_ky_bao_cao(tep_mau)
    luc = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    for a in ds_anh_chon:
        md5 = a.get("md5") or _md5_anh(a.get("duong_dan", ""))
        if not md5:
            continue
        a["md5"] = md5
        muc = kho.setdefault(md5, {"ten_file": a.get("ten_file", ""), "ky_bao_cao": [], "lan_cuoi": luc})
        if ky not in muc["ky_bao_cao"]:
            muc["ky_bao_cao"].append(ky)
        muc["ten_file"] = a.get("ten_file", muc.get("ten_file", ""))
        muc["lan_cuoi"] = luc
    payload = {"cap_nhat_luc": luc, "tong_anh_da_dung": len(kho), "anh": kho}
    tep.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return tep


def doc_kho_chu_thich() -> list[dict[str, Any]]:
    tep = _tep_kho_chu_thich()
    if not tep.exists():
        return []
    try:
        data = json.loads(tep.read_text(encoding="utf-8"))
        return data.get("chu_thich", []) if isinstance(data, dict) else []
    except Exception:
        return []


def cap_nhat_kho_chu_thich(
    ds_anh: list[dict[str, Any]],
    ds_cong_viec: list[dict[str, Any]] | None = None,
) -> int:
    """Lưu các chú thích (kể cả chú thích ngoài PL02) vào kho dùng chung cho mọi công trình."""
    tep = _tep_kho_chu_thich()
    hien_co = doc_kho_chu_thich()
    theo_key = {_chuan_hoa_text(x.get("noi_dung", "")): x for x in hien_co if x.get("noi_dung")}
    pl02_set = {_chuan_hoa_text(c.get("ten", "")) for c in (ds_cong_viec or []) if c.get("ten")}

    so_moi = 0
    luc = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    for a in ds_anh:
        ct = (a.get("chu_thich") or "").strip()
        if not ct or ct == "Thi công công trình tại hiện trường":
            continue
        key = _chuan_hoa_text(ct)
        if not key:
            continue
        nguon = "pl02" if key in pl02_set else "ngoai_pl02"
        thu_muc = a.get("thu_muc_con", ".")
        if key not in theo_key:
            theo_key[key] = {
                "noi_dung": ct,
                "nguon": nguon,
                "thu_muc_mau": [thu_muc] if thu_muc else [],
                "so_lan_dung": 1,
                "cap_nhat_luc": luc,
            }
            so_moi += 1
        else:
            muc = theo_key[key]
            muc["noi_dung"] = ct
            if nguon == "ngoai_pl02" and muc.get("nguon") != "pl02":
                muc["nguon"] = "ngoai_pl02"
            if thu_muc and thu_muc not in muc.setdefault("thu_muc_mau", []):
                muc["thu_muc_mau"].append(thu_muc)
            muc["so_lan_dung"] = muc.get("so_lan_dung", 0) + 1
            muc["cap_nhat_luc"] = luc

    danh_sach = sorted(theo_key.values(), key=lambda x: (-x.get("so_lan_dung", 0), x.get("noi_dung", "")))
    payload = {"cap_nhat_luc": luc, "tong_chu_thich": len(danh_sach), "chu_thich": danh_sach}
    tep.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return so_moi


def _chuan_hoa_text(chuoi: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", ten_khong_dau(chuoi or "")).strip()


def _ngay_tu_ten_thu_muc(ten_thu_muc: str) -> str:
    """Nhận dạng ngày dạng ddMMyyyy từ tên thư mục con (vd: 01082026 -> 01/08/2026)."""
    for phan in reversed(ten_thu_muc.replace("\\", "/").split("/")):
        m = re.fullmatch(r"(\d{2})(\d{2})(\d{4})", phan.strip())
        if m:
            ngay, thang, nam = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if 1 <= ngay <= 31 and 1 <= thang <= 12 and 2000 <= nam <= 2100:
                return f"{ngay:02d}/{thang:02d}/{nam:04d}"
    return ""


def quet_thu_muc_anh(
    thu_muc_anh: Path | str,
    luu_bo_nho: bool = True,
    lam_lai: bool = False,
) -> tuple[list[dict[str, Any]], Path]:
    """Quét toàn bộ ảnh trong thư mục (bỏ qua OCR) và lưu chỉ mục vào bộ nhớ đệm JSON."""
    goc = Path(thu_muc_anh).resolve()
    if not goc.exists():
        raise FileNotFoundError(f"Không tìm thấy thư mục ảnh: {goc}")

    tep_cache = _tep_bo_nho(goc)
    if luu_bo_nho and not lam_lai and tep_cache.exists():
        try:
            du_lieu = json.loads(tep_cache.read_text(encoding="utf-8"))
            if isinstance(du_lieu, dict) and isinstance(du_lieu.get("anh"), list):
                return du_lieu["anh"], tep_cache
        except Exception:
            pass

    ds_anh: list[dict[str, Any]] = []
    for tep in sorted(goc.rglob("*")):
        if not tep.is_file() or tep.suffix.lower() not in DUOI_ANH:
            continue
        stat = tep.stat()
        rong, cao, ngay_chup = 0, 0, ""
        try:
            with Image.open(tep) as im:
                im = ImageOps.exif_transpose(im)
                rong, cao = im.size
                exif = im.getexif()
                if exif:
                    raw = exif.get(_EXIF_NGAY_CHUP) or exif.get(_EXIF_NGAY)
                    if raw:
                        ngay_chup = datetime.strptime(str(raw).strip(), "%Y:%m:%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
        except Exception:
            pass

        thu_muc_con = tep.parent.relative_to(goc).as_posix()
        ds_anh.append({
            "duong_dan": tep.resolve().as_posix(),
            "ten_file": tep.name,
            "thu_muc_con": thu_muc_con,
            "ngay_thu_muc": _ngay_tu_ten_thu_muc(thu_muc_con),
            "rong_px": rong,
            "cao_px": cao,
            "ngay_chup": ngay_chup,
            "ngay_sua": datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M"),
            "dung_luong_kb": round(stat.st_size / 1024, 1),
        })

    if luu_bo_nho:
        payload = {
            "thu_muc_goc": goc.as_posix(),
            "cap_nhat_luc": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "tong_so_anh": len(ds_anh),
            "anh": ds_anh,
        }
        tep_cache.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return ds_anh, tep_cache


def doc_cong_viec_pl02(tep_excel: Path | str) -> list[dict[str, Any]]:
    """Đọc danh sách hạng mục và đầu việc từ sheet PL02_KL-TĐ."""
    import openpyxl
    import tempfile

    tep = Path(tep_excel)
    tam_dir = None
    try:
        wb = openpyxl.load_workbook(str(tep), data_only=True, read_only=True)
    except PermissionError:
        tam_dir = tempfile.TemporaryDirectory()
        tep_tam = Path(tam_dir.name) / tep.name
        shutil.copyfile(tep, tep_tam)
        wb = openpyxl.load_workbook(str(tep_tam), data_only=True, read_only=True)

    ten_sheet = next((s for s in wb.sheetnames if "PL02" in s.upper()), None)
    if not ten_sheet:
        wb.close()
        if tam_dir:
            tam_dir.cleanup()
        return []

    ws = wb[ten_sheet]
    ket_qua: list[dict[str, Any]] = []
    hang_muc_hien_tai = ""
    for row in ws.iter_rows(min_row=10, max_col=8, values_only=True):
        stt = row[0] if len(row) > 0 else None
        ten = row[1] if len(row) > 1 else None
        if not ten or not str(ten).strip():
            continue
        ten_sach = " ".join(str(ten).split())
        stt_str = str(stt).strip() if stt is not None else ""
        if len(stt_str) == 1 and stt_str.isalpha():
            hang_muc_hien_tai = re.sub(r"^HẠNG MỤC:\s*", "", ten_sach, flags=re.I).strip()
            ket_qua.append({
                "stt": stt_str,
                "hang_muc": hang_muc_hien_tai,
                "ten": ten_sach,
                "ky_nay": 0.0,
                "luy_ke": 0.0,
                "la_hang_muc": True,
            })
            continue

        ky_nay = float(row[5]) if len(row) > 5 and isinstance(row[5], (int, float)) else 0.0
        luy_ke = float(row[6]) if len(row) > 6 and isinstance(row[6], (int, float)) else 0.0
        ket_qua.append({
            "stt": stt_str,
            "hang_muc": hang_muc_hien_tai,
            "ten": ten_sach,
            "ky_nay": ky_nay,
            "luy_ke": luy_ke,
            "la_hang_muc": False,
        })
    wb.close()
    if tam_dir:
        tam_dir.cleanup()
    return ket_qua


def goi_y_chu_thich(anh_info: dict[str, Any], ds_cong_viec: list[dict[str, Any]]) -> str:
    """Ghép chú thích ảnh phù hợp với nội dung công việc trong PL02."""
    thu_muc_con = anh_info.get("thu_muc_con", ".")

    dang_lam = [c for c in ds_cong_viec if not c["la_hang_muc"] and (c["ky_nay"] > 0 or c["luy_ke"] > 0)]
    if thu_muc_con in (".", "") or _ngay_tu_ten_thu_muc(thu_muc_con):
        if dang_lam:
            muc = dang_lam[0]
            return muc["ten"]
        return "Thi công công trình tại hiện trường"

    ten_thu_muc_cuoi = thu_muc_con.split("/")[-1]
    tu_khoa = [w for w in _chuan_hoa_text(ten_thu_muc_cuoi).split() if len(w) >= 2]

    # Tìm công việc khớp từ khóa tốt nhất trong PL02
    tot_nhat: dict[str, Any] | None = None
    diem_max = 0
    for cv in ds_cong_viec:
        chuan = _chuan_hoa_text(cv["ten"])
        diem = sum(1 for w in tu_khoa if w in chuan)
        if not cv["la_hang_muc"] and diem > 0:
            diem += 1
        if diem > diem_max:
            diem_max = diem
            tot_nhat = cv

    if tot_nhat and diem_max >= max(1, len(tu_khoa) // 2):
        if tot_nhat["la_hang_muc"]:
            return f"Thi công {ten_thu_muc_cuoi} ({tot_nhat['ten']})"
        return f"{ten_thu_muc_cuoi} – {tot_nhat['ten']}"

    if dang_lam:
        return f"{ten_thu_muc_cuoi} ({dang_lam[0]['ten']})"
    return f"Công tác {ten_thu_muc_cuoi}"


def chon_anh_demo(
    ds_anh: list[dict[str, Any]],
    ds_cong_viec: list[dict[str, Any]],
    nhom: str | None = None,
    toi_da: int = 8,
    ky_bao_cao: str | None = None,
    bo_qua_da_dung: bool = True,
) -> list[dict[str, Any]]:
    """Chọn danh sách ảnh đại diện (lọc theo nhóm và bỏ qua ảnh đã dùng ở kỳ khác) kèm chú thích."""
    nguon = ds_anh
    if nhom:
        tu_khoa = _chuan_hoa_text(nhom)
        nguon = [a for a in nguon if tu_khoa in _chuan_hoa_text(a.get("thu_muc_con", ""))]

    if bo_qua_da_dung:
        kho_da_dung = doc_anh_da_dung()
        if kho_da_dung:
            nguon = [a for a in nguon if not anh_da_dung_o_ky_khac(a, ky_bao_cao, kho_da_dung)]

    if toi_da <= 0 or len(nguon) <= toi_da:
        da_chon = nguon
    else:
        # Lấy đều theo từng thư mục con để bao quát các hạng mục
        theo_nhom: dict[str, list[dict[str, Any]]] = {}
        for a in nguon:
            theo_nhom.setdefault(a.get("thu_muc_con", "."), []).append(a)
        da_chon = []
        vong = 0
        nhom_keys = list(theo_nhom.keys())
        while len(da_chon) < toi_da:
            co_them = False
            for k in nhom_keys:
                if vong < len(theo_nhom[k]):
                    da_chon.append(theo_nhom[k][vong])
                    co_them = True
                    if len(da_chon) >= toi_da:
                        break
            if not co_them:
                break
            vong += 1

    ket_qua = []
    for a in da_chon:
        ban_sao = dict(a)
        ban_sao["chu_thich"] = goi_y_chu_thich(a, ds_cong_viec)
        ket_qua.append(ban_sao)
    return ket_qua


def phien_ban_tiep_theo(tep_mau: Path | str) -> Path:
    """Trả về đường dẫn gốc không phần mở rộng ngay cạnh file mẫu kèm _V1, _V2..."""
    mau = Path(tep_mau).resolve()
    goc_ten = re.sub(r"_V\d+$", "", mau.stem, flags=re.I)
    so = 1
    while True:
        ung_vien_xlsx = mau.parent / f"{goc_ten}_V{so}.xlsx"
        ung_vien_html = mau.parent / f"{goc_ten}_V{so}.html"
        if not ung_vien_xlsx.exists() and not ung_vien_html.exists():
            return mau.parent / f"{goc_ten}_V{so}"
        so += 1


def don_phien_ban_cu(tep_mau: Path | str, giu_lai: int = 2) -> list[Path]:
    """Chỉ giữ lại `giu_lai` phiên bản _V* gần nhất (mặc định 2: bản mới nhất và bản liền trước), xóa bản cũ hơn (kể cả bản xung đột OneDrive)."""
    mau = Path(tep_mau).resolve()
    goc_ten = re.sub(r"_V\d+$", "", mau.stem, flags=re.I)
    mau_ten = re.compile(rf"^{re.escape(goc_ten)}_V(\d+)(?:-[^.\\/]+)*\.(xlsx|html)$", re.I)

    cac_phien_ban: dict[int, list[Path]] = {}
    for tep in mau.parent.iterdir():
        if not tep.is_file():
            continue
        khop = mau_ten.match(tep.name)
        if khop:
            so = int(khop.group(1))
            cac_phien_ban.setdefault(so, []).append(tep)

    ds_so = sorted(cac_phien_ban)
    if len(ds_so) <= giu_lai:
        return []

    da_xoa: list[Path] = []
    for so_cu in ds_so[:-giu_lai]:
        for tep in cac_phien_ban[so_cu]:
            try:
                tep.unlink()
                da_xoa.append(tep)
            except OSError:
                pass
    return da_xoa


def xuat_html_anh(
    ds_anh_chon: list[dict[str, Any]],
    tep_html: Path | str,
    tieu_de: str = "Phụ lục 05 – Hình ảnh thi công",
    ds_cong_viec: list[dict[str, Any]] | None = None,
    tong_anh_bo_nho: int = 0,
) -> Path:
    """Xuất bước trung gian dạng HTML lưới 2 cột giống bố cục PL05."""
    out = Path(tep_html).resolve()
    dang_lam = [c for c in (ds_cong_viec or []) if not c["la_hang_muc"] and (c["ky_nay"] > 0 or c["luy_ke"] > 0)]
    tom_tat_pl02 = "".join(
        f"<li><strong>[{html.escape(c['stt'])}]</strong> {html.escape(c['ten'])} "
        f"(Thực hiện kỳ này: {c['ky_nay']*100:.0f}%)</li>"
        for c in dang_lam
    ) or "<li>Theo dõi các hạng mục tổng tiến độ trong PL02_KL-TĐ.</li>"

    cac_o = []
    for a in ds_anh_chon:
        uri = Path(a["duong_dan"]).as_uri()
        chu_thich = html.escape(a.get("chu_thich", ""))
        cac_o.append(
            f'<div class="card">'
            f'  <div class="img-wrap"><img src="{uri}" alt="{chu_thich}"></div>'
            f'  <div class="caption">{chu_thich}</div>'
            f'</div>'
        )

    noi_dung = f"""<!DOCTYPE html>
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
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(noi_dung, encoding="utf-8")
    return out


def nhap_kho_chu_thich_tu_json(tep_json: Path | str) -> int:
    """Nạp/ghi đè kho chú thích dùng chung từ file JSON đã chỉnh sửa trên trang quản lý."""
    du_lieu = json.loads(Path(tep_json).read_text(encoding="utf-8"))
    ds_raw = du_lieu.get("chu_thich", []) if isinstance(du_lieu, dict) else du_lieu
    luc = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    sach: list[dict[str, Any]] = []
    da_co: set[str] = set()
    for x in ds_raw:
        if not isinstance(x, dict):
            continue
        ct = str(x.get("noi_dung", "")).strip()
        key = _chuan_hoa_text(ct)
        if not ct or not key or key in da_co:
            continue
        da_co.add(key)
        sach.append({
            "noi_dung": ct,
            "nguon": "pl02" if x.get("nguon") == "pl02" else "ngoai_pl02",
            "thu_muc_mau": [str(t).strip() for t in (x.get("thu_muc_mau") or []) if str(t).strip()],
            "so_lan_dung": int(x.get("so_lan_dung") or 1),
            "cap_nhat_luc": str(x.get("cap_nhat_luc") or luc),
        })
    payload = {"cap_nhat_luc": luc, "tong_chu_thich": len(sach), "chu_thich": sach}
    _tep_kho_chu_thich().write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(sach)


def xuat_html_kho_chu_thich(tep_html: Path | str | None = None) -> Path:
    """Xuất trang HTML tích hợp quản lý toàn bộ cache: kho chú thích, ảnh đã dùng và chỉ mục thư mục ảnh."""
    tep_kho = _tep_kho_chu_thich()
    cache_dir = tep_kho.parent
    out = Path(tep_html).resolve() if tep_html else cache_dir / "QuanLy_KhoChuThich.html"

    ds = doc_kho_chu_thich()
    da_dung_dict = doc_anh_da_dung()
    da_dung_list = [{"md5": k, **v} for k, v in da_dung_dict.items()]

    pl02_keys = {_chuan_hoa_text(x.get("noi_dung", "")) for x in ds if x.get("nguon") == "pl02"}
    dropdown_map: dict[str, str] = {}
    for x in ds:
        if x.get("nguon") == "pl02":
            continue
        ct = (x.get("noi_dung") or "").strip()
        k = _chuan_hoa_text(ct)
        if ct and k and k not in dropdown_map:
            dropdown_map[k] = ct

    chi_muc_list = []
    for f in sorted(cache_dir.glob("chi_muc_anh_*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        anh_items = []
        co_ct = 0
        for a in d.get("anh", []):
            ct = (a.get("chu_thich") or "").strip()
            if ct:
                co_ct += 1
                k = _chuan_hoa_text(ct)
                if k and k not in pl02_keys and k not in dropdown_map:
                    dropdown_map[k] = ct
            duong_dan = a.get("duong_dan", "")
            try:
                uri = Path(duong_dan).as_uri() if duong_dan else ""
            except Exception:
                uri = ""
            muc = dict(a)
            muc["chu_thich"] = ct
            muc["uri"] = uri
            anh_items.append(muc)
        chi_muc_list.append({
            "file_json": f.name,
            "thu_muc_goc": d.get("thu_muc_goc", ""),
            "cap_nhat_luc": d.get("cap_nhat_luc", ""),
            "tong_so_anh": len(anh_items),
            "co_chu_thich": co_ct,
            "anh": anh_items,
        })
    chu_thich_so_xuong = sorted(dropdown_map.values(), key=_chuan_hoa_text)

    noi_dung = f"""<!DOCTYPE html>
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
let DATA = {json.dumps(ds, ensure_ascii=False)};
let USED = {json.dumps(da_dung_list, ensure_ascii=False)};
const INDICES = {json.dumps(chi_muc_list, ensure_ascii=False)};
let DROPDOWN_LIST = {json.dumps(chu_thich_so_xuong, ensure_ascii=False)};

function switchTab(id, btn) {{
  document.querySelectorAll('.tab-pane').forEach(e => e.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(e => e.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}

function norm(s) {{
  return (s || '').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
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
      <td><input type="text" style="width:100%;box-sizing:border-box;" value="${{(r.x.noi_dung || '').replace(/"/g, '&quot;')}}" onchange="DATA[${{r.idx}}].noi_dung = this.value"></td>
      <td>
        <select onchange="DATA[${{r.idx}}].nguon = this.value; renderKho();">
          <option value="ngoai_pl02" ${{r.x.nguon === 'ngoai_pl02' ? 'selected' : ''}}>Ngoài PL02</option>
          <option value="pl02" ${{r.x.nguon === 'pl02' ? 'selected' : ''}}>Từ PL02</option>
        </select>
      </td>
      <td><input type="text" style="width:100%;box-sizing:border-box;" value="${{((r.x.thu_muc_mau || []).join(', ')).replace(/"/g, '&quot;')}}" onchange="DATA[${{r.idx}}].thu_muc_mau = this.value.split(',').map(s => s.trim()).filter(Boolean)"></td>
      <td style="text-align:center;">${{r.x.so_lan_dung || 1}}</td>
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
      <td>${{r.x.ten_file || ''}}</td>
      <td><code>${{r.x.md5 || ''}}</code></td>
      <td>${{(r.x.ky_bao_cao || []).map(k => `<span class="badge">${{k}}</span>`).join(' ')}}</td>
      <td>${{r.x.lan_cuoi || ''}}</td>
      <td><button class="btn-red" onclick="removeUsed(${{r.idx}})">Gỡ</button></td>
    </tr>
  `).join('');
}}

function initIdxSelect() {{
  const sel = document.getElementById('selIdx');
  sel.innerHTML = INDICES.map((d, i) => `<option value="${{i}}">${{d.file_json}} — ${{d.tong_so_anh}} ảnh (${{d.thu_muc_goc}})</option>`).join('');
  onSelectIndexFile();
}}

function syncKhoDatalist() {{
  DATA.forEach(x => {{
    if (x.nguon !== 'pl02' && x.noi_dung && !DROPDOWN_LIST.some(c => norm(c) === norm(x.noi_dung))) {{
      DROPDOWN_LIST.push(x.noi_dung.trim());
    }}
  }});
  document.getElementById('khoOptions').innerHTML = DROPDOWN_LIST.map(c => `<option value="${{c.replace(/"/g, '&quot;')}}">`).join('');
  const bSel = document.getElementById('batchIdxSel');
  if (bSel) {{
    const cur = bSel.value;
    bSel.innerHTML = `<option value="">-- Chọn từ ${{DROPDOWN_LIST.length}} chú thích đã ghi (không gồm PL02) --</option>` +
      DROPDOWN_LIST.map(c => `<option value="${{c.replace(/"/g, '&quot;')}}">${{c}}</option>`).join('');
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
    dirs.map(dir => `<option value="${{dir.replace(/"/g, '&quot;')}}">${{dir}}</option>`).join('');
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
  document.getElementById('idxInfo').innerHTML = `Thư mục gốc: <b>${{d.thu_muc_goc}}</b> | Đã gắn chú thích: <b>${{d.co_chu_thich}}/${{d.tong_so_anh}}</b> | Đang hiện: ${{slice.length}}/${{pairs.length}}`;
  document.getElementById('tbodyIdx').innerHTML = slice.map((p, n) => `
    <tr>
      <td>${{n + 1}}</td>
      <td>${{p.a.uri ? `<img class="thumb-mini" loading="lazy" src="${{p.a.uri}}" alt="" onclick="openZoom(this.src)">` : ''}}</td>
      <td>${{p.a.thu_muc_con}}</td>
      <td style="word-break:break-all;">${{p.a.ten_file}}</td>
      <td>
        <select style="width:100%;box-sizing:border-box;margin-bottom:4px;" onchange="if(this.value) setIdxCaption(${{p.idx}}, this.value, true)">
          <option value="">-- Chọn chú thích sổ xuống (${{DROPDOWN_LIST.length}} mẫu) --</option>
          ${{DROPDOWN_LIST.map(c => `<option value="${{c.replace(/"/g, '&quot;')}}" ${{p.a.chu_thich === c ? 'selected' : ''}}>${{c}}</option>`).join('')}}
        </select>
        <input type="text" list="khoOptions" style="width:100%;box-sizing:border-box;" placeholder="Hoặc gõ chú thích mới..." value="${{(p.a.chu_thich || '').replace(/"/g, '&quot;')}}" onchange="setIdxCaption(${{p.idx}}, this.value, false)">
      </td>
      <td>${{p.a.rong_px}}x${{p.a.cao_px}}</td>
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
    document.getElementById('idxInfo').innerHTML = `Thư mục gốc: <b>${{d.thu_muc_goc}}</b> | Đã gắn chú thích: <b>${{d.co_chu_thich}}/${{d.tong_so_anh}}</b>`;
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
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(noi_dung, encoding="utf-8")
    return out


def _nen_anh_cho_excel(duong_dan: Path, max_w: int = 660, max_h: int = 480) -> tuple[io.BytesIO, int, int]:
    with Image.open(duong_dan) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGB")
        elif im.mode == "RGBA":
            im = im.convert("RGB")
        im = ImageOps.fit(im, (max_w, max_h), method=Image.Resampling.LANCZOS)
        w, h = im.size
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=90)
        buf.seek(0)
        return buf, w, h


def dan_anh_vao_pl05(
    tep_mau: Path | str,
    ds_anh_chon: list[dict[str, Any]],
    tep_xlsx_ra: Path | str,
    ten_sheet: str = "PL05_Hình ảnh",
) -> Path:
    """Sao chép file Excel mẫu sang bản mới và dán ảnh + chú thích vào sheet PL05_Hình ảnh."""
    import openpyxl
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
    from openpyxl.styles import Alignment, Border, Font, Side

    mau = Path(tep_mau).resolve()
    dich = Path(tep_xlsx_ra).resolve()
    shutil.copy2(mau, dich)

    wb = openpyxl.load_workbook(str(dich))
    sheet_chon = ten_sheet if ten_sheet in wb.sheetnames else next(
        (s for s in wb.sheetnames if "PL05" in s.upper()), None
    )
    if not sheet_chon:
        wb.close()
        raise ValueError(f"Không tìm thấy sheet '{ten_sheet}' trong {mau.name}")

    ws = wb[sheet_chon]

    # Cân bằng độ rộng 2 cột B và C để lưới 2 cột hiển thị đều nhau
    rong_b = ws.column_dimensions["B"].width or 45.7
    rong_c = ws.column_dimensions["C"].width or 13.0
    rong_chuan = max(rong_b, rong_c, 45.7)
    ws.column_dimensions["B"].width = rong_chuan
    ws.column_dimensions["C"].width = rong_chuan

    # Xóa các hàng placeholder cũ từ hàng 8 trở xuống
    for r in range(8, ws.max_row + 1):
        for c in (2, 3):
            ws.cell(r, c).value = None

    vien = Side(style="thin", color="000000")
    khung = Border(left=vien, right=vien, top=vien, bottom=vien)
    font_chu = Font(name="Times New Roman", size=12)
    canh_giua = Alignment(horizontal="center", vertical="center", wrap_text=True)

    hang_hien_tai = 8
    for idx in range(0, len(ds_anh_chon), 2):
        cap = ds_anh_chon[idx:idx + 2]
        ws.row_dimensions[hang_hien_tai].height = 180
        ws.row_dimensions[hang_hien_tai + 1].height = 30

        for lech, anh in enumerate(cap):
            cot = 2 + lech  # B=2, C=3
            cot_chu = "B" if cot == 2 else "C"

            o_anh = ws.cell(hang_hien_tai, cot)
            o_anh.border = khung
            o_anh.alignment = canh_giua

            buf, w, h = _nen_anh_cho_excel(Path(anh["duong_dan"]))
            xl_img = XLImage(buf)
            xl_img.width = w
            xl_img.height = h
            neo = TwoCellAnchor(
                editAs="twoCell",
                _from=AnchorMarker(col=cot - 1, colOff=0, row=hang_hien_tai - 1, rowOff=0),
                to=AnchorMarker(col=cot, colOff=0, row=hang_hien_tai, rowOff=0),
            )
            ws.add_image(xl_img, neo)

            o_chu = ws.cell(hang_hien_tai + 1, cot)
            o_chu.value = anh.get("chu_thich", "")
            o_chu.font = font_chu
            o_chu.alignment = canh_giua
            o_chu.border = khung

        # Nếu hàng cuối chỉ có 1 ảnh, vẫn kẻ khung ô trống bên phải cho gọn
        if len(cap) == 1:
            ws.cell(hang_hien_tai, 3).border = khung
            ws.cell(hang_hien_tai + 1, 3).border = khung

        hang_hien_tai += 2

    wb.save(str(dich))
    wb.close()
    return dich


def tao_bang_thu_nho(
    ds_anh: list[dict[str, Any]],
    thu_muc_ra: Path | str,
    nhom: str | None = None,
    so_anh_moi_bang: int = 20,
    so_cot: int = 5,
) -> list[Path]:
    """Ghép nhiều ảnh thành bảng ảnh thu nhỏ (contact sheet) để AI đọc nhanh và tiết kiệm."""
    import math
    from PIL import ImageDraw

    nguon = ds_anh
    if nhom:
        tu_khoa = _chuan_hoa_text(nhom)
        nguon = [a for a in ds_anh if tu_khoa in _chuan_hoa_text(a.get("thu_muc_con", ""))]
    if not nguon:
        return []

    out_dir = Path(thu_muc_ra).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cell_w, cell_h = 240, 200
    ket_qua: list[Path] = []

    for trang, bat_dau in enumerate(range(0, len(nguon), so_anh_moi_bang), start=1):
        nhom_con = nguon[bat_dau:bat_dau + so_anh_moi_bang]
        rows = math.ceil(len(nhom_con) / so_cot)
        canvas = Image.new("RGB", (so_cot * cell_w, rows * cell_h), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        for idx, item in enumerate(nhom_con):
            r, c = divmod(idx, so_cot)
            x0, y0 = c * cell_w, r * cell_h
            try:
                with Image.open(item["duong_dan"]) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    im.thumbnail((cell_w - 12, cell_h - 32), Image.Resampling.LANCZOS)
                    canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + 4))
            except Exception:
                draw.text((x0 + 10, y0 + 50), "Loi doc anh", fill=(200, 0, 0))
            draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(200, 200, 200))
            nhan = f"#{bat_dau + idx + 1} [{ten_khong_dau(item.get('thu_muc_con', '.'))[:18]}]"
            draw.text((x0 + 6, y0 + cell_h - 24), nhan, fill=(0, 0, 0))
        tep_ra = out_dir / f"bang_anh_{trang:02d}.jpg"
        canvas.save(tep_ra, quality=85)
        ket_qua.append(tep_ra)
    return ket_qua


def nap_nhan_tu_json(
    thu_muc_anh: Path | str,
    tep_nhan: Path | str,
    ds_cong_viec: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Nạp file nhãn JSON từ trang HTML duyệt ảnh, lưu vào bộ nhớ đệm + kho chú thích chung."""
    goc = Path(thu_muc_anh).resolve()
    tep_cache = _tep_bo_nho(goc)
    ds_anh, _ = quet_thu_muc_anh(goc, luu_bo_nho=True, lam_lai=False)

    du_lieu_nhan = json.loads(Path(tep_nhan).read_text(encoding="utf-8"))
    ban_do = {
        item["duong_dan"]: item
        for item in du_lieu_nhan.get("anh", [])
        if isinstance(item, dict) and item.get("duong_dan")
    }

    da_chon: list[dict[str, Any]] = []
    ds_da_sua: list[dict[str, Any]] = []
    for a in ds_anh:
        cap_nhat = ban_do.get(a["duong_dan"])
        if cap_nhat:
            if cap_nhat.get("chu_thich"):
                a["chu_thich"] = cap_nhat["chu_thich"]
                ds_da_sua.append(a)
            if cap_nhat.get("hang_muc_pl02"):
                a["hang_muc_pl02"] = cap_nhat["hang_muc_pl02"]
            if cap_nhat.get("chon"):
                da_chon.append(dict(a))

    if ds_da_sua:
        cap_nhat_kho_chu_thich(ds_da_sua, ds_cong_viec)

    payload = {
        "thu_muc_goc": goc.as_posix(),
        "cap_nhat_luc": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "tong_so_anh": len(ds_anh),
        "anh": ds_anh,
    }
    tep_cache.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return ds_anh, da_chon


def xuat_html_duyet_nhan(
    ds_anh: list[dict[str, Any]],
    ds_cong_viec: list[dict[str, Any]],
    tep_html: Path | str,
    goi_y_theo_file: dict[str, str] | None = None,
    ky_bao_cao: str | None = None,
) -> Path:
    """Xuất trang HTML tương tác để người dùng duyệt/gắn nhãn từ PL02 + kho chú thích chung rồi lưu JSON."""
    out = Path(tep_html).resolve()
    thu_muc_list = sorted({a.get("thu_muc_con", ".") for a in ds_anh})
    ds_viec_pl02 = [
        f"[{c['stt']}] {c['ten']}" if not c["la_hang_muc"] else f"=== {c['stt']}. {c['ten']} ==="
        for c in ds_cong_viec
    ]
    kho_ct = [f"[Kho chung] {x['noi_dung']}" for x in doc_kho_chu_thich() if x.get("noi_dung")]
    ds_chon_nhanh = ds_viec_pl02 + [x for x in kho_ct if x not in ds_viec_pl02]
    kho_da_dung = doc_anh_da_dung()

    du_lieu_js = []
    for i, a in enumerate(ds_anh):
        duong_dan = a["duong_dan"]
        chu_thich = (
            (goi_y_theo_file or {}).get(duong_dan)
            or a.get("chu_thich")
            or goi_y_chu_thich(a, ds_cong_viec)
        )
        da_dung_o = anh_da_dung_o_ky_khac(a, ky_bao_cao, kho_da_dung)
        du_lieu_js.append({
            "idx": i + 1,
            "duong_dan": duong_dan,
            "uri": Path(duong_dan).as_uri(),
            "ten_file": a["ten_file"],
            "thu_muc_con": a.get("thu_muc_con", "."),
            "chu_thich": chu_thich,
            "hang_muc_pl02": a.get("hang_muc_pl02", ""),
            "chon": bool(a.get("chon", False)) and not da_dung_o,
            "da_dung_o": da_dung_o,
        })

    noi_dung = f"""<!DOCTYPE html>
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
    <strong>Duyệt ảnh ({len(ds_anh)} ảnh)</strong>
    <label>Thư mục:
      <select id="filterDir" onchange="render()">
        <option value="__ALL__">-- Tất cả ({len(ds_anh)}) --</option>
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
const ITEMS = {json.dumps(du_lieu_js, ensure_ascii=False)};
const PL02_LIST = {json.dumps(ds_chon_nhanh, ensure_ascii=False)};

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
      <div class="thumb"><img loading="lazy" src="${{x.uri}}" alt=""></div>
      <div class="meta">#${{x.idx}} | Thư mục: <b>${{x.thu_muc_con}}</b> ${{x.da_dung_o && x.da_dung_o.length ? `<span style="color:#cf222e;font-weight:bold;">| Đã dùng: ${{x.da_dung_o.join(', ')}}</span>` : ''}}</div>
      <label class="row"><input type="checkbox" ${{x.chon ? 'checked' : ''}} ${{x.da_dung_o && x.da_dung_o.length ? 'disabled' : ''}} onchange="setCheck(${{x.idx}}, this.checked)"> Đưa vào PL05</label>
      <select onchange="setWork(${{x.idx}}, this.value)">
        <option value="">-- Đổi theo PL02 --</option>
        ${{PL02_LIST.map(w => `<option value="${{w.replace(/"/g, '&quot;')}}" ${{x.hang_muc_pl02 === w ? 'selected' : ''}}>${{w}}</option>`).join('')}}
      </select>
      <input type="text" class="caption-input" value="${{x.chu_thich.replace(/"/g, '&quot;')}}" onchange="setCaption(${{x.idx}}, this.value)">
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
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(noi_dung, encoding="utf-8")
    return out


def nhap_kho_chu_thich_tu_json(tep_json: Path | str) -> int:
    """Nạp/ghi đè kho chú thích dùng chung từ file JSON đã chỉnh sửa trên trang quản lý."""
    du_lieu = json.loads(Path(tep_json).read_text(encoding="utf-8"))
    ds_raw = du_lieu.get("chu_thich", []) if isinstance(du_lieu, dict) else du_lieu
    luc = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    sach: list[dict[str, Any]] = []
    da_co: set[str] = set()
    for x in ds_raw:
        if not isinstance(x, dict):
            continue
        ct = str(x.get("noi_dung", "")).strip()
        key = _chuan_hoa_text(ct)
        if not ct or not key or key in da_co:
            continue
        da_co.add(key)
        sach.append({
            "noi_dung": ct,
            "nguon": "pl02" if x.get("nguon") == "pl02" else "ngoai_pl02",
            "thu_muc_mau": [str(t).strip() for t in (x.get("thu_muc_mau") or []) if str(t).strip()],
            "so_lan_dung": int(x.get("so_lan_dung") or 1),
            "cap_nhat_luc": str(x.get("cap_nhat_luc") or luc),
        })
    payload = {"cap_nhat_luc": luc, "tong_chu_thich": len(sach), "chu_thich": sach}
    _tep_kho_chu_thich().write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(sach)


def xuat_html_kho_chu_thich(tep_html: Path | str | None = None) -> Path:
    """Xuất trang HTML tích hợp quản lý toàn bộ cache: kho chú thích, ảnh đã dùng và chỉ mục thư mục ảnh."""
    tep_kho = _tep_kho_chu_thich()
    cache_dir = tep_kho.parent
    out = Path(tep_html).resolve() if tep_html else cache_dir / "QuanLy_KhoChuThich.html"

    ds = doc_kho_chu_thich()
    da_dung_dict = doc_anh_da_dung()
    da_dung_list = [{"md5": k, **v} for k, v in da_dung_dict.items()]

    pl02_keys = {_chuan_hoa_text(x.get("noi_dung", "")) for x in ds if x.get("nguon") == "pl02"}
    dropdown_map: dict[str, str] = {}
    for x in ds:
        if x.get("nguon") == "pl02":
            continue
        ct = (x.get("noi_dung") or "").strip()
        k = _chuan_hoa_text(ct)
        if ct and k and k not in dropdown_map:
            dropdown_map[k] = ct

    chi_muc_list = []
    for f in sorted(cache_dir.glob("chi_muc_anh_*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        anh_items = []
        co_ct = 0
        for a in d.get("anh", []):
            ct = (a.get("chu_thich") or "").strip()
            if ct:
                co_ct += 1
                k = _chuan_hoa_text(ct)
                if k and k not in pl02_keys and k not in dropdown_map:
                    dropdown_map[k] = ct
            duong_dan = a.get("duong_dan", "")
            try:
                uri = Path(duong_dan).as_uri() if duong_dan else ""
            except Exception:
                uri = ""
            muc = dict(a)
            muc["chu_thich"] = ct
            muc["uri"] = uri
            anh_items.append(muc)
        chi_muc_list.append({
            "file_json": f.name,
            "thu_muc_goc": d.get("thu_muc_goc", ""),
            "cap_nhat_luc": d.get("cap_nhat_luc", ""),
            "tong_so_anh": len(anh_items),
            "co_chu_thich": co_ct,
            "anh": anh_items,
        })
    chu_thich_so_xuong = sorted(dropdown_map.values(), key=_chuan_hoa_text)

    noi_dung = f"""<!DOCTYPE html>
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
let DATA = {json.dumps(ds, ensure_ascii=False)};
let USED = {json.dumps(da_dung_list, ensure_ascii=False)};
const INDICES = {json.dumps(chi_muc_list, ensure_ascii=False)};
let DROPDOWN_LIST = {json.dumps(chu_thich_so_xuong, ensure_ascii=False)};

function switchTab(id, btn) {{
  document.querySelectorAll('.tab-pane').forEach(e => e.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(e => e.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}

function norm(s) {{
  return (s || '').toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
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
      <td><input type="text" style="width:100%;box-sizing:border-box;" value="${{(r.x.noi_dung || '').replace(/"/g, '&quot;')}}" onchange="DATA[${{r.idx}}].noi_dung = this.value"></td>
      <td>
        <select onchange="DATA[${{r.idx}}].nguon = this.value; renderKho();">
          <option value="ngoai_pl02" ${{r.x.nguon === 'ngoai_pl02' ? 'selected' : ''}}>Ngoài PL02</option>
          <option value="pl02" ${{r.x.nguon === 'pl02' ? 'selected' : ''}}>Từ PL02</option>
        </select>
      </td>
      <td><input type="text" style="width:100%;box-sizing:border-box;" value="${{((r.x.thu_muc_mau || []).join(', ')).replace(/"/g, '&quot;')}}" onchange="DATA[${{r.idx}}].thu_muc_mau = this.value.split(',').map(s => s.trim()).filter(Boolean)"></td>
      <td style="text-align:center;">${{r.x.so_lan_dung || 1}}</td>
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
      <td>${{r.x.ten_file || ''}}</td>
      <td><code>${{r.x.md5 || ''}}</code></td>
      <td>${{(r.x.ky_bao_cao || []).map(k => `<span class="badge">${{k}}</span>`).join(' ')}}</td>
      <td>${{r.x.lan_cuoi || ''}}</td>
      <td><button class="btn-red" onclick="removeUsed(${{r.idx}})">Gỡ</button></td>
    </tr>
  `).join('');
}}

function initIdxSelect() {{
  const sel = document.getElementById('selIdx');
  sel.innerHTML = INDICES.map((d, i) => `<option value="${{i}}">${{d.file_json}} — ${{d.tong_so_anh}} ảnh (${{d.thu_muc_goc}})</option>`).join('');
  onSelectIndexFile();
}}

function syncKhoDatalist() {{
  DATA.forEach(x => {{
    if (x.nguon !== 'pl02' && x.noi_dung && !DROPDOWN_LIST.some(c => norm(c) === norm(x.noi_dung))) {{
      DROPDOWN_LIST.push(x.noi_dung.trim());
    }}
  }});
  document.getElementById('khoOptions').innerHTML = DROPDOWN_LIST.map(c => `<option value="${{c.replace(/"/g, '&quot;')}}">`).join('');
  const bSel = document.getElementById('batchIdxSel');
  if (bSel) {{
    const cur = bSel.value;
    bSel.innerHTML = `<option value="">-- Chọn từ ${{DROPDOWN_LIST.length}} chú thích đã ghi (không gồm PL02) --</option>` +
      DROPDOWN_LIST.map(c => `<option value="${{c.replace(/"/g, '&quot;')}}">${{c}}</option>`).join('');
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
    dirs.map(dir => `<option value="${{dir.replace(/"/g, '&quot;')}}">${{dir}}</option>`).join('');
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
  document.getElementById('idxInfo').innerHTML = `Thư mục gốc: <b>${{d.thu_muc_goc}}</b> | Đã gắn chú thích: <b>${{d.co_chu_thich}}/${{d.tong_so_anh}}</b> | Đang hiện: ${{slice.length}}/${{pairs.length}}`;
  document.getElementById('tbodyIdx').innerHTML = slice.map((p, n) => `
    <tr>
      <td>${{n + 1}}</td>
      <td>${{p.a.uri ? `<img class="thumb-mini" loading="lazy" src="${{p.a.uri}}" alt="" onclick="openZoom(this.src)">` : ''}}</td>
      <td>${{p.a.thu_muc_con}}</td>
      <td style="word-break:break-all;">${{p.a.ten_file}}</td>
      <td>
        <select style="width:100%;box-sizing:border-box;margin-bottom:4px;" onchange="if(this.value) setIdxCaption(${{p.idx}}, this.value, true)">
          <option value="">-- Chọn chú thích sổ xuống (${{DROPDOWN_LIST.length}} mẫu) --</option>
          ${{DROPDOWN_LIST.map(c => `<option value="${{c.replace(/"/g, '&quot;')}}" ${{p.a.chu_thich === c ? 'selected' : ''}}>${{c}}</option>`).join('')}}
        </select>
        <input type="text" list="khoOptions" style="width:100%;box-sizing:border-box;" placeholder="Hoặc gõ chú thích mới..." value="${{(p.a.chu_thich || '').replace(/"/g, '&quot;')}}" onchange="setIdxCaption(${{p.idx}}, this.value, false)">
      </td>
      <td>${{p.a.rong_px}}x${{p.a.cao_px}}</td>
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
    document.getElementById('idxInfo').innerHTML = `Thư mục gốc: <b>${{d.thu_muc_goc}}</b> | Đã gắn chú thích: <b>${{d.co_chu_thich}}/${{d.tong_so_anh}}</b>`;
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
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(noi_dung, encoding="utf-8")
    return out
