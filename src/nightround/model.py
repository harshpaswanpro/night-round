"""An Excel risk ranking with live formulas, so an engineer can change the inputs."""
from __future__ import annotations

from pathlib import Path


def write(path: Path, s: dict, cfg: dict) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    rows = [r for r in s["groups"] if r["can_inspect"]]
    years = s["years"][1] - s["years"][0] + 1
    bold, head, inp = Font(bold=True), PatternFill("solid", fgColor="17323A"), PatternFill("solid", fgColor="FFE9A8")
    wb = Workbook()
    a = wb.active
    a.title = "Inputs"
    for r in (("Night Round risk ranking", None), ("Yellow cells are inputs. Change them and the ranking updates.", None), (None, None), ("Years of reports", years), ("Groups you can inspect", cfg["tags"]),
              (None, None), ("The last two columns of the Ranking sheet are for your own plant.", None), ("Site factor: 1 means as likely as in the reports, 2 means twice as likely, 0 means you do not have it.", None),
              ("A big leak costs at least this much, in today's dollars", cfg["big_leak_usd"]), ("Reports count leaks, not how much equipment exists, so this ranks where harm came from. It is not a failure rate.", None)):
        a.append(r)
    a["A1"].font = Font(bold=True, size=15)
    a["B5"].fill = inp
    a["B9"].number_format = "#,##0"
    a.column_dimensions["A"].width = 95
    a.column_dimensions["B"].width = 14
    b = wb.create_sheet("Ranking")
    b.append(["Equipment group", "Leaks reported", "Big leaks", "Leaks a year", "Chance a leak is big", "Big leaks a year", "Site factor (yours)", "Risk score", "Rank", "Inspect first?"])
    n = len(rows) + 1
    for i, r in enumerate(rows, 2):
        b.append([r["group"], r["leaks"], r["big_leaks"], f"=B{i}/Inputs!$B$4", f"=C{i}/B{i}", f"=D{i}*E{i}", 1, f"=F{i}*G{i}", f"=RANK(H{i},$H$2:$H${n})", f'=IF(I{i}<=Inputs!$B$5,"Yes","")'])
        b[f"G{i}"].fill = inp
        for c, k in (("D", "0.0"), ("E", "0%"), ("F", "0.0"), ("H", "0.0")):
            b[f"{c}{i}"].number_format = k
    for c in b[1]:
        c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), head, Alignment(wrap_text=True, vertical="center")
    b.column_dimensions["A"].width = 30
    for c in range(2, 11):
        b.column_dimensions[get_column_letter(c)].width = 14
    b.freeze_panes = "B2"
    c = wb.create_sheet("Source")
    for r in (["What", "Where"], ["Accident reports", "US Department of Transportation, PHMSA, Pipeline Incident Flagged Files, hazardous liquid 2010 to present, as of 30 November 2026"],
              ["Cost", "Total cost of the accident reported by the operator, converted to current dollars by PHMSA"]):
        c.append(r)
    c["A1"].font = c["B1"].font = bold
    c.column_dimensions["A"].width, c.column_dimensions["B"].width = 22, 120
    wb.save(path)
