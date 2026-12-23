import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def kho(tmp_path, monkeypatch):
    monkeypatch.setenv("QLGD_THU_MUC_DU_LIEU", str(tmp_path))
    from quanlygoidien.du_lieu.kho import Kho
    k = Kho(tmp_path / "thu.db")
    yield k
    k.dong()
