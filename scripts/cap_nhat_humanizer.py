#!/usr/bin/env python3
"""Đồng bộ file skills/humanizer/SKILL.md mới nhất từ repo gốc blader/humanizer."""

import pathlib
import re
import sys
import urllib.request

UPSTREAM_URL = "https://raw.githubusercontent.com/blader/humanizer/main/SKILL.md"
ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = ROOT / "skills" / "humanizer" / "SKILL.md"


def extract_version(text: str) -> str:
    m = re.search(r'^\s*version:\s*["\']?([^"\'\n]+)["\']?', text, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def main() -> None:
    old_ver = extract_version(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else "none"
    print(f"Đang tải SKILL.md mới nhất từ {UPSTREAM_URL} ...")
    try:
        with urllib.request.urlopen(UPSTREAM_URL, timeout=20) as resp:
            content = resp.read().decode("utf-8")
    except Exception as exc:
        print(f"[LỖI] Không tải được từ GitHub: {exc}", file=sys.stderr)
        sys.exit(1)

    if "name: humanizer" not in content[:500]:
        print("[LỖI] Nội dung tải về không đúng định dạng SKILL.md của humanizer.", file=sys.stderr)
        sys.exit(1)

    new_ver = extract_version(content)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(content, encoding="utf-8")

    print(f"[OK] Đã cập nhật {TARGET}")
    print(f"     Phiên bản: {old_ver} -> {new_ver} ({len(content):,} bytes)")
    print("     Bước tiếp theo: chạy 'git diff' để kiểm tra, rồi commit & push.")


if __name__ == "__main__":
    main()
