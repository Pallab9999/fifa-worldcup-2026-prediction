"""
Export the full predicted tournament (group tables + every knockout match with
win probabilities) to JSON, for the bracket visualizer canvas.
"""

import json
import warnings

from config import R32, R16, QF, SF, GROUPS, OUT
from simulate import Simulator
from report import expected_group_table, most_likely_bracket, win_prob_knockout

warnings.filterwarnings("ignore")


def pair_probs(sim, a, b):
    pa = win_prob_knockout(sim.mu[sim.idx[a], sim.idx[b]],
                           sim.mu[sim.idx[b], sim.idx[a]],
                           sim.elo_arr[sim.idx[a]], sim.elo_arr[sim.idx[b]])
    return round(pa * 100, 1), round((1 - pa) * 100, 1)


def main():
    n = 60_000
    sim = Simulator(n_sims=n)
    tables = expected_group_table(sim)
    bracket = most_likely_bracket(sim, tables)
    probs = sim.run()

    def matches(pairs):
        out = []
        for m in sorted(pairs):
            a, b = pairs[m]
            pa, pb = pair_probs(sim, a, b)
            out.append({"id": m, "a": a, "b": b, "pa": pa, "pb": pb,
                        "winner": a if pa >= pb else b})
        return out

    data = {
        "n_sims": n,
        "champion": bracket["champion"],
        "groups": {
            g: [{"team": t, "xpts": round(p, 1), "xgd": round(gd, 2),
                 "status": ("Q" if i < 2 else ("3" if i == 2 else "OUT"))}
                for i, (t, p, gd) in enumerate(tables[g])]
            for g in GROUPS
        },
        "rounds": {
            "R32": matches(bracket["r32_pairs"]),
            "R16": matches(bracket["r16_pairs"]),
            "QF": matches(bracket["qf_pairs"]),
            "SF": matches(bracket["sf_pairs"]),
            "Final": [{
                "id": 1, "a": bracket["final"][0], "b": bracket["final"][1],
                **dict(zip(("pa", "pb"), pair_probs(sim, *bracket["final"]))),
                "winner": bracket["champion"],
            }],
        },
        "title_odds": [
            {"team": r.team, "pct": round(r.win_title * 100, 1)}
            for _, r in probs.head(12).iterrows()
        ],
    }
    path = OUT / "bracket_full.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
