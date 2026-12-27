import zipfile

import pytest
from openpyxl import Workbook

from nightround import leaks


def test_groups_are_plain_and_complete(rows):
    assert leaks.group("PIPE", "CORROSION", "EXTERNAL") == "Rust outside pipe"
    assert leaks.group("VALVE", "EXCAVATION DAMAGE", "X") == "Digging damage"
    assert leaks.group("WELD, INCLUDING HEAT-AFFECTED ZONE", "MATERIAL FAILURE OF PIPE OR WELD", "X") == "Poor welds and fitting"
    assert leaks.group("PIPE", "NATURAL FORCE DAMAGE", "X") == "Other pipe leaks"
    assert {x["group"] for x in rows} == set(leaks.GROUPS)


def test_table_matches_the_official_file(rows):
    # Counted separately in the official workbook
    assert len(rows) == 6083
    assert sum(x["equipment"] == "Pump" for x in rows) == 628
    assert sum(x["cause"].startswith("Corrosion") for x in rows) == 1337


def test_no_personal_details(rows):
    assert not any("@" in str(v) for x in rows for v in x.values())
    assert not {"name", "email", "phone", "operator"} & set(leaks.HEAD)


def test_prepare_reads_the_zip(tmp_path):
    base = {"REPORT_NUMBER": 1, "IYEAR": 2020, "ITEM_INVOLVED": "PIPE", "MAP_EIGHT_CAUSE": "CORROSION", "MAP_EIGHT_SUBCAUSE": "INTERNAL", "TOTAL_COST_CURRENT": 1234.6, "UNINTENTIONAL_RELEASE_BBLS": 2,
            "INSTALLATION_YEAR": "UNKNOWN", "COLLECTED_DATA_IND": "YES", "AXIAL_RECENT_YEAR": 2015, "CIRC_WAVE_RECENT_YEAR": 2022, "ULTRASONIC_RECENT_YEAR": 2018, "PREPARER_NAME": "Somebody"}
    wb = Workbook()
    ws = wb.create_sheet(leaks.BOOK)
    ws.append(list(base))
    ws.append(list(base.values()))
    wb.save(tmp_path / "x.xlsx")
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.write(tmp_path / "x.xlsx", f"{leaks.BOOK}.xlsx")
    assert leaks.prepare(tmp_path / "a.zip", tmp_path) == 1
    text = (tmp_path / "accidents.csv").read_text(encoding="utf-8")
    assert "Somebody" not in text
    x = leaks.load(tmp_path / "accidents.csv")[0]
    # A scan dated after the leak is ignored
    assert (x["cost_usd"], x["installed"], x["scanned_before"], x["last_wall_scan"]) == (1235, None, "yes", 2018)


@pytest.mark.parametrize("body", ["1,2020,Pumps,Pump,c,x,1,,,", "1,2020,Pumps,Pump,c,-5,1,,,", "1,2020,Kettles,Pump,c,5,1,,,", "1,2020,Pumps,Pump,c,5,1,,,\n1,2020,Pumps,Pump,c,5,1,,,", ""])
def test_bad_rows_stop_the_run(tmp_path, body):
    f = tmp_path / "x.csv"
    f.write_text(",".join(leaks.HEAD) + "\n" + body, encoding="utf-8")
    with pytest.raises(ValueError):
        leaks.load(f)
