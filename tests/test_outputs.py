import json
import re
import shutil

import pytest
from conftest import ROOT
from openpyxl import load_workbook

from nightround.__main__ import main


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp("n")
    shutil.copytree(ROOT / "data", d / "data")
    shutil.copy(ROOT / "config.yml", d)
    assert main(["--root", str(d), "report"]) == 0
    return d


def test_excel_model_has_live_formulas(built, full, cfg):
    wb = load_workbook(built / "outputs" / "risk_ranking.xlsx")
    ws = wb["Ranking"]
    rows = [r for r in full["groups"] if r["can_inspect"]]
    for i, r in enumerate(rows, 2):
        assert (ws[f"A{i}"].value, ws[f"B{i}"].value, ws[f"C{i}"].value) == (r["group"], r["leaks"], r["big_leaks"])
        assert ws[f"H{i}"].value == f"=F{i}*G{i}" and ws[f"I{i}"].value == f"=RANK(H{i},$H$2:$H${len(rows) + 1})"
    assert wb["Inputs"]["B5"].value == cfg["tags"]


def test_pages_hold_the_data_and_are_current(built):
    for f in ("index.html", "evidence.html"):
        new = (built / "docs" / f).read_text(encoding="utf-8")
        assert new == (ROOT / "docs" / f).read_text(encoding="utf-8")
        assert "<!--" not in new and "/*DATA*/" not in new
    d = json.loads(re.search(r"const D=(\{.*?\});\n", (built / "docs" / "index.html").read_text(encoding="utf-8")).group(1))
    assert len(d["scene"]) == 8


def test_prose_matches_the_results(full):
    w, s, a = full["walk"], full["scans"], full["ages"]["equipment"]
    for f in ("README.md", "memo.md"):
        t = (ROOT / f).read_text(encoding="utf-8")
        for bit in (f"{w['big']['covered']} of {w['big']['big']}", f"{w['common']['covered']} of", f"{s['within_3']} of {s['dated']}", f"{a['first_2_years']} of {a['known']:,}", f"{full['accidents']:,}"):
            assert bit in t, (f, bit)


def test_command_line(capsys):
    r = ["--root", str(ROOT)]
    assert main([*r, "rank", "--before", "2015"]) == 0
    assert "Digging damage" in capsys.readouterr().out.splitlines()[0]
    assert main([*r, "test", "pumps", "Valves"]) == 0
    assert "of 317 big leaks" in capsys.readouterr().out
    assert main([*r, "test", "Kettles"]) == 1
