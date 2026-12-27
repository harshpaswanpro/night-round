"""Ranks equipment groups, then checks each ranking on years it has not seen."""
from __future__ import annotations

from collections import Counter
from statistics import median

from .leaks import CATCH_ALL, GROUPS

RULES = {"common": "Most leaks", "big": "Most big leaks", "cost": "Highest total cost"}


def order(rows: list[dict], rule: str, big: float, key: str = "group") -> list[str]:
    """Best group to inspect first. Ties go to the group with more leaks, then to A before Z."""
    n, b, c = Counter(), Counter(), Counter()
    for x in rows:
        if x["group"] not in CATCH_ALL:
            n[x[key]] += 1
            b[x[key]] += x["cost_usd"] >= big
            c[x[key]] += x["cost_usd"]
    score = {"common": n, "big": b, "cost": c}[rule]
    return sorted(n, key=lambda g: (-score[g], -n[g], g))


def walk(rows: list[dict], rule: str, big: float, tags: int, first: int, key: str = "group") -> dict:
    """Each year: rank on the past, tag the top groups, count that year's big leaks in them."""
    years = []
    for y in range(first, max(x["year"] for x in rows) + 1):
        pick = order([x for x in rows if x["year"] < y], rule, big, key)[:tags]
        now = [x for x in rows if x["year"] == y and x["cost_usd"] >= big]
        years.append({"year": y, "pick": pick, "covered": sum(x[key] in pick and x["group"] not in CATCH_ALL for x in now), "big": len(now)})
    return {"covered": sum(y["covered"] for y in years), "big": sum(y["big"] for y in years), "years": years}


def share(a: int, b: int) -> float:
    return round(a / b, 4) if b else 0.0


def scans(rows: list[dict]) -> dict:
    """Rust leaks in pipe where the operator said if that spot had been scanned before."""
    q = [x for x in rows if x["group"] in ("Rust inside pipe", "Rust outside pipe") and x["scanned_before"]]
    yes = [x for x in q if x["scanned_before"] == "yes"]
    gap = Counter(x["year"] - x["last_wall_scan"] for x in yes if x["last_wall_scan"])
    dated = sum(gap.values())
    return {"answered": len(q), "scanned": len(yes), "dated": dated, "within_3": sum(n for g, n in gap.items() if g <= 3), "same_year": gap[0], "gaps": {str(g): gap[g] for g in sorted(gap)}}


def ages(rows: list[dict]) -> dict:
    """Age when it leaked: parts that failed as equipment, against rusted pipe."""
    out = {}
    for name, keep in (("equipment", lambda x: x["cause"].startswith("Equipment failure")), ("rusted_pipe", lambda x: x["group"].startswith("Rust "))):
        q = [x for x in rows if keep(x)]
        a = [x["year"] - x["installed"] for x in q if x["installed"] and x["installed"] <= x["year"]]
        out[name] = {"leaks": len(q), "known": len(a), "middle": median(a), "first_2_years": sum(v <= 2 for v in a), "bands": [sum(lo <= v < hi for v in a) for lo, hi in BANDS]}
    return out


BANDS = ((0, 3), (3, 11), (11, 26), (26, 51), (51, 999))


def study(rows: list[dict], cfg: dict) -> dict:
    big, tags, first = cfg["big_leak_usd"], cfg["tags"], cfg["first_test_year"]
    last = max(x["year"] for x in rows)
    total = sum(x["cost_usd"] for x in rows)
    table = []
    for g in GROUPS:
        q = [x for x in rows if x["group"] == g]
        b = [x for x in q if x["cost_usd"] >= big]
        table.append({"group": g, "leaks": len(q), "big_leaks": len(b), "chance_big": share(len(b), len(q)), "typical_cost": round(median(x["cost_usd"] for x in q)), "total_cost": sum(x["cost_usd"] for x in q),
                      "barrels": round(sum(x["barrels"] for x in q)), "can_inspect": g not in CATCH_ALL})
    table.sort(key=lambda r: (not r["can_inspect"], -r["big_leaks"]))
    past, later = [x for x in rows if x["year"] < first], [x for x in rows if x["year"] >= first]
    big_later = [x for x in later if x["cost_usd"] >= big]
    # The game: choose once at the end of the past, then keep the same tags to the last year
    by = {g: {str(y): [sum(x["group"] == g and x["year"] == y for x in later), sum(x["group"] == g and x["year"] == y for x in big_later)] for y in range(first, last + 1)} for g in GROUPS}
    once = {}
    for r in RULES:
        pick = order(past, r, big)[:tags]
        once[r] = {"pick": pick, "covered": sum(x["group"] in pick for x in big_later)}
    grid = []
    for key, label in (("group", "12 plain groups"), ("fine", "Equipment and cause pairs")):
        rr = rows if key == "group" else [{**x, "fine": f"{x['equipment']} | {x['cause']}"} for x in rows]
        for t in (3, 5):
            for b in (250_000, 500_000, 1_000_000, 2_000_000, 5_000_000):
                w = {r: walk(rr, r, b, t, first, key) for r in RULES}
                grid.append({"list": label, "tags": t, "big_leak_usd": b, "big_leaks": w["big"]["big"], **{r: w[r]["covered"] for r in RULES}})
    top = sorted((x["cost_usd"] for x in rows), reverse=True)
    return {"accidents": len(rows), "years": [min(x["year"] for x in rows), last], "big": sum(x["cost_usd"] >= big for x in rows), "total_cost": total, "typical_cost": round(median(top)), "top_two_cost": sum(top[:2]),
            "groups": table, "once": {"big": len(big_later), "leaks": len(later), "rules": once, "by_year": by}, "walk": {r: walk(rows, r, big, tags, first) for r in RULES}, "grid": grid, "scans": scans(rows), "ages": ages(rows)}
