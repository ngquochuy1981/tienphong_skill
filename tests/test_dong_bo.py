"""skills/*/SKILL.md, rules/AGENTS.md, README và lệnh `python -m core_engines` phải khớp nhau."""

import argparse
import re

import pytest
import yaml

from conftest import GOC
from core_engines import __main__ as cli

SKILL = {p.parent.name: p for p in GOC.glob("skills/*/SKILL.md")}
TAI_LIEU = [*GOC.glob("skills/*/SKILL.md"), *GOC.glob("skills/xd-*/references/*.md"),
            GOC / "rules/AGENTS.md", GOC / "README.md", GOC / "HUONG-DAN.md"]
TEN_SKILL = re.compile(r"`(xd-[a-z0-9-]+)`")


def _doc(tep):
    return tep.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def lenh():
    """{tên lệnh: các tham số --..., gồm cả của lệnh con}, lấy từ chính parser của CLI."""
    class DaCoParser(Exception):
        pass

    def dung(parser, *a, **k):
        raise DaCoParser(parser)

    def con(parser):
        return next((a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction)), {})

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(argparse.ArgumentParser, "parse_args", dung)
        with pytest.raises(DaCoParser) as loi:
            cli.main()
    return {ten: {o for q in (p, *con(p).values()) for a in q._actions for o in a.option_strings}
            for ten, p in con(loi.value.args[0]).items()}


def test_moi_thu_muc_skill_co_skill_md_dung_ten():
    assert {p.name for p in (GOC / "skills").iterdir() if p.is_dir()} == set(SKILL)
    for ten, tep in SKILL.items():
        dau = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", _doc(tep), re.S).group(1))
        assert dau["name"] == ten and dau["description"].strip(), ten


@pytest.mark.parametrize("tep", ["rules/AGENTS.md", "README.md"])
def test_bang_skill_du_va_khong_thua(tep):
    nhac = set(re.findall(r"\bxd-[a-z0-9-]*[a-z0-9]", _doc(GOC / tep))) - {"xd-core-engines"}
    assert nhac == {t for t in SKILL if t.startswith("xd-")}


@pytest.mark.parametrize("tep", ["rules/AGENTS.md", "README.md"])
def test_moi_lenh_deu_co_trong_tai_lieu(lenh, tep):
    assert len(lenh) == 20
    assert not set(lenh) - set(re.findall(r"core_engines ([\w-]+)", _doc(GOC / tep)))


def test_tai_lieu_chi_nhac_skill_lenh_tham_so_co_that(lenh):
    sai, dem = [], 0
    for tep in TAI_LIEU:
        chu = _doc(tep)
        sai += [(tep.name, t) for t in TEN_SKILL.findall(chu) if t not in SKILL and t != "xd-core-engines"]
        for ten, duoi in re.findall(r"-m core_engines ([\w-]+)([^`\n|]*)", chu):
            dem += 1
            if ten not in lenh:
                sai.append((tep.name, ten))
                continue
            duoi = re.sub(r'"[^"]*"', "", duoi.split("::")[0])
            sai += [(tep.name, ten, o) for o in re.findall(r"(?<![\w-])--[\w-]+", duoi) if o not in lenh[ten]]
    assert dem > 50 and not sai


def test_script_nhac_trong_skill_co_that():
    sai = []
    for ten, tep in SKILL.items():
        for duong_dan in re.findall(r"(?<![\w\\/.>-])scripts[\\/](\w+\.py)", _doc(tep)):
            if not (tep.parent / "scripts" / duong_dan).is_file():
                sai.append((ten, duong_dan))
    assert not sai
