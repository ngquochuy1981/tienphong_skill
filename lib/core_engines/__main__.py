"""Dòng lệnh của Core Engines: `python -m core_engines <lệnh> ...`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _utf8() -> None:
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _ghi_hoac_in(noi_dung: str, tep_ra: str | None) -> None:
    if tep_ra:
        p = Path(tep_ra)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(noi_dung, encoding="utf-8")
        print(f"Đã lưu: {p}")
    else:
        print(noi_dung)


def _tep_ra(tep_vao: str, tep_ra: str | None, duoi: str) -> Path:
    return Path(tep_ra) if tep_ra else Path(tep_vao).with_suffix(duoi)


def _lenh_read(a: argparse.Namespace) -> None:
    from .cong_trinh import doc_sang_md

    noi_dung, thong_tin = doc_sang_md(a.file, dung_ocr=not a.khong_ocr, bang=a.bang, dinh_dang=a.format)
    if a.format == "json":
        noi_dung = json.dumps(noi_dung, ensure_ascii=False, indent=2, default=str)
    _ghi_hoac_in(noi_dung, a.output)
    if thong_tin.get("so_trang_ocr"):
        print(f"[LƯU Ý] {thong_tin['so_trang_ocr']} trang đọc bằng OCR – đối chiếu số liệu với bản gốc.", file=sys.stderr)


def _lenh_convert(a: argparse.Namespace) -> None:
    from .cong_trinh import chuyen_thu_muc

    chuyen_thu_muc(a.nguon, a.out, dung_ocr=not a.khong_ocr, lam_lai=a.lam_lai)


def _lenh_md2docx(a: argparse.Namespace) -> None:
    from .xuat_ban import md_sang_docx

    vao = Path(a.input_md)
    ra = md_sang_docx(vao.read_text(encoding="utf-8-sig"), _tep_ra(a.input_md, a.output, ".docx"), thu_muc_goc=vao.resolve().parent)
    print(f"Đã tạo: {ra}")


def _lenh_md2pdf(a: argparse.Namespace) -> None:
    from .xuat_ban import md_sang_pdf

    vao = Path(a.input_md)
    ra = md_sang_pdf(vao.read_text(encoding="utf-8-sig"), _tep_ra(a.input_md, a.output, ".pdf"),
                     thu_muc_goc=vao.resolve().parent, giu_docx=a.kem_docx)
    print(f"Đã tạo: {ra}")


def _lenh_md2xlsx(a: argparse.Namespace) -> None:
    from .xuat_ban import md_sang_xlsx

    ra = md_sang_xlsx(Path(a.input_md).read_text(encoding="utf-8-sig"), _tep_ra(a.input_md, a.output, ".xlsx"))
    print(f"Đã tạo: {ra}")


def _lenh_topdf(a: argparse.Namespace) -> None:
    from .van_phong import office_to_pdf

    ra = office_to_pdf(a.file, a.output)
    if ra is None:
        sys.exit("Không xuất được PDF: máy cần Microsoft Office hoặc LibreOffice. Với báo cáo Markdown, dùng lệnh md2pdf.")
    print(f"Đã tạo: {ra}")


def _lenh_render(a: argparse.Namespace) -> None:
    from . import DocxEngine, ExcelEngine, PdfEngine, PptxEngine

    mau = Path(a.template)
    du_lieu = json.loads(Path(a.data_json).read_text(encoding="utf-8-sig") if Path(a.data_json).exists() else a.data_json)
    duoi = mau.suffix.lower()
    eng = {".docx": DocxEngine, ".xlsx": ExcelEngine, ".xlsm": ExcelEngine, ".pptx": PptxEngine,
           ".html": PdfEngine, ".txt": PdfEngine}.get(duoi)
    if eng is None:
        sys.exit(f"Mẫu {duoi} chưa hỗ trợ điền tự động (dùng .docx, .xlsx, .pptx hoặc .html).")
    print(f"Đã tạo: {eng().generate_from_template(mau, du_lieu, a.output)}")


def _lenh_ocr(a: argparse.Namespace) -> None:
    from . import ocr
    from .Skill_PDF.engine import PdfEngine

    tep = Path(a.file)
    try:
        if tep.suffix.lower() == ".pdf":
            with PdfEngine(tep) as eng:
                chu = eng.ocr_vietnamese(bang=a.bang)
        else:
            chu = ocr.ocr_tep_anh(tep, bang=a.bang)
    except RuntimeError as exc:
        sys.exit(str(exc))
    _ghi_hoac_in(chu, a.output)


def _lenh_luat(a: argparse.Namespace) -> None:
    from . import thu_vien_luat as tv

    if a.viec == "khoi-tao":
        print(f"Thư viện pháp lý: {tv.khoi_tao()}")
    elif a.viec == "nap":
        dem = tv.nap(lam_lai=a.lam_lai)
        print(f"Đã nạp {dem['moi']} văn bản mới, giữ nguyên {dem['bo_qua']}, lỗi {dem['loi']}; {dem['ocr']} văn bản có trang OCR.")
        print(f"Báo cáo rà soát: {tv.ra_soat()}")
    elif a.viec == "ra-soat":
        tep = tv.ra_soat()
        print(tep.read_text(encoding="utf-8"))
        print(f"(Đã lưu tại {tep})")
    elif a.viec == "danh-muc":
        co = {t.stem for t in (tv.goc_thu_vien() / "md").glob("*.md")}
        print("| Có file | Nhóm | Số hiệu | Tên | Tình trạng | Hiệu lực từ |\n|---|---|---|---|---|---|")
        for v in tv.danh_muc():
            print(f"| {'x' if v.khoa in co else ''} | {v.nhom} | {v.so_hieu} | {v.ten} | {v.tinh_trang} | {v.hieu_luc_tu} |")
    elif a.viec == "tim":
        ket_qua = tv.tim(" ".join(a.tu_khoa), so_hieu=a.so_hieu, toi_da=a.toi_da)
        if not ket_qua:
            print("Không tìm thấy trong thư viện. Không được tự suy đoán điều khoản – kiểm tra văn bản đã nạp chưa: luat ra-soat")
            return
        for _, d, trich in ket_qua:
            canh_bao = "  ⚠ HẾT HIỆU LỰC" if "hết" in d.tinh_trang.lower() else ""
            print(f"\n## {d.so_hieu} – {d.nhan}{canh_bao}\n   {d.tep}:{d.dong_dau}")
            for t in trich:
                print(f"   > {t[:300]}")
    elif a.viec == "dieu":
        try:
            cac_doan = tv.lay_dieu(a.so_hieu_vb, " ".join(a.dieu))
        except FileNotFoundError as exc:
            sys.exit(str(exc))
        if not cac_doan:
            sys.exit(f"Không thấy '{' '.join(a.dieu)}' trong {a.so_hieu_vb}. Thử: luat tim \"<từ khóa>\" --so-hieu {a.so_hieu_vb}")
        for d in cac_doan:
            if "hết" in d.tinh_trang.lower():
                print(f"⚠ {d.so_hieu} đã HẾT HIỆU LỰC – chỉ áp dụng cho trường hợp chuyển tiếp.")
            print(f"[{d.so_hieu}] {d.tep}:{d.dong_dau}\n" + "\n".join(d.noi_dung) + "\n")


def _lenh_congtrinh(a: argparse.Namespace) -> None:
    from .cong_trinh import tao_cong_trinh
    from .duong_dan import thu_muc_du_lieu

    if a.viec == "tao":
        goc = tao_cong_trinh(" ".join(a.ten))
        print(f"Thư mục công trình: {goc}\nĐiền thông tin tại: {goc / '00-thong-tin' / 'thong_tin_cong_trinh.yaml'}")
    else:
        goc = thu_muc_du_lieu() / "cong-trinh"
        for thu_muc in sorted(p for p in goc.glob("*") if p.is_dir()):
            print(thu_muc)


def _lenh_mau(a: argparse.Namespace) -> None:
    from .cong_trinh import liet_ke_mau
    from .duong_dan import thu_muc_du_lieu

    ds = liet_ke_mau()
    if not ds:
        print(f"Chưa có mẫu nào. Đặt file mẫu Word/Excel vào: {thu_muc_du_lieu() / 'mau'}")
        return
    for m in ds:
        cach = f"điền tự động bằng lệnh render, biến: {', '.join(m['bien'])}" if m["bien"] else "mẫu thường – đọc cấu trúc rồi viết theo"
        print(f"[{m['loai']}] {m['tep']}\n    {cach}")


def _lenh_tuan(a: argparse.Namespace) -> None:
    from .bao_cao_tuan import lap_bao_cao, tao_phieu

    if a.viec == "phieu":
        print(f"Đã tạo phiếu nhập: {tao_phieu(a.cong_trinh, a.tu, so=a.so, ky_truoc=a.ky_truoc)}")
    else:
        for tep in lap_bao_cao(a.phieu):
            print(f"Đã tạo: {tep}")


def _lenh_nhatky(a: argparse.Namespace) -> None:
    from .nhat_ky import lenh_xuat

    for tep in lenh_xuat(a.cong_trinh, a.tu, a.den, a.nhat_ky, a.atld, a.vsmt):
        print(f"Đã tạo: {tep}")


def _lenh_homnay(a: argparse.Namespace) -> None:
    from .hom_nay import ra_soat

    print(ra_soat(a.cong_trinh, a.ngay))


def _lenh_kiem_tra(a: argparse.Namespace) -> None:
    import importlib

    from . import ocr
    from .cong_trinh import khoi_tao_du_lieu
    from .van_phong import _com, tim_soffice

    print(f"Python {sys.version.split()[0]} tại {sys.executable}")
    for mod, ten in [("docx", "python-docx"), ("docxtpl", "docxtpl"), ("openpyxl", "openpyxl"), ("pptx", "python-pptx"),
                     ("pdfplumber", "pdfplumber"), ("pypdf", "pypdf"), ("fitz", "pymupdf"), ("reportlab", "reportlab"),
                     ("PIL", "pillow"), ("yaml", "pyyaml"), ("pytesseract", "pytesseract")]:
        try:
            importlib.import_module(mod)
            print(f"  [OK] {ten}")
        except ImportError:
            print(f"  [THIẾU] {ten}  ->  pip install {ten}")
    ok, thong_bao = ocr.san_sang()
    print(f"  [{'OK' if ok else 'THIẾU'}] OCR tiếng Việt: {thong_bao}")
    word = _com("Word.Application")
    if word is not None:
        word.Quit()
    xuat_pdf = "Microsoft Word" if word is not None else ("LibreOffice" if tim_soffice() else None)
    print(f"  [{'OK' if xuat_pdf else 'LƯU Ý'}] Xuất PDF: {xuat_pdf or 'không có Word/LibreOffice – md2pdf sẽ tự dựng PDF (trình bày đơn giản hơn)'}")
    print(f"Thư mục dữ liệu: {khoi_tao_du_lieu()}")


def main() -> None:
    _utf8()
    p = argparse.ArgumentParser(prog="python -m core_engines", description="Đọc tài liệu sang Markdown và xuất báo cáo Word/PDF/Excel.")
    sub = p.add_subparsers(dest="lenh", required=True)

    s = sub.add_parser("read", help="Đọc một file (.docx .xlsx .pdf .pptx .doc .xls, ảnh) sang Markdown")
    s.add_argument("file")
    s.add_argument("--format", choices=["md", "json", "text"], default="md")
    s.add_argument("--output", "-o")
    s.add_argument("--khong-ocr", action="store_true", help="Không OCR trang scan/ảnh")
    s.add_argument("--bang", action="store_true", help="Ảnh chụp bảng số liệu: giữ hàng lối")
    s.set_defaults(ham=_lenh_read)

    s = sub.add_parser("convert", help="Chuyển cả thư mục đầu vào sang .md (kèm _MUC_LUC.md)")
    s.add_argument("nguon")
    s.add_argument("--out")
    s.add_argument("--khong-ocr", action="store_true")
    s.add_argument("--lam-lai", action="store_true", help="Chuyển lại cả file đã chuyển")
    s.set_defaults(ham=_lenh_convert)

    for ten, ham, mo_ta in [("md2docx", _lenh_md2docx, "Markdown -> Word"), ("md2pdf", _lenh_md2pdf, "Markdown -> PDF"),
                            ("md2xlsx", _lenh_md2xlsx, "Các bảng trong Markdown -> Excel")]:
        s = sub.add_parser(ten, help=mo_ta)
        s.add_argument("input_md")
        s.add_argument("output", nargs="?")
        if ten == "md2pdf":
            s.add_argument("--kem-docx", action="store_true", help="Giữ thêm bản .docx cạnh file PDF")
        s.set_defaults(ham=ham)

    s = sub.add_parser("topdf", help="Word/Excel/PowerPoint -> PDF (cần Office hoặc LibreOffice)")
    s.add_argument("file")
    s.add_argument("output", nargs="?")
    s.set_defaults(ham=_lenh_topdf)

    s = sub.add_parser("render", help="Điền dữ liệu JSON vào mẫu có {{biến}}")
    s.add_argument("template")
    s.add_argument("data_json")
    s.add_argument("output")
    s.set_defaults(ham=_lenh_render)

    s = sub.add_parser("ocr", help="OCR tiếng Việt toàn bộ file ảnh hoặc PDF scan")
    s.add_argument("file")
    s.add_argument("--output", "-o")
    s.add_argument("--bang", action="store_true")
    s.set_defaults(ham=_lenh_ocr)

    s = sub.add_parser("luat", help="Thư viện pháp lý xây dựng")
    con = s.add_subparsers(dest="viec", required=True)
    con.add_parser("khoi-tao", help="Tạo thư mục thư viện và danh mục")
    n = con.add_parser("nap", help="Chuyển file trong goc/ sang md/ rồi rà soát")
    n.add_argument("--lam-lai", action="store_true")
    con.add_parser("ra-soat", help="Văn bản còn thiếu, file ngoài danh mục, file cần kiểm tra")
    con.add_parser("danh-muc", help="In danh mục văn bản")
    n = con.add_parser("tim", help="Tìm điều khoản theo từ khóa")
    n.add_argument("tu_khoa", nargs="+")
    n.add_argument("--so-hieu")
    n.add_argument("--toi-da", type=int, default=12)
    n = con.add_parser("dieu", help="In nguyên văn một điều/phụ lục: luat dieu 207/2026/NĐ-CP 12")
    n.add_argument("so_hieu_vb")
    n.add_argument("dieu", nargs="+")
    s.set_defaults(ham=_lenh_luat)

    s = sub.add_parser("congtrinh", help="Thư mục hồ sơ công trình")
    con = s.add_subparsers(dest="viec", required=True)
    n = con.add_parser("tao")
    n.add_argument("ten", nargs="+")
    con.add_parser("liet-ke")
    s.set_defaults(ham=_lenh_congtrinh)

    s = sub.add_parser("mau", help="Liệt kê mẫu báo cáo trong thư mục mau/")
    s.set_defaults(ham=_lenh_mau)

    s = sub.add_parser("tuan", help="Báo cáo tuần: tạo phiếu nhập, rồi lập báo cáo + phụ lục")
    con = s.add_subparsers(dest="viec", required=True)
    n = con.add_parser("phieu", help="tuan phieu <thư mục công trình> --tu dd/mm/yyyy")
    n.add_argument("cong_trinh")
    n.add_argument("--tu", required=True, help="Một ngày bất kỳ trong tuần báo cáo")
    n.add_argument("--so", help="Số báo cáo, vd 01.6")
    n.add_argument("--ky-truoc", help="File phụ lục kỳ trước để cộng lũy kế")
    n = con.add_parser("lap", help="tuan lap <phiếu đã nhập.xlsx>")
    n.add_argument("phieu")
    s.set_defaults(ham=_lenh_tuan)

    s = sub.add_parser("nhatky", help="Nhật ký TVGS: bảng Excel nhật ký -> Word theo mẫu, mỗi ngày một trang")
    s.add_argument("cong_trinh", help="thư mục công trình")
    s.add_argument("--tu", required=True, help="từ ngày dd/mm/yyyy")
    s.add_argument("--den", required=True, help="đến ngày dd/mm/yyyy")
    s.add_argument("--nhat-ky", help="file Excel nhật ký (mặc định: file có chữ 'Nhật ký' trong 01-dau-vao)")
    s.add_argument("--atld", choices=["Đạt", "Không đạt"], help="đánh dấu ATLĐ cho các ngày Excel để trống")
    s.add_argument("--vsmt", choices=["Tốt", "Trung bình", "Xấu"], help="đánh dấu VSMT cho các ngày Excel để trống")
    s.set_defaults(ham=_lenh_nhatky)

    s = sub.add_parser("homnay", help="Việc còn thiếu: nhật ký, báo cáo tuần, lịch nghiệm thu 3 ngày tới")
    s.add_argument("cong_trinh", nargs="?", help="thư mục công trình (bỏ trống = tất cả)")
    s.add_argument("--ngay", help="xem như hôm nay là ngày dd/mm/yyyy")
    s.set_defaults(ham=_lenh_homnay)

    s = sub.add_parser("kiem-tra", help="Kiểm tra cài đặt và tạo thư mục dữ liệu")
    s.set_defaults(ham=_lenh_kiem_tra)

    a = p.parse_args()
    try:
        a.ham(a)
    except PermissionError as exc:
        sys.exit(f"[LỖI] Không ghi/đọc được file {exc.filename}. Thường do file đang mở trong Word/Excel: "
                 "đóng file rồi chạy lại.")
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        sys.exit(f"[LỖI] {exc}")


if __name__ == "__main__":
    main()
