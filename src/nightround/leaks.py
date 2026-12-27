"""Reads the official accident file and the small table made from it.

Names, phone numbers and e-mail addresses in the official file are never copied.
"""
from __future__ import annotations

import csv
import io
import zipfile
from collections import Counter
from pathlib import Path

HEAD = ["report", "year", "group", "equipment", "cause", "cost_usd", "barrels", "installed", "scanned_before", "last_wall_scan"]
BOOK = "hl2010toPresent"
# Tools that measure how much metal is left in the pipe wall
WALL_TOOLS = ("AXIAL", "CIRC_WAVE", "ULTRASONIC")
# Catch-all groups. They are counted, but "everything else" is not something you can inspect
CATCH_ALL = ("Other pipe leaks", "Other weld leaks", "Other parts")
SIMPLE = {"PUMP": "Pumps", "VALVE": "Valves", "TANK/VESSEL": "Tanks", "FLANGE ASSEMBLY": "Flanges", "TUBING": "Small tubing and instruments", "INSTRUMENTATION": "Small tubing and instruments",
          "SUMP": "Sumps", "SCRAPER/PIG TRAP": "Pig traps"}
PIPE = {"INTERNAL": "Rust inside pipe", "EXTERNAL": "Rust outside pipe", "ENVIRONMENTAL CRACKING-RELATED": "Cracks and old seams", "MANUFACTURING-RELATED": "Cracks and old seams",
        "CONSTRUCTION, INSTALLATION OR FABRICATION-RELATED": "Poor welds and fitting"}
GROUPS = [*dict.fromkeys([*SIMPLE.values(), *PIPE.values()]), "Digging damage", *CATCH_ALL]


def group(equipment: str, cause: str, detail: str) -> str:
    """Put one accident in one plain-language group."""
    if cause == "EXCAVATION DAMAGE":
        return "Digging damage"
    if equipment == "PIPE":
        return PIPE.get(detail, "Other pipe leaks")
    if equipment.startswith("WELD"):
        return "Poor welds and fitting" if cause.startswith("MATERIAL FAILURE") else "Other weld leaks"
    return SIMPLE.get(equipment, "Other parts")


def _year(x) -> int | None:
    return int(x) if str(x or "").strip().isdigit() and 1850 < int(x) < 2100 else None


def prepare(source: Path, data: Path) -> int:
    """Rebuild data/accidents.csv from the downloaded zip."""
    from openpyxl import load_workbook
    with zipfile.ZipFile(source) as z:
        ws = load_workbook(io.BytesIO(z.read(f"{BOOK}.xlsx")), read_only=True, data_only=True)[BOOK]
        rows = ws.iter_rows(values_only=True)
        at = {c: i for i, c in enumerate(next(rows))}
        out = []
        for r in rows:
            def g(c, r=r):
                return r[at[c]]
            y = int(g("IYEAR"))
            scans = [s for t in WALL_TOOLS if (s := _year(g(f"{t}_RECENT_YEAR"))) and s <= y]
            eq, cause, detail = g("ITEM_INVOLVED"), g("MAP_EIGHT_CAUSE"), g("MAP_EIGHT_SUBCAUSE")
            out.append([g("REPORT_NUMBER"), y, group(eq, cause, detail), eq.capitalize(), f"{cause}: {detail}".capitalize(), round(float(g("TOTAL_COST_CURRENT") or 0)),
                        round(float(g("UNINTENTIONAL_RELEASE_BBLS") or 0), 2), _year(g("INSTALLATION_YEAR")) or "", (g("COLLECTED_DATA_IND") or "").lower(), max(scans, default="")])
    save(data / "accidents.csv", HEAD, sorted(out, key=lambda r: (r[1], str(r[0]))))
    return len(out)


def save(path: Path, head: list[str], rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def load(path: Path) -> list[dict]:
    """Return one dict per accident and stop on anything odd."""
    out = []
    with path.open(encoding="utf-8") as f:
        r = csv.DictReader(f)
        if r.fieldnames != HEAD:
            raise ValueError(f"{path.name}: the columns must be {', '.join(HEAD)}")
        for n, x in enumerate(r, 2):
            try:
                x["year"], x["cost_usd"], x["barrels"] = int(x["year"]), int(x["cost_usd"]), float(x["barrels"])
                x["installed"], x["last_wall_scan"] = (int(x[k]) if x[k] else None for k in ("installed", "last_wall_scan"))
            except (ValueError, TypeError):
                raise ValueError(f"{path.name} line {n}: expected numbers") from None
            if x["cost_usd"] < 0 or x["barrels"] < 0 or x["group"] not in GROUPS or x["scanned_before"] not in ("", "yes", "no"):
                raise ValueError(f"{path.name} line {n}: unknown group, answer or negative number")
            out.append(x)
    if not out:
        raise ValueError(f"{path.name}: no rows")
    twice = [k for k, n in Counter(x["report"] for x in out).items() if n > 1]
    if twice:
        raise ValueError(f"{path.name}: report {twice[0]} appears twice")
    return out
