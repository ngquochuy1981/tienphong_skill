"""Quét nhanh ảnh hiện trường (không OCR), lưu chỉ mục vào bộ nhớ đệm,
đối chiếu công việc ở PL02, xuất HTML trung gian rồi dán vào PL05_Hình ảnh.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from .anh_html import trang_anh, trang_duyet_nhan, trang_kho_chu_thich
from .duong_dan import ten_khong_dau, thu_muc_du_lieu
from .ocr import DUOI_ANH, DUOI_HEIC, mo_tep_anh

_EXIF_NGAY_CHUP = 36867
_EXIF_NGAY = 306
_EXIF_IFD = 0x8769   # khối chứa giờ chụp gốc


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


def _dau_vet(duong_dan: Path | str) -> list[int]:
    st = Path(duong_dan).stat()
    return [st.st_size, st.st_mtime_ns]


def _md5_da_nho(anh_info: dict[str, Any]) -> str:
    """MD5 của ảnh; dùng lại số đã lưu trong chỉ mục nếu tệp chưa đổi (cùng dung lượng, giờ sửa)."""
    try:
        dau_vet = _dau_vet(anh_info.get("duong_dan", ""))
    except OSError:
        return ""
    if not anh_info.get("md5") or anh_info.get("md5_cua") != dau_vet:
        md5 = _md5_anh(anh_info["duong_dan"])
        if not md5:
            return ""
        anh_info["md5"], anh_info["md5_cua"] = md5, dau_vet
    return anh_info["md5"]


def luu_md5_vao_chi_muc(thu_muc_anh: Path | str, ds_anh: list[dict[str, Any]]) -> None:
    """Ghi các MD5 vừa tính vào chi_muc_anh_*.json để lần chạy sau khỏi đọc lại từng ảnh."""
    tep = _tep_bo_nho(Path(thu_muc_anh).resolve())
    try:
        chi_muc = json.loads(tep.read_text(encoding="utf-8"))
        cac_anh = chi_muc["anh"]
    except (OSError, ValueError, KeyError, TypeError):
        return
    moi = {a["duong_dan"]: a for a in ds_anh if a.get("md5_cua")}
    doi = False
    for a in cac_anh:
        b = moi.get(a.get("duong_dan"))
        if b and (a.get("md5"), a.get("md5_cua")) != (b["md5"], b["md5_cua"]):
            a["md5"], a["md5_cua"] = b["md5"], b["md5_cua"]
            doi = True
    if doi:
        tep.write_text(json.dumps(chi_muc, ensure_ascii=False, indent=2), encoding="utf-8")


def _uri_xem(duong_dan: str, tao: bool = True) -> str:
    """Địa chỉ ảnh cho trang HTML. Chrome/Edge không mở được HEIC nên dùng bản JPEG nhỏ trong cache."""
    p = Path(duong_dan)
    if p.suffix.lower() not in DUOI_HEIC:
        return p.as_uri()
    try:
        ma = hashlib.md5(f"{p.as_posix()}|{_dau_vet(p)}".encode()).hexdigest()[:16]
        nho = thu_muc_du_lieu() / "cache" / "xem-truoc" / f"{ma}.jpg"
        if tao and not nho.exists():
            nho.parent.mkdir(parents=True, exist_ok=True)
            with mo_tep_anh(p) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((1200, 1200))
                im.save(nho, quality=80)
        return (nho if nho.exists() else p).as_uri()
    except Exception:   # ảnh hỏng hoặc thiếu pillow-heif: trang vẫn mở được, chỉ ô ảnh này trống
        return p.as_uri()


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
    if not kho_da_dung:
        return []
    md5 = _md5_da_nho(anh_info)
    if not md5 or md5 not in kho_da_dung:
        return []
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
        md5 = _md5_da_nho(a)
        if not md5:
            continue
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
            with mo_tep_anh(tep) as im:
                exif = im.getexif()
                rong, cao = ImageOps.exif_transpose(im).size
                if exif:
                    raw = exif.get_ifd(_EXIF_IFD).get(_EXIF_NGAY_CHUP) or exif.get(_EXIF_NGAY_CHUP) or exif.get(_EXIF_NGAY)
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
    """Chỉ giữ lại `giu_lai` phiên bản _V* gần nhất (mặc định 2: bản mới nhất và bản liền trước), xóa bản cũ hơn (kể cả bản xung đột OneDrive).

    Chỉ đếm phiên bản có file Excel: bản chỉ có HTML xem thử không được đẩy bản Excel liền trước ra khỏi diện giữ lại."""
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

    co_excel = sorted(so for so, ds in cac_phien_ban.items() if any(t.suffix.lower() == ".xlsx" for t in ds))
    if len(co_excel) <= giu_lai:
        return []

    da_xoa: list[Path] = []
    for so_cu in sorted(so for so in cac_phien_ban if so < co_excel[-giu_lai]):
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
    noi_dung = trang_anh([{**a, "uri": _uri_xem(a["duong_dan"])} for a in ds_anh_chon], tieu_de, dang_lam, tong_anh_bo_nho)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(noi_dung, encoding="utf-8")
    return out


def _nen_anh_cho_excel(duong_dan: Path, max_w: int = 660, max_h: int = 480) -> tuple[io.BytesIO, int, int]:
    with mo_tep_anh(duong_dan) as im:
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
    # và ảnh của kỳ trước nằm trong vùng đó; ảnh phía trên (logo, tiêu đề) giữ nguyên
    ws._images = [im for im in ws._images if getattr(getattr(im.anchor, "_from", None), "row", 0) < 7]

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
                with mo_tep_anh(item["duong_dan"]) as im:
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
            "uri": _uri_xem(duong_dan),
            "ten_file": a["ten_file"],
            "thu_muc_con": a.get("thu_muc_con", "."),
            "chu_thich": chu_thich,
            "hang_muc_pl02": a.get("hang_muc_pl02", ""),
            "chon": bool(a.get("chon", False)) and not da_dung_o,
            "da_dung_o": da_dung_o,
        })

    noi_dung = trang_duyet_nhan(du_lieu_js, ds_chon_nhanh, thu_muc_list)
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
                uri = _uri_xem(duong_dan, tao=False) if duong_dan else ""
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

    noi_dung = trang_kho_chu_thich(ds, da_dung_list, chi_muc_list, chu_thich_so_xuong, cache_dir, tep_kho)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(noi_dung, encoding="utf-8")
    return out
