#!/usr/bin/env python3
"""Cài đặt plugin xd-core-engines (Windows là chính; chạy được trên macOS/Linux).

1. Kiểm tra Python >= 3.9
2. Cài thư viện Python còn thiếu
3. Đăng ký module `core_engines` (file xd_core_engines.pth trong user site-packages)
4. Cài OCR tiếng Việt: Tesseract + dữ liệu ngôn ngữ vie/eng
5. Tạo thư mục dữ liệu ~/TVGS-XayDung và chạy kiểm tra
"""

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
    ("PIL", "pillow"), ("yaml", "pyyaml"), ("fitz", "pymupdf"), ("pytesseract", "pytesseract"),
    ("pillow_heif", "pillow-heif"), ("pandas", "pandas"), ("matplotlib", "matplotlib"),
]
if sys.platform == "win32":
    THU_VIEN.append(("win32com", "pywin32"))
TESSDATA = "https://github.com/tesseract-ocr/tessdata_best/raw/main/{}.traineddata"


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
    for goi in thieu:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "--quiet", goi])
        if r.returncode != 0:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", goi])
        bao(goi, ok=r.returncode == 0)


def dang_ky_module():
    thu_muc = pathlib.Path(site.getusersitepackages())
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "xd_core_engines.pth").write_text(str(GOC / "lib"), encoding="utf-8")
    bao(f"Đã đăng ký core_engines -> {GOC / 'lib'}")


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
    for ngon_ngu in ("vie", "eng"):
        dich = thu_muc / f"{ngon_ngu}.traineddata"
        if dich.exists() and dich.stat().st_size > 100_000:
            continue
        try:
            print(f"-> Tải dữ liệu OCR '{ngon_ngu}'...")
            urllib.request.urlretrieve(TESSDATA.format(ngon_ngu), dich)
        except Exception as exc:
            dich.unlink(missing_ok=True)
            bao(f"Không tải được dữ liệu OCR '{ngon_ngu}': {exc}", ok=False)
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
    if v < (3, 9):
        sys.exit(f"Python {v.major}.{v.minor} quá cũ, cần từ 3.9 trở lên.")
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
