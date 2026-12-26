"""Các script tải file từ mạng: chỉ nhận nội dung đúng SHA-256, lỗi thì không làm mất file đang có."""

import hashlib
import io
import sys
import types
import urllib.request

import pytest

TOT = b"du lieu tot" * 1000
MA = hashlib.sha256(TOT).hexdigest()


class Mang:
    """Thay urllib.request.urlopen: trả `du_lieu`, hoặc ném lỗi."""

    def __init__(self, monkeypatch):
        self.goi, self.du_lieu, self.timeout = [], TOT, []
        monkeypatch.setattr(urllib.request, "urlopen", self._mo)

    def _mo(self, url, timeout=None):
        self.goi.append(url)
        self.timeout.append(timeout)
        if isinstance(self.du_lieu, Exception):
            raise self.du_lieu
        return io.BytesIO(self.du_lieu)


@pytest.fixture
def mang(monkeypatch):
    return Mang(monkeypatch)


# ── cai_dat.py ──

@pytest.fixture
def cai(nap_script, tmp_path, monkeypatch):
    mod = nap_script("scripts/cai_dat.py")
    monkeypatch.setattr(mod, "GOC", tmp_path)
    monkeypatch.setattr(mod, "TESSDATA_SHA256", {"vie": MA, "eng": MA})
    monkeypatch.setattr(sys, "path", list(sys.path))
    from core_engines import ocr
    monkeypatch.setattr(ocr, "tim_tesseract", lambda: "tesseract")
    monkeypatch.setattr(ocr, "san_sang", lambda: (True, "ok"))
    return mod


def _tep(tmp_path):
    return {t.name: t.read_bytes() for t in (tmp_path / "tessdata").iterdir()}


def test_tai_tessdata_co_timeout_va_khong_tai_lai(cai, mang, tmp_path):
    cai.cai_ocr()
    assert _tep(tmp_path) == {"vie.traineddata": TOT, "eng.traineddata": TOT}
    assert len(mang.goi) == 2 and all(mang.timeout)
    cai.cai_ocr()
    assert len(mang.goi) == 2


def test_tessdata_tai_thieu_thi_bo(cai, mang, tmp_path, capsys):
    mang.du_lieu = TOT[:-1]
    cai.cai_ocr()
    assert _tep(tmp_path) == {}
    assert "không khớp SHA-256" in capsys.readouterr().out


def test_tessdata_hong_tu_truoc_duoc_thay_va_loi_mang_giu_file_cu(cai, mang, tmp_path, capsys):
    (tmp_path / "tessdata").mkdir()
    cu = b"x" * 200_000                      # trước đây cứ trên 100 KB là coi như đủ
    (tmp_path / "tessdata/vie.traineddata").write_bytes(cu)
    mang.du_lieu = OSError("mất mạng")
    cai.cai_ocr()
    assert _tep(tmp_path) == {"vie.traineddata": cu}
    assert "Vẫn giữ file đang có" in capsys.readouterr().out
    mang.du_lieu = TOT
    cai.cai_ocr()
    assert _tep(tmp_path)["vie.traineddata"] == TOT


def test_pip_luon_dung_phien_ban_ghim(cai, monkeypatch, goc, capsys):
    lenh = []
    monkeypatch.setattr(cai, "THU_VIEN", [("json", "co-san"), ("khong_co_goi_nay", "goi-a")])
    monkeypatch.setattr(cai.subprocess, "run", lambda c, **k: lenh.append(c) or types.SimpleNamespace(returncode=1))
    cai.cai_thu_vien()
    assert [c[-1] for c in lenh] == ["goi-a", "goi-a"]
    assert all(c[c.index("-c") + 1] == str(goc / "requirements.txt") for c in lenh)
    assert "Chưa cài được: goi-a" in capsys.readouterr().out


# ── cap_nhat_humanizer.py ──

@pytest.fixture
def hum(nap_script, tmp_path, monkeypatch):
    mod = nap_script("scripts/cap_nhat_humanizer.py")
    monkeypatch.setattr(mod, "TARGET", tmp_path / "SKILL.md")
    (tmp_path / "SKILL.md").write_bytes(b"cu\n")

    def chay(*tham_so):
        monkeypatch.setattr(sys, "argv", ["x", *tham_so])
        mod.main()
    return mod, chay, tmp_path / "SKILL.md"


def test_humanizer_ghim_dung_ban_trong_repo(nap_script, goc):
    mod = nap_script("scripts/cap_nhat_humanizer.py")
    ban = (goc / "skills/humanizer/SKILL.md").read_bytes().replace(b"\r\n", b"\n")   # git trên Windows có thể đổi xuống dòng
    assert hashlib.sha256(ban).hexdigest() == mod.SHA256
    assert len(mod.COMMIT) == 40


def test_humanizer_sai_ma_thi_giu_file_cu(hum, mang):
    _, chay, dich = hum
    with pytest.raises(SystemExit, match="không khớp SHA-256"):
        chay()
    assert dich.read_bytes() == b"cu\n" and [t.name for t in dich.parent.iterdir()] == ["SKILL.md"]


def test_humanizer_dung_ma_thi_ghi_nguyen_byte(hum, mang, monkeypatch):
    mod, chay, dich = hum
    monkeypatch.setattr(mod, "SHA256", MA)
    chay()
    assert dich.read_bytes() == TOT and mod.COMMIT in mang.goi[0]


def test_humanizer_xem_ban_khac_khong_ghi(hum, mang, capsys):
    _, chay, dich = hum
    chay("--commit", "a" * 40)
    ra = capsys.readouterr().out
    assert MA in ra and "Chưa ghi gì" in ra and dich.read_bytes() == b"cu\n"
    with pytest.raises(SystemExit):
        chay("--commit", "main")
    assert len(mang.goi) == 1
