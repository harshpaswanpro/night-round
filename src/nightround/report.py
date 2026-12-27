"""Writes the results, tables, chart, Excel model and pages."""
from __future__ import annotations

import html
import json
from pathlib import Path

import yaml

from . import leaks, model, risk

HERE = Path(__file__).parent


def config(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    if not (cfg["big_leak_usd"] > 0 and 1 <= cfg["tags"] <= 8 and 2012 <= cfg["first_test_year"] <= 2025):
        raise ValueError("config.yml: big_leak_usd must be positive, tags 1 to 8, first_test_year 2012 to 2025")
    odd = [g for g in cfg["scene"] if g not in leaks.GROUPS]
    if odd:
        raise ValueError(f"config.yml: unknown group {odd[0]}")
    return cfg


def data(root: Path) -> list[dict]:
    return leaks.load(root / "data" / "accidents.csv")


def money(x: float) -> str:
    return f"${x / 1e9:.1f} billion" if x >= 1e9 else f"${x / 1e6:.0f} million" if x >= 1e7 else f"${x / 1e6:.1f} million" if x >= 1e6 else f"${x:,.0f}"


def _chart(s: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, hot, cool, bg = "#17323a", "#c8371b", "#5b7f8a", "#e4e9e8"
    pick = set(risk_pick(s))
    fig, ax = plt.subplots(figsize=(11, 6.4), facecolor=bg)
    ax.set_facecolor(bg)
    side = {"Small tubing and instruments": (12, -2, "left"), "Cracks and old seams": (0, -38, "center"), "Tanks": (0, -36, "center"), "Sumps": (9, -4, "left"), "Pig traps": (0, 9, "center"), "Valves": (0, 14, "center"), "Pumps": (12, -4, "left"), "Rust outside pipe": (13, -4, "left")}
    for r in s["groups"]:
        if r["can_inspect"]:
            c = hot if r["group"] in pick else cool
            ax.scatter(r["leaks"], r["chance_big"], s=r["big_leaks"] * 26, color=c, alpha=.9, edgecolor=bg, lw=2, zorder=3)
            dx, dy, ha = side.get(r["group"], (0, 10 + r["big_leaks"] ** .5 * 2.6, "center"))
            ax.annotate(r["group"], (r["leaks"], r["chance_big"]), (dx + (14 if ha == "left" and r["big_leaks"] > 40 else 0), dy), textcoords="offset points", ha=ha, fontsize=11.5, color=ink, weight="bold" if r["group"] in pick else "normal")
    ax.set_xlim(90, 1130)
    ax.set_ylim(-.02, .37)
    ax.set_yticks([0, .1, .2, .3], ["0%", "10%", "20%", "30%"])
    ax.grid(axis="y", color="#c6d0d0", lw=1)
    ax.tick_params(length=0, labelsize=10, colors="#46606a")
    for e in ax.spines.values():
        e.set_visible(False)
    ax.set_xlabel("Leaks reported, 2010 to 2026", fontsize=11, color="#46606a")
    ax.set_ylabel("Chance that a leak cost $1 million or more", fontsize=11, color="#46606a")
    fig.suptitle("The parts that leak most are not the parts that hurt most", x=.035, ha="left", fontsize=18, weight="bold", color=ink)
    fig.text(.035, .895, "Circle size: number of big leaks. Red: the three groups with the most big leaks.", fontsize=11, color="#46606a")
    fig.subplots_adjust(left=.075, right=.98, top=.86, bottom=.1)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def risk_pick(s: dict) -> list[str]:
    return [r["group"] for r in s["groups"] if r["can_inspect"]][:3]


def _evidence(s: dict) -> str:
    e = html.escape
    parts = {
        "GROUPS": "".join(f"<tr><th scope=row>{e(r['group'])}</th><td>{r['leaks']:,}<td>{r['big_leaks']}<td>{r['chance_big']:.0%}<td>${r['typical_cost']:,}<td>{money(r['total_cost'])}<td>{r['barrels']:,}</tr>" for r in s["groups"]),
        "YEARS": "".join(f"<tr><th scope=row>{a['year']}</th><td>{a['big']}<td>{a['covered']}<td>{b['covered']}<td>{c['covered']}<td class=l>{e(', '.join(b['pick']))}</tr>" for a, b, c in zip(*(s["walk"][k]["years"] for k in risk.RULES), strict=True)),
        "GRID": "".join(f"<tr><th scope=row>{r['list']}</th><td>{r['tags']}<td>${r['big_leak_usd']:,}<td>{r['big_leaks']}<td>{r['common']}<td>{r['big']}<td>{r['cost']}</tr>" for r in s["grid"]),
        "GAPS": "".join(f"<tr><th scope=row>{'Same year' if g == '0' else g}</th><td>{n}</tr>" for g, n in s["scans"]["gaps"].items()),
        "AGES": "".join(f"<tr><th scope=row>{t}</th><td>{s['ages']['equipment']['bands'][i]}<td>{s['ages']['rusted_pipe']['bands'][i]}</tr>" for i, t in enumerate(("0 to 2", "3 to 10", "11 to 25", "26 to 50", "Over 50")))}
    page = (HERE / "evidence.html").read_text(encoding="utf-8")
    for k, v in parts.items():
        page = page.replace(f"<!--{k}-->", v)
    return page


def write(root: Path) -> dict:
    cfg = config(root)
    s = risk.study(data(root), cfg)
    for d in ("outputs", "assets", "docs"):
        (root / d).mkdir(exist_ok=True)
    (root / "outputs" / "summary.json").write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8", newline="\n")
    flat = [{"rule": risk.RULES[k], "year": y["year"], "tagged": "; ".join(y["pick"]), "big_leaks": y["big"], "covered": y["covered"]} for k in risk.RULES for y in s["walk"][k]["years"]]
    for name, rows in (("risk_ranking.csv", s["groups"]), ("year_by_year_test.csv", flat), ("other_settings.csv", s["grid"])):
        leaks.save(root / "outputs" / name, list(rows[0]), (r.values() for r in rows))
    model.write(root / "outputs" / "risk_ranking.xlsx", s, cfg)
    _chart(s, root / "assets" / "findings.png")
    page = (HERE / "site.html").read_text(encoding="utf-8")
    if page.count("/*DATA*/null") != 1:
        raise ValueError("site.html must hold /*DATA*/null once")
    light = {k: s[k] for k in ("accidents", "years", "big", "total_cost", "typical_cost", "top_two_cost", "groups", "once", "scans", "ages")}
    light["walk"] = {k: {"covered": w["covered"], "big": w["big"], "years": [y["covered"] for y in w["years"]]} for k, w in s["walk"].items()}
    light["scene"] = cfg["scene"]
    (root / "docs" / "index.html").write_text(page.replace("/*DATA*/null", json.dumps(light, separators=(",", ":"))), encoding="utf-8", newline="\n")
    (root / "docs" / "evidence.html").write_text(_evidence(s), encoding="utf-8", newline="\n")
    return s
