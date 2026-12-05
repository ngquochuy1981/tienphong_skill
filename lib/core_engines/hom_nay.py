"""'Hôm nay cần gì': rà từng công trình, liệt kê việc còn thiếu. Chỉ đọc, không sửa file nào."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from .cau_hinh import ngay_bao_cao_dau, tim_mau
from .duong_dan import thu_muc_du_lieu

SO_TUAN_XEM = 4


def _ds_ngay(ds: list[date]) -> str:
    chu = ", ".join(f"{d:%d/%m}" for d in ds[-10:])
    return chu if len(ds) <= 10 else f"{len(ds)} ngày, gần nhất: {chu}"


def _nhat_ky(ct: Path, nay: date) -> list[str]:
    from .nhat_ky import doc_nhat_ky, tim_file_nhat_ky

    try:
        tep = tim_file_nhat_ky(ct)
    except FileNotFoundError:
        return ["Nhật ký: chưa có file Excel nhật ký trong 01-dau-vao."]
    dong = {d["ngay"]: d for d in doc_nhat_ky(tep, date(2000, 1, 1), nay)}
    if not dong:
        return ["Nhật ký: file Excel chưa có ngày nào tính đến hôm nay."]
    dau = min(dong)
    thieu = [n for i in range((nay - dau).days + 1)
             if (n := dau + timedelta(days=i)) not in dong or not str(dong[n].get("cong_viec") or "").strip()]
    return [f"Nhật ký: chưa ghi {_ds_ngay(thieu)}."] if thieu else []


def _trong_phieu(phieu: Path) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(phieu, data_only=True, read_only=True)

    def dem(sheet: str, cot_ten: int, cot_nhap: int) -> int:
        return sum(1 for h in wb[sheet].iter_rows(min_row=2, values_only=True)
                   if h[cot_ten] and h[cot_nhap] in (None, ""))

    kq = f"{dem('Danh_gia', 0, 2)} ô đánh giá, {dem('Nghiem_thu', 1, 4)} kết quả nghiệm thu"
    wb.close()
    return kq


def _bao_cao_tuan(ct: Path, nay: date) -> list[str]:
    thu_hai_nay = nay - timedelta(days=nay.weekday())
    # tuần này chỉ tính khi đã đến Chủ nhật
    cuoi = thu_hai_nay if nay.weekday() == 6 else thu_hai_nay - timedelta(days=7)
    dau = ngay_bao_cao_dau(ct)
    tuan = [cuoi - timedelta(days=7 * i) for i in range(SO_TUAN_XEM)][::-1]
    if dau:
        tuan = [t for t in tuan if t >= dau - timedelta(days=dau.weekday())]
    viec = []
    for t in tuan:
        bc = sorted((ct / "04-bao-cao").glob(f"{t:%Y-%m-%d}_bao-cao-tuan*.docx"), key=lambda p: p.stat().st_mtime)
        phieu = ct / "01-dau-vao" / f"phieu-tuan_{t:%Y-%m-%d}.xlsx"
        ten = f"Báo cáo tuần {t:%d/%m}–{t + timedelta(days=6):%d/%m}"
        if not phieu.exists():
            if not bc:
                viec.append(f"{ten}: chưa tạo phiếu nhập.")
        elif not bc:
            viec.append(f"{ten}: đã có phiếu, chưa lập báo cáo (còn trống {_trong_phieu(phieu)}).")
        elif phieu.stat().st_mtime > bc[-1].stat().st_mtime:
            viec.append(f"{ten}: phiếu được sửa sau khi lập báo cáo – nên lập lại.")
    return viec


def _sap_nghiem_thu(ct: Path, nay: date) -> list[str]:
    from .bao_cao_tuan import cong_viec_nghiem_thu

    try:
        danh_muc = tim_mau("tien-do", "Danh Mục", ".xlsx", ct)
    except FileNotFoundError:
        return []
    cv = sorted(cong_viec_nghiem_thu(danh_muc, nay, nay + timedelta(days=2)), key=lambda c: c["ngay"])
    viec = [f"Nghiệm thu {c['ngay']:%d/%m}: [{c['so']}] {c['ten']}" for c in cv[:8]]
    if len(cv) > 8:
        viec.append(f"… và {len(cv) - 8} công việc nghiệm thu khác trong 3 ngày tới.")
    return viec


def ra_soat(cong_trinh: str | None = None, ngay: str | None = None) -> str:
    from .bao_cao_tuan import doc_ngay

    nay = doc_ngay(ngay) if ngay else date.today()
    if cong_trinh:
        ds = [Path(cong_trinh)]
    else:
        ds = sorted(p for p in (thu_muc_du_lieu() / "cong-trinh").glob("*") if p.is_dir())
    if not ds or not ds[0].is_dir():
        raise FileNotFoundError("Chưa có thư mục công trình nào. Tạo bằng: congtrinh tao \"<tên công trình>\"")
    ra = [f"Việc cần làm ngày {nay:%d/%m/%Y}"]
    for ct in ds:
        ra.append(f"\n## {ct.name}")
        viec: list[str] = []
        for muc, ham in (("nhật ký", _nhat_ky), ("báo cáo tuần", _bao_cao_tuan), ("lịch nghiệm thu", _sap_nghiem_thu)):
            try:   # một file lỗi không được làm mất các mục còn lại
                viec += ham(ct, nay)
            except Exception as loi:
                viec.append(f"Không kiểm tra được {muc}: {loi}")
        ra += [f"- {v}" for v in viec] or ["- Không có việc tồn."]
    return "\n".join(ra)
