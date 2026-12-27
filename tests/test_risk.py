import json

from conftest import ROOT

from nightround import risk


def x(year, group, cost):
    return {"year": year, "group": group, "cost_usd": cost}


def test_rules_rank_differently():
    rows = [x(2010, "Pumps", 1)] * 5 + [x(2010, "Tanks", 10)] * 2 + [x(2010, "Valves", 90)] + [x(2010, "Other parts", 99)] * 9
    assert risk.order(rows, "common", 10)[0] == "Pumps"
    assert risk.order(rows, "big", 10)[0] == "Tanks"
    assert risk.order(rows, "cost", 10)[0] == "Valves"
    assert "Other parts" not in risk.order(rows, "big", 10)


def test_only_the_past_is_used():
    past = [x(2010, "Pumps", 10), x(2010, "Tanks", 1)]
    w = risk.walk([*past, x(2011, "Tanks", 10), x(2011, "Tanks", 10)], "big", 10, 1, 2011)
    assert w["years"] == [{"year": 2011, "pick": ["Pumps"], "covered": 0, "big": 2}]


def test_headline_numbers(full):
    w = full["walk"]
    assert (w["common"]["covered"], w["big"]["covered"], w["big"]["big"]) == (62, 115, 317)
    assert all(b["covered"] > c["covered"] for b, c in zip(w["big"]["years"], w["common"]["years"], strict=True))
    assert full["big"] == sum(r["big_leaks"] for r in full["groups"]) == 478


def test_big_leak_ranking_wins_in_every_setting(full):
    assert len(full["grid"]) == 20
    assert all(r["big"] > r["common"] for r in full["grid"])


def test_game_counts_add_up(full):
    o = full["once"]
    assert sum(v[1] for g in o["by_year"].values() for v in g.values()) == o["big"]
    assert sum(v[0] for g in o["by_year"].values() for v in g.values()) == o["leaks"]
    for r in o["rules"].values():
        assert r["covered"] == sum(v[1] for g in r["pick"] for v in o["by_year"][g].values())


def test_saved_results_are_current(full):
    assert json.loads((ROOT / "outputs" / "summary.json").read_text(encoding="utf-8")) == json.loads(json.dumps(full))
