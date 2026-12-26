#!/usr/bin/env python3
"""Cài đặt plugin xd-core-engines (Windows là chính; chạy được trên macOS/Linux).

1. Kiểm tra Python >= 3.10
2. Cài thư viện Python còn thiếu, đúng phiên bản ghi trong requirements.txt
3. Đăng ký module `core_engines` (file xd_core_engines.pth trong user site-packages)
4. Cài OCR tiếng Việt: Tesseract + dữ liệu ngôn ngữ vie/eng (kiểm tra SHA-256)
5. Tạo thư mục dữ liệu ~/TVGS-XayDung và chạy kiểm tra
"""

import hashlib
import os
import pathlib
import shutil
import site
import subprocess
import sys
import urllib.request

GOC = pathlib.Path(__file__).resolve().parent.parent
THU_VIEN = [
    ("docx", "python-docx"), ("docxtpl", "docxtpl"), ("openpyxl", "openpyxl"), ("pptx", "python-pptx"),
    ("pypdf", "pypdf"), ("pdfplumber", "pdfplumber"), ("reportlab", "reportlab"), ("jinja2", "jinja2"),
    ("PIL", "pillow"), ("yaml", "pyyaml"), ("pymupdf", "pymupdf"), ("pytesseract", "pytesseract"),
    ("pillow_heif", "pillow-heif"), ("pandas", "pandas"), ("matplotlib", "matplotlib"), ("seaborn", "seaborn"),
]
if sys.platform == "win32":
    THU_VIEN.append(("win32com", "pywin32"))
PHIEN_BAN_GOI = GOC / "requirements.txt"
# Ghim theo commit của bản phát hành 4.1.0. Đổi commit thì phải đổi cả SHA-256.
TESSDATA = ("https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/"
            "e2aad9b983032bb1beff9133104a67cdbb87ca4d/{}.traineddata")
TESSDATA_SHA256 = {
    "vie": "b6b49293d95d0b6dbd8780174627e82c75be957b6f4ed9862155540d6b00bb45",
    "eng": "8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba",
}


def bao(thong_bao, ok=True):
    print(f"  {'[OK]' if ok else '[LƯU Ý]'} {thong_bao}")


def cai_thu_vien():
    thieu = []
    for mod, goi in THU_VIEN:
        try:
            __import__(mod)
        except ImportError:
            thieu.append(goi)
    if not thieu:
        return bao("Đã đủ thư viện Python.")
    print(f"-> Cài thư viện còn thiếu: {', '.join(thieu)}")
    ghim = ["-c", str(PHIEN_BAN_GOI)]
    loi = []
    for goi in thieu:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--quiet", *ghim, goi])
        if r.returncode != 0:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *ghim, goi])
        bao(goi, ok=r.returncode == 0)
        if r.returncode != 0:
            loi.append(goi)
    if loi:
        bao(f"Chưa cài được: {', '.join(loi)}. Kiểm tra mạng rồi chạy lại. Nếu vẫn lỗi, có thể phiên bản ghim trong "
            f"requirements.txt chưa hỗ trợ Python {sys.version_info[0]}.{sys.version_info[1]}: dùng Python 3.12.", ok=False)


def dang_ky_module():
    thu_muc = pathlib.Path(site.getusersitepackages())
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "xd_core_engines.pth").write_text(str(GOC / "lib"), encoding="utf-8")
    bao(f"Đã đăng ký core_engines -> {GOC / 'lib'}")


def _sha256(tep):
    h = hashlib.sha256()
    with open(tep, "rb") as f:
        while khuc := f.read(1 << 20):
            h.update(khuc)
    return h.hexdigest()


def tai_tep(url, dich, sha256):
    """Tải về file tạm, đúng SHA-256 mới đổi tên thành `dich`. Lỗi giữa chừng thì `dich` cũ còn nguyên."""
    tam = dich.with_name(dich.name + ".tmp")
    try:
        with urllib.request.urlopen(url, timeout=60) as nguon, open(tam, "wb") as f:
            shutil.copyfileobj(nguon, f, 1 << 20)
        if _sha256(tam) != sha256:
            raise ValueError("file tải về không khớp SHA-256 (tải thiếu hoặc nội dung đã bị thay đổi)")
        os.replace(tam, dich)
    finally:
        tam.unlink(missing_ok=True)


def cai_ocr():
    sys.path.insert(0, str(GOC / "lib"))
    from core_engines import ocr

    if not ocr.tim_tesseract():
        if sys.platform == "win32" and shutil.which("winget"):
            print("-> Cài Tesseract OCR bằng winget (có thể hỏi quyền quản trị)...")
            subprocess.run(["winget", "install", "-e", "--id", "UB-Mannheim.TesseractOCR",
                            "--accept-source-agreements", "--accept-package-agreements"])
        if not ocr.tim_tesseract():
            bao("Chưa cài được Tesseract. Tải bộ cài tại https://github.com/UB-Mannheim/tesseract/wiki "
                "rồi chạy lại file cài đặt này. Thiếu OCR thì vẫn đọc được Word/Excel/PDF có lớp chữ.", ok=False)
    thu_muc = GOC / "tessdata"
    thu_muc.mkdir(exist_ok=True)
    for ngon_ngu, sha256 in TESSDATA_SHA256.items():
        dich = thu_muc / f"{ngon_ngu}.traineddata"
        if dich.exists() and _sha256(dich) == sha256:
            continue
        try:
            print(f"-> Tải dữ liệu OCR '{ngon_ngu}'...")
            tai_tep(TESSDATA.format(ngon_ngu), dich, sha256)
        except Exception as exc:
            con_cu = " Vẫn giữ file đang có, nhưng file đó không khớp bản chuẩn." if dich.exists() else ""
            bao(f"Không tải được dữ liệu OCR '{ngon_ngu}': {exc}.{con_cu}", ok=False)
    ok, thong_bao = ocr.san_sang()
    bao(f"OCR tiếng Việt: {thong_bao}", ok=ok)


def main():
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    print("=" * 62)
    print("  CÀI ĐẶT XD CORE ENGINES – trợ lý tài liệu cho tư vấn giám sát")
    print("=" * 62)
    v = sys.version_info
    if v < (3, 10):
        sys.exit(f"Python {v.major}.{v.minor} quá cũ, cần từ 3.10 trở lên.")
    bao(f"Python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    cai_thu_vien()
    dang_ky_module()
    cai_ocr()
    print("\n-> Kiểm tra:")
    r = subprocess.run([sys.executable, "-m", "core_engines", "kiem-tra"])
    if r.returncode != 0:
        bao("Lệnh kiểm tra báo lỗi – chụp màn hình này gửi người hỗ trợ.", ok=False)
    print("=" * 62)
    print("Xong. Khởi động lại Antigravity để nhận plugin.")


if __name__ == "__main__":
    main()
