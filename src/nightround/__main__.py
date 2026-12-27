"""nightround rank | test | report | prepare"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import leaks, report, risk


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(prog="nightround", description="Which equipment should be inspected first?")
    p.add_argument("--root", type=Path, default=Path.cwd())
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("rank", help="equipment groups, riskiest first")
    c.add_argument("--by", choices=list(risk.RULES), default="big")
    c.add_argument("--before", type=int, default=9999, help="use only reports from before this year")
    c = sub.add_parser("test", help="check your own choice of groups on the later years")
    c.add_argument("groups", nargs="+", help='for example Pumps "Rust inside pipe"')
    sub.add_parser("report", help="write the results, chart, Excel model and pages")
    c = sub.add_parser("prepare", help="rebuild data/ from the official zip")
    c.add_argument("zip", type=Path)
    x = p.parse_args(argv)
    try:
        if x.cmd == "prepare":
            logging.info("saved %s accidents", leaks.prepare(x.zip, x.root / "data"))
            return 0
        cfg = report.config(x.root)
        if x.cmd == "report":
            w = report.write(x.root)["walk"]
            logging.info("big leaks in tagged groups: %s of %s by big leaks, %s by most leaks", w["big"]["covered"], w["big"]["big"], w["common"]["covered"])
            return 0
        rows = report.data(x.root)
        if x.cmd == "rank":
            rows = [r for r in rows if r["year"] < x.before]
            for i, g in enumerate(risk.order(rows, x.by, cfg["big_leak_usd"]), 1):
                q = [r for r in rows if r["group"] == g]
                print(f"{i:>2}  {g:<30}{len(q):>6,} leaks {sum(r['cost_usd'] >= cfg['big_leak_usd'] for r in q):>4} big")
            return 0
        names = {g.lower(): g for g in leaks.GROUPS if g not in leaks.CATCH_ALL}
        bad = [g for g in x.groups if g.lower() not in names]
        if bad:
            raise ValueError(f"unknown group {bad[0]}. Choose from: {', '.join(names.values())}")
        pick = {names[g.lower()] for g in x.groups}
        q = [r for r in rows if r["year"] >= cfg["first_test_year"] and r["cost_usd"] >= cfg["big_leak_usd"]]
        n = sum(r["group"] in pick for r in q)
        print(f"{n} of {len(q)} big leaks since {cfg['first_test_year']} were in {', '.join(sorted(pick))} ({n / len(q):.0%})")
    except (ValueError, FileNotFoundError, KeyError) as err:
        logging.error("%s", err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
