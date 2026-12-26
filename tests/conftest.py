"""Dùng chung cho các test: đưa lib/ vào đường dẫn và nạp script nằm ngoài package."""

import importlib.util
import sys
from pathlib import Path

import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC / "lib"))


@pytest.fixture
def nap_script():
    def nap(duong_dan: str):
        tep = GOC / duong_dan
        spec = importlib.util.spec_from_file_location(f"script_{tep.stem}", tep)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    return nap


@pytest.fixture
def goc() -> Path:
    return GOC
