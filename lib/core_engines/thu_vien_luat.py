"""Thư viện tra cứu văn bản pháp luật xây dựng (luật, nghị định, thông tư, QCVN, TCVN).

Cấu trúc trong thư mục dữ liệu:
    thu-vien-phap-ly/
        DANH_MUC.csv     danh mục văn bản cần có (mở bằng Excel, tự bổ sung/sửa được)
        goc/<nhóm>/      file gốc tải về (.pdf, .docx, .doc, ảnh scan)
        md/              bản Markdown để AI tra cứu (tự sinh bằng lệnh `luat nap`)
        RA_SOAT.md       báo cáo rà soát: văn bản nào còn thiếu, file nào chưa có trong danh mục
"""

from __future__ import annotations

import csv
import re
import shutil
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .duong_dan import GOC_PLUGIN, bo_dau, thu_muc_du_lieu

COT = ["nhom", "so_hieu", "ten", "ngay_ban_hanh", "hieu_luc_tu", "tinh_trang", "uu_tien", "ghi_chu", "da_doi_chieu"]
NHOM = ["01-luat", "02-nghi-dinh", "03-thong-tu", "04-quy-chuan", "05-tieu-chuan", "06-dia-phuong", "07-khac"]
DUOI_NAP = {".pdf", ".docx", ".doc", ".rtf", ".md", ".txt", ".jpg", ".jpeg", ".png", ".tif", ".tiff"}
_DIEU = re.compile(r"^\s*(?:#+\s*)?(?:\*\*)?(Điều\s+\d+[a-zđ]?)\s*[.:]", re.I)
_CHUONG = re.compile(r"^\s*(?:\*\*)?((?:Chương|Phần|Mục)\s+[IVXLC\d]+|Phụ lục(?:\s+[IVXLC\d]+[A-Za-z]?)?)\b", re.I)
_SO_HIEU = re.compile(r"\d{1,4}/\d{4}/[A-ZĐ][A-ZĐ0-9]*(?:-[A-ZĐ0-9]+)*|(?:QCVN|TCVN)\s*\d+(?:[-–]\d+)?\s*:\s*\d{4}(?:/[A-Z]+)?")


def goc_thu_vien() -> Path:
    return thu_muc_du_lieu() / "thu-vien-phap-ly"


def khoa(so_hieu: str) -> str:
    """'207/2026/NĐ-CP' -> '207-2026-ND-CP' (dùng so khớp tên file và đặt tên file .md)."""
    return re.sub(r"[^A-Z0-9]+", "-", bo_dau(so_hieu).upper()).strip("-")


@dataclass
class VanBan:
    nhom: str
    so_hieu: str
    ten: str
    ngay_ban_hanh: str = ""
    hieu_luc_tu: str = ""
    tinh_trang: str = ""
    uu_tien: str = ""
    ghi_chu: str = ""
    da_doi_chieu: str = ""

    @property
    def khoa(self) -> str:
        return khoa(self.so_hieu)


def _doc_csv(tep: Path) -> list[VanBan]:
    with open(tep, encoding="utf-8-sig", newline="") as f:
        return [
            VanBan(**{c: (dong.get(c) or "").strip() for c in COT})
            for dong in csv.DictReader(f) if (dong.get("so_hieu") or "").strip()
        ]


def _ghi_csv(tep: Path, ds: list[VanBan]) -> None:
    with open(tep, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(COT)
        for v in ds:
            w.writerow([getattr(v, c) for c in COT])


def khoi_tao() -> Path:
    """Tạo cây thư mục thư viện; chép danh mục gợi ý (hoặc bổ sung dòng mới nếu đã có danh mục)."""
    goc = goc_thu_vien()
    for nhom in NHOM:
        (goc / "goc" / nhom).mkdir(parents=True, exist_ok=True)
    (goc / "md").mkdir(exist_ok=True)
    mau = GOC_PLUGIN / "data" / "danh_muc_van_ban.csv"
    dich = goc / "DANH_MUC.csv"
    if not dich.exists():
        shutil.copyfile(mau, dich)
    else:
        hien_co = _doc_csv(dich)
        da_co = {v.khoa for v in hien_co}
        them = [v for v in _doc_csv(mau) if v.khoa not in da_co]
        if them:
            _ghi_csv(dich, hien_co + them)
            print(f"Đã bổ sung {len(them)} văn bản mới vào danh mục.")
    return goc


def danh_muc() -> list[VanBan]:
    tep = goc_thu_vien() / "DANH_MUC.csv"
    if not tep.exists():
        khoi_tao()
    return _doc_csv(tep)


def _khop_danh_muc(ten_tep: str, dau_van_ban: str, ds: list[VanBan]) -> VanBan | None:
    k_tep = f"-{khoa(ten_tep)}-"
    ung_vien = [v for v in ds if f"-{v.khoa}-" in k_tep]
    if ung_vien:
        return max(ung_vien, key=lambda v: len(v.khoa))
    theo_khoa = {v.khoa: v for v in ds}
    for m in _SO_HIEU.finditer(dau_van_ban):
        v = theo_khoa.get(khoa(m.group(0)))
        if v:
            return v
    return None


def _danh_dau_cau_truc(md: str) -> str:
    """Biến 'Chương…', 'Điều N.' thành tiêu đề Markdown để dễ nhảy tới đúng điều khoản."""
    ra = []
    for dong in md.splitlines():
        tran = dong.strip()
        if tran.startswith("#"):
            ra.append(dong)
        elif _DIEU.match(tran) and len(tran) < 300:
            ra.append(f"### {tran.strip('*')}")
        elif _CHUONG.match(tran) and len(tran) < 120:
            ra.append(f"## {tran.strip('*')}")
        else:
            ra.append(dong)
    return "\n".join(ra)


def nap(lam_lai: bool = False) -> dict[str, int]:
    """Chuyển mọi file trong goc/ sang md/ (bỏ qua file đã chuyển và chưa đổi)."""
    from .cong_trinh import doc_sang_md

    goc = khoi_tao()
    ds = danh_muc()
    dem = {"moi": 0, "bo_qua": 0, "loi": 0, "ocr": 0}
    da_ghi: set[Path] = set()
    for tep in sorted((goc / "goc").rglob("*")):
        if not tep.is_file() or tep.suffix.lower() not in DUOI_NAP or tep.name.startswith(("~$", ".")):
            continue
        khop = _khop_danh_muc(tep.stem, "", ds)
        tep_md = goc / "md" / f"{khop.khoa if khop else khoa(tep.stem)}.md"
        if tep_md.exists() and not lam_lai and tep_md.stat().st_mtime >= tep.stat().st_mtime:
            dem["bo_qua"] += 1
            continue
        try:
            noi_dung, thong_tin = doc_sang_md(tep)
        except Exception as exc:
            dem["loi"] += 1
            print(f"  [LỖI] {tep.name}: {exc}")
            continue
        if khop is None:
            khop = _khop_danh_muc(tep.stem, noi_dung[:3000], ds)
            if khop:
                tep_md = goc / "md" / f"{khop.khoa}.md"
        if tep_md in da_ghi:
            print(f"  [LƯU Ý] {tep.name} trùng số hiệu với file đã nạp – lưu riêng để so sánh.")
            tep_md = tep_md.with_name(f"{tep_md.stem}__{khoa(tep.stem)}.md")
        da_ghi.add(tep_md)
        dau = ["---"]
        if khop:
            dau += [f"so_hieu: {khop.so_hieu}", f"ten: {khop.ten}", f"nhom: {khop.nhom}",
                    f"tinh_trang: {khop.tinh_trang}", f"hieu_luc_tu: {khop.hieu_luc_tu}"]
        else:
            dau += [f"so_hieu: (chưa có trong danh mục) {tep.stem}"]
        dau += [f"tep_goc: {tep.relative_to(goc).as_posix()}", f"ngay_nap: {date.today():%d/%m/%Y}",
                f"so_trang_ocr: {thong_tin.get('so_trang_ocr', 0)}", "---", ""]
        tep_md.write_text("\n".join(dau) + _danh_dau_cau_truc(noi_dung), encoding="utf-8")
        dem["moi"] += 1
        dem["ocr"] += 1 if thong_tin.get("so_trang_ocr") else 0
        print(f"  [OK] {tep.name} -> md/{tep_md.name}" + ("  (có trang OCR, cần soát lại)" if thong_tin.get("so_trang_ocr") else ""))
    return dem


def _dau_md(tep: Path) -> dict[str, str]:
    dau: dict[str, str] = {}
    with open(tep, encoding="utf-8") as f:
        if f.readline().strip() != "---":
            return dau
        for dong in f:
            if dong.strip() == "---":
                break
            if ":" in dong:
                k, v = dong.split(":", 1)
                dau[k.strip()] = v.strip()
    return dau


def ra_soat() -> Path:
    """Đối chiếu danh mục với file đã nạp, ghi RA_SOAT.md và trả về đường dẫn."""
    goc = khoi_tao()
    ds = danh_muc()
    tep_md = {t.stem: t for t in (goc / "md").glob("*.md")}
    da_co = [v for v in ds if v.khoa in tep_md]
    thieu = [v for v in ds if v.khoa not in tep_md]
    ngoai = [t for k, t in tep_md.items() if k not in {v.khoa for v in ds}]
    nghi_ngo = []
    for v in da_co:
        t = tep_md[v.khoa]
        dau = _dau_md(t)
        if t.stat().st_size < 3000:
            nghi_ngo.append((v.so_hieu, "nội dung quá ngắn – có thể file scan chưa OCR được hoặc tải thiếu"))
        elif dau.get("so_trang_ocr", "0") not in ("0", ""):
            nghi_ngo.append((v.so_hieu, f"{dau['so_trang_ocr']} trang đọc bằng OCR – soát lại số liệu, dấu tiếng Việt"))

    def bang(ds_vb: list[VanBan]) -> list[str]:
        dong = ["| Nhóm | Số hiệu | Tên văn bản | Tình trạng | Ưu tiên | Ghi chú |", "|---|---|---|---|---|---|"]
        dong += [f"| {v.nhom} | {v.so_hieu} | {v.ten} | {v.tinh_trang} | {v.uu_tien} | {v.ghi_chu} |" for v in ds_vb]
        return dong

    thieu.sort(key=lambda v: (v.uu_tien or "9", v.nhom))
    ra = [f"# Rà soát thư viện pháp lý ({date.today():%d/%m/%Y})", "",
          f"- Danh mục: {len(ds)} văn bản; đã có file: {len(da_co)}; còn thiếu: {len(thieu)}.",
          f"- File đã nạp nhưng chưa có trong danh mục: {len(ngoai)}.",
          f"- Văn bản chưa đối chiếu nguồn chính thức (cột da_doi_chieu trống): {sum(1 for v in ds if not v.da_doi_chieu)}.", ""]
    ra += ["## 1. Văn bản còn thiếu (xếp theo ưu tiên)", ""] + (bang(thieu) if thieu else ["Không thiếu."]) + [""]
    ra += ["## 2. File đã nạp nhưng chưa có trong danh mục", ""]
    ra += [f"- `md/{t.name}` – thêm một dòng vào DANH_MUC.csv để quản lý tình trạng hiệu lực." for t in ngoai] or ["Không có."]
    ra += ["", "## 3. File cần kiểm tra lại chất lượng", ""]
    ra += [f"- {so}: {ly_do}" for so, ly_do in nghi_ngo] or ["Không có."]
    het = [v for v in da_co if "hết" in v.tinh_trang.lower()]
    ra += ["", "## 4. Văn bản đã hết hiệu lực đang lưu (chỉ dùng cho công trình thuộc diện chuyển tiếp)", ""]
    ra += [f"- {v.so_hieu} – {v.ten} ({v.ghi_chu})" for v in het] or ["Không có."]
    ra += ["", "## 5. Văn bản đã có", ""] + (bang(da_co) if da_co else ["Chưa có văn bản nào."])
    tep = goc / "RA_SOAT.md"
    tep.write_text("\n".join(ra) + "\n", encoding="utf-8")
    return tep


@dataclass
class DoanLuat:
    tep: Path
    so_hieu: str
    tinh_trang: str
    nhan: str          # 'Điều 12. ...' hoặc 'dòng 120-160'
    dong_dau: int
    noi_dung: list[str]


def _tach_doan(tep: Path) -> list[DoanLuat]:
    dau = _dau_md(tep)
    so_hieu = dau.get("so_hieu", tep.stem)
    tinh_trang = dau.get("tinh_trang", "")
    cac_dong = tep.read_text(encoding="utf-8").splitlines()
    doan: list[DoanLuat] = []
    hien = DoanLuat(tep, so_hieu, tinh_trang, "Phần mở đầu", 1, [])
    chuong = ""
    for n, dong in enumerate(cac_dong, 1):
        tran = dong.lstrip("# ").strip()
        la_dieu = bool(_DIEU.match(tran)) and dong.startswith("#")
        la_chuong = dong.startswith("## ") and bool(_CHUONG.match(tran))
        if la_chuong:
            chuong = tran
        if la_dieu or la_chuong or len(hien.noi_dung) >= 80:
            if any(d.strip() for d in hien.noi_dung):
                doan.append(hien)
            nhan = tran if (la_dieu or la_chuong) else f"{hien.nhan.split(' (tiếp')[0]} (tiếp, dòng {n})"
            if la_dieu and chuong.lower().startswith("phụ lục"):
                nhan = f"{chuong} – {tran}"
            hien = DoanLuat(tep, so_hieu, tinh_trang, nhan[:160], n, [])
        hien.noi_dung.append(dong)
    if any(d.strip() for d in hien.noi_dung):
        doan.append(hien)
    return doan


def tim(tu_khoa: str, so_hieu: str | None = None, toi_da: int = 12) -> list[tuple[float, DoanLuat, list[str]]]:
    """Tìm theo từ khóa (không phân biệt hoa thường và dấu). Trả về các điều/đoạn khớp nhất."""
    goc = goc_thu_vien()
    cum = bo_dau(tu_khoa).lower().strip()
    tu = [t for t in re.split(r"\s+", cum) if len(t) > 1]
    loc = khoa(so_hieu) if so_hieu else None
    ket_qua = []
    for tep in sorted((goc / "md").glob("*.md")):
        if loc and loc not in tep.stem:
            continue
        for d in _tach_doan(tep):
            van = bo_dau("\n".join(d.noi_dung)).lower()
            co = [t for t in tu if t in van]
            if len(co) < max(1, (len(tu) * 2 + 2) // 3):
                continue
            diem = len(co) / len(tu) + 2 * van.count(cum) + (0.5 if cum in bo_dau(d.nhan).lower() else 0)
            if "hết" in d.tinh_trang.lower():
                diem -= 0.4
            trich = [x.strip() for x in d.noi_dung if any(t in bo_dau(x).lower() for t in tu) and x.strip()]
            ket_qua.append((diem, d, trich[:4]))
    ket_qua.sort(key=lambda x: -x[0])
    return ket_qua[:toi_da]


def lay_dieu(so_hieu: str, dieu: str) -> list[DoanLuat]:
    """Lấy nguyên văn một điều (vd. '12') hoặc phụ lục (vd. 'Phụ lục IV') của một văn bản."""
    goc = goc_thu_vien()
    tep = goc / "md" / f"{khoa(so_hieu)}.md"
    if not tep.exists():
        ung_vien = [t for t in (goc / "md").glob("*.md") if khoa(so_hieu) in t.stem]
        if not ung_vien:
            raise FileNotFoundError(f"Thư viện chưa có văn bản {so_hieu}. Xem: python -m core_engines luat ra-soat")
        tep = ung_vien[0]
    dieu = dieu.strip()
    mau = f"điều {dieu}".lower() if re.fullmatch(r"\d+[a-zđ]?", dieu) else dieu.lower()
    ra = []
    for d in _tach_doan(tep):
        nhan = d.nhan.lower()
        if re.search(rf"(^|– ){re.escape(mau)}(\.|:|\s|$)", nhan):
            ra.append(d)
    return ra
