#!/usr/bin/env python3
"""Lấy skills/humanizer/SKILL.md từ repo gốc blader/humanizer, đúng bản đã ghim.

SKILL.md là chỉ dẫn cho AI nên không tự lấy bản mới nhất: chỉ ghi khi nội dung khớp SHA-256.

    python scripts/cap_nhat_humanizer.py                      khôi phục đúng bản đã ghim
    python scripts/cap_nhat_humanizer.py --commit <40 ký tự>  xem bản khác thay đổi gì (không ghi)

Muốn nâng bản: xem bằng --commit, đọc hết phần thay đổi, sửa COMMIT và SHA256 bên dưới, rồi chạy lại không tham số.
"""

import argparse
import difflib
import hashlib
import os
import pathlib
import re
import sys
import urllib.request

URL = "https://raw.githubusercontent.com/blader/humanizer/{}/SKILL.md"
COMMIT = "3e5f816b5609c4002aebb69f12c6476fe3347d0a"   # phiên bản 4.0.0, 19/11/2026
SHA256 = "3013910ef5433dab12f0d2b86d9cf9e3421a253ef986518a68ef07aa29629bdc"
ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = ROOT / "skills" / "humanizer" / "SKILL.md"


def extract_version(text: str) -> str:
    m = re.search(r'^\s*version:\s*["\']?([^"\'\n]+)["\']?', text, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def tai(commit: str) -> bytes:
    url = URL.format(commit)
    print(f"Đang tải {url} ...")
    try:
        with urllib.request.urlopen(url, timeout=20) as resp:
            return resp.read()
    except Exception as exc:
        sys.exit(f"[LỖI] Không tải được từ GitHub: {exc}")


def main() -> None:
    for luong in (sys.stdout, sys.stderr):
        luong.reconfigure(encoding="utf-8", errors="replace")   # phần thay đổi có ký tự console Windows không in được
    p = argparse.ArgumentParser(description="Lấy SKILL.md của humanizer theo bản đã ghim.")
    p.add_argument("--commit", help="xem thay đổi của một commit khác (đủ 40 ký tự), không ghi file")
    a = p.parse_args()
    if a.commit and not re.fullmatch(r"[0-9a-f]{40}", a.commit):
        p.error("--commit cần mã commit đủ 40 ký tự; tên nhánh và tag có thể bị trỏ sang nội dung khác")

    noi_dung = tai(a.commit or COMMIT)
    ma = hashlib.sha256(noi_dung).hexdigest()
    hien_tai = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""

    if a.commit:
        moi = noi_dung.decode("utf-8", errors="replace")
        print("\n".join(difflib.unified_diff(hien_tai.splitlines(), moi.splitlines(), "đang dùng", a.commit[:10], lineterm="")))
        print(f"\nPhiên bản: {extract_version(hien_tai)} -> {extract_version(moi)}\nCOMMIT = \"{a.commit}\"\nSHA256 = \"{ma}\"")
        print("Chưa ghi gì. Đọc kỹ phần thay đổi; đồng ý thì chép hai dòng trên vào script này rồi chạy lại không tham số.")
        return

    if ma != SHA256:
        sys.exit(f"[LỖI] Nội dung tải về không khớp SHA-256 đã ghim, giữ nguyên file cũ.\n  ghim:   {SHA256}\n  tải về: {ma}")
    if TARGET.exists() and TARGET.read_bytes() == noi_dung:
        print(f"[OK] {TARGET} đã đúng bản ghim ({extract_version(hien_tai)}).")
        return
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    tam = TARGET.with_name(TARGET.name + ".tmp")
    tam.write_bytes(noi_dung)
    os.replace(tam, TARGET)
    print(f"[OK] Đã ghi {TARGET}")
    print(f"     Phiên bản: {extract_version(hien_tai)} -> {extract_version(noi_dung.decode('utf-8'))}")
    print("     Bước tiếp theo: chạy 'git diff' để kiểm tra trước khi commit.")


if __name__ == "__main__":
    main()
