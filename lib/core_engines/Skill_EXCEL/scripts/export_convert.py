"""
export_convert.py – Xuất file Excel sang PDF hoặc CSV.

Nâng cấp v2:
  - --orientation landscape|portrait  : kiểm soát chiều in trước khi convert PDF
  - --fit-to-page                      : co vừa 1 trang rộng khi in
  - --header-text "..."                : thêm tiêu đề in ở đầu trang

Cách dùng:
  # Chuyển Excel sang PDF (portrait, mặc định)
  python scripts/export_convert.py --input report.xlsx --format pdf

  # Landscape (thích hợp bảng nhiều cột)
  python scripts/export_convert.py --input report.xlsx --format pdf --orientation landscape

  # Fit-to-page + tiêu đề in
  python scripts/export_convert.py --input report.xlsx --format pdf \
      --orientation landscape --fit-to-page --header-text "Báo cáo tháng 11/2026"

  # Chuyển sang CSV
  python scripts/export_convert.py --input report.xlsx --format csv
"""

import argparse
import os
import subprocess
import sys
import shutil

for _luong in (sys.stdout, sys.stderr):   # console Windows không in được hết tiếng Việt, emoji
    if hasattr(_luong, "reconfigure"):
        _luong.reconfigure(encoding="utf-8", errors="replace")

try:
    from openpyxl import load_workbook
    from openpyxl.worksheet.properties import PageSetupProperties
except ImportError:
    print("❌ Chưa cài openpyxl. Chạy: pip install openpyxl")
    sys.exit(1)


def _find_soffice() -> str:
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/bin/soffice",
        "/usr/local/bin/soffice",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    # Thử tìm trong PATH
    found = shutil.which("soffice")
    if found:
        return found
    return None


def setup_page(excel_path: str, orientation: str, fit_to_page: bool,
               header_text: str) -> str:
    """
    Đọc file Excel, cài page setup, lưu ra file tạm.
    Trả về đường dẫn file tạm.
    """
    wb = load_workbook(excel_path)
    for ws in wb.worksheets:
        ws.page_setup.orientation = orientation
        if fit_to_page:
            ws.page_setup.fitToWidth  = 1
            ws.page_setup.fitToHeight = 0
            # không dùng ws.page_setup.fitToPage: lỗi AttributeError với file đã có sẵn thiết lập in
            ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_margins.left   = 0.5
        ws.page_margins.right  = 0.5
        ws.page_margins.top    = 0.75
        ws.page_margins.bottom = 0.75
        ws.print_options.horizontalCentered = True

        if header_text:
            ws.oddHeader.center.text = header_text
            ws.oddHeader.center.font = "Arial,Bold"
            ws.oddHeader.center.size = 10
            ws.oddFooter.right.text  = "Trang &P / &N"
            ws.oddFooter.right.font  = "Arial"
            ws.oddFooter.right.size  = 9

    # Lưu ra file tạm cùng thư mục để LibreOffice có thể đọc
    base, ext  = os.path.splitext(excel_path)
    tmp_path   = f"{base}_print_setup{ext}"
    wb.save(tmp_path)
    return tmp_path


def convert_to_pdf(excel_path: str, output_dir: str,
                   orientation: str = "portrait",
                   fit_to_page: bool = False,
                   header_text: str = "") -> str | None:
    soffice = _find_soffice()
    if not soffice:
        print("❌ LibreOffice (soffice) không tìm thấy.")
        print("   Cài đặt: https://www.libreoffice.org/download/ (hoặc dùng: python -m core_engines topdf <file>)")
        sys.exit(1)

    # Cài page setup nếu cần
    work_path  = excel_path
    tmp_created = False
    if orientation != "portrait" or fit_to_page or header_text:
        work_path   = setup_page(excel_path, orientation, fit_to_page, header_text)
        tmp_created = True
        print(f"  Page setup: {orientation}, fit={fit_to_page}")

    print(f"  Đang convert → PDF: {os.path.basename(work_path)}")
    cmd = [soffice, "--headless", "--convert-to", "pdf", "--outdir", output_dir, work_path]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        base_name = os.path.splitext(os.path.basename(work_path))[0]
        pdf_path  = os.path.join(output_dir, f"{base_name}.pdf")

        # Rename để bỏ hậu tố _print_setup
        if tmp_created:
            real_base = os.path.splitext(os.path.basename(excel_path))[0]
            real_pdf  = os.path.join(output_dir, f"{real_base}.pdf")
            if os.path.exists(pdf_path):
                os.replace(pdf_path, real_pdf)
                pdf_path = real_pdf
            os.remove(work_path)

        if os.path.exists(pdf_path):
            print(f"✅ PDF: {pdf_path}")
            return pdf_path
        else:
            print("❌ LibreOffice chạy thành công nhưng không thấy file PDF.")
            return None
    except subprocess.TimeoutExpired:
        print("❌ LibreOffice timeout (>60s). Thử chạy lại với file nhỏ hơn.")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"❌ Lỗi convert PDF: {e.stderr.decode('utf-8', errors='ignore')}")
        sys.exit(1)
    finally:
        if tmp_created and os.path.exists(work_path):
            try:
                os.remove(work_path)
            except OSError:
                pass


def convert_to_csv(excel_path: str, sheet: str = None) -> str:
    try:
        import pandas as pd
        df        = pd.read_excel(excel_path, sheet_name=sheet or 0)
        base_name = os.path.splitext(excel_path)[0]
        csv_path  = f"{base_name}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"✅ CSV: {csv_path}")
        return csv_path
    except ImportError:
        print("❌ Chưa cài pandas. Chạy: pip install pandas")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Lỗi convert CSV: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Xuất file Excel sang PDF hoặc CSV.")
    parser.add_argument("--input",       required=True, help="File .xlsx đầu vào")
    parser.add_argument("--format",      required=True, choices=["pdf", "csv"])
    parser.add_argument("--orientation", choices=["portrait", "landscape"], default="portrait",
                        help="Chiều in PDF (mặc định: portrait)")
    parser.add_argument("--fit-to-page", action="store_true",
                        help="Co vừa 1 trang rộng khi in")
    parser.add_argument("--header-text", default="",
                        help="Tiêu đề in ở đầu trang, VD: 'Báo cáo tháng 11/2026'")
    parser.add_argument("--sheet",       help="Sheet cần xuất CSV (mặc định: sheet đầu tiên)")

    args       = parser.parse_args()
    input_path = os.path.abspath(args.input)

    if not os.path.isfile(input_path):
        print(f"❌ Không tìm thấy file: {input_path}")
        sys.exit(1)

    if args.format == "pdf":
        convert_to_pdf(
            input_path,
            output_dir    = os.path.dirname(input_path),
            orientation   = args.orientation,
            fit_to_page   = args.fit_to_page,
            header_text   = args.header_text,
        )
    elif args.format == "csv":
        convert_to_csv(input_path, sheet=args.sheet)


if __name__ == "__main__":
    main()
