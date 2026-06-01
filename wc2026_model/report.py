"""
Turns the trained model + simulator into the human-readable deliverable:

1. Predicted group-stage tables (expected points -> 1st / 2nd / 3rd).
2. A single most-likely knockout bracket: the favourite advances at every
   round, from the Round of 32 to the Final and the Champion.
3. Monte-Carlo title odds (chart + table).

"Favourite" = higher model win-probability (Poisson outcome probs, with the
draw mass split by a lightly Elo-weighted penalty-shootout probability in
knockout games).
"""

from __future__ import annotations

import json
from collections import defaultdict

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import (GROUPS, R32, R16, QF, SF, FINAL, THIRD_PLACE_HOSTS, OUT, canon)
from simulate import Simulator
from train import poisson_outcome_probs


def win_prob_knockout(mu_ab, mu_ba, elo_a, elo_b):
    pa, draw, pb = poisson_outcome_probs(mu_ab, mu_ba)
    pen_a = 1.0 / (1.0 + 10.0 ** (-(elo_a - elo_b) / 800.0))
    return pa + draw * pen_a


def expected_group_table(sim: Simulator):
    """Return dict group -> ordered list of (team, exp_points, exp_gd)."""
    tables = {}
    for g, members in GROUPS.items():
        members = [canon(m) for m in members]
        pts = defaultdict(float); gd = defaultdict(float)
        for x in range(4):
            for y in range(x + 1, 4):
                a, b = members[x], members[y]
                ia, ib = sim.idx[a], sim.idx[b]
                pa, pdraw, pb = poisson_outcome_probs(sim.mu[ia, ib], sim.mu[ib, ia])
                pts[a] += 3 * pa + pdraw
                pts[b] += 3 * pb + pdraw
                gd[a] += sim.mu[ia, ib] - sim.mu[ib, ia]
                gd[b] += sim.mu[ib, ia] - sim.mu[ia, ib]
        order = sorted(members, key=lambda t: (pts[t], gd[t]), reverse=True)
        tables[g] = [(t, pts[t], gd[t]) for t in order]
    return tables


def most_likely_bracket(sim: Simulator, tables):
    firsts = {g: tables[g][0][0] for g in GROUPS}
    seconds = {g: tables[g][1][0] for g in GROUPS}
    thirds = {g: (tables[g][2][0], tables[g][2][1], tables[g][2][2]) for g in GROUPS}

    # best 8 thirds by expected points then gd
    third_rank = sorted(thirds.items(), key=lambda kv: (kv[1][1], kv[1][2]), reverse=True)
    qualified = third_rank[:8]
    # assign to the 8 winner slots avoiding same group (greedy by strength)
    host_matches = sorted(THIRD_PLACE_HOSTS)  # match numbers needing a third
    pool = [(g, t) for g, (t, _, _) in qualified]
    assign = {}
    used = set()
    for m in host_matches:
        wg = THIRD_PLACE_HOSTS[m]
        pick = next((k for k, (g, _) in enumerate(pool) if k not in used and g != wg), None)
        if pick is None:
            pick = next(k for k in range(len(pool)) if k not in used)
        used.add(pick)
        assign[m] = pool[pick][1]

    def idx(t):
        return sim.idx[t]

    def beats(a, b):
        return a if win_prob_knockout(sim.mu[idx(a), idx(b)], sim.mu[idx(b), idx(a)],
                                      sim.elo_arr[idx(a)], sim.elo_arr[idx(b)]) >= 0.5 else b

    def resolve(slot):
        pos, grp = slot
        return firsts[grp] if pos == "1" else seconds[grp]

    r32 = {}
    r32_pairs = {}
    for m, (sa, sb) in R32.items():
        a = assign[m] if sa[0] == "3" else resolve(sa)
        b = assign[m] if sb[0] == "3" else resolve(sb)
        r32_pairs[m] = (a, b)
        r32[m] = beats(a, b)

    r16, r16_pairs = {}, {}
    for m, (m1, m2) in R16.items():
        a, b = r32[m1], r32[m2]
        r16_pairs[m] = (a, b); r16[m] = beats(a, b)

    qf, qf_pairs = {}, {}
    for m, (m1, m2) in QF.items():
        a, b = r16[m1], r16[m2]
        qf_pairs[m] = (a, b); qf[m] = beats(a, b)

    sf, sf_pairs = {}, {}
    for m, (m1, m2) in SF.items():
        a, b = qf[m1], qf[m2]
        sf_pairs[m] = (a, b); sf[m] = beats(a, b)

    fa, fb = sf[FINAL[0]], sf[FINAL[1]]
    champ = beats(fa, fb)
    return {
        "firsts": firsts, "seconds": seconds, "qualified_thirds": pool,
        "r32_pairs": r32_pairs, "r32": r32,
        "r16_pairs": r16_pairs, "r16": r16,
        "qf_pairs": qf_pairs, "qf": qf,
        "sf_pairs": sf_pairs, "sf": sf,
        "final": (fa, fb), "champion": champ,
    }


def fmt_pair(sim, a, b):
    p = win_prob_knockout(sim.mu[sim.idx[a], sim.idx[b]], sim.mu[sim.idx[b], sim.idx[a]],
                          sim.elo_arr[sim.idx[a]], sim.elo_arr[sim.idx[b]])
    w = a if p >= 0.5 else b
    return f"{a} vs {b}  ->  {w}  ({max(p,1-p)*100:.0f}%)"


def print_report(sim, tables, bracket, probs):
    print("\n" + "=" * 70)
    print(" PREDICTED GROUP STAGE  (expected points; top 2 + best thirds advance)")
    print("=" * 70)
    for g in GROUPS:
        print(f"\nGroup {g}")
        for rank, (t, pts, gd) in enumerate(tables[g], 1):
            tag = "Q" if rank <= 2 else ("3" if rank == 3 else " ")
            print(f"  {rank}. {t:<22s} xPts {pts:4.1f}  xGD {gd:+5.2f}  [{tag}]")

    print("\n" + "=" * 70)
    print(" MOST-LIKELY KNOCKOUT BRACKET  (favourite advances)")
    print("=" * 70)
    print("\n-- Round of 32 --")
    for m in sorted(R32):
        a, b = bracket["r32_pairs"][m]
        print(f"  R32-{m:<2d} {fmt_pair(sim, a, b)}")
    print("\n-- Round of 16 --")
    for m in sorted(R16):
        a, b = bracket["r16_pairs"][m]
        print(f"  R16-{m:<2d} {fmt_pair(sim, a, b)}")
    print("\n-- Quarter-finals --")
    for m in sorted(QF):
        a, b = bracket["qf_pairs"][m]
        print(f"  QF-{m:<2d} {fmt_pair(sim, a, b)}")
    print("\n-- Semi-finals --")
    for m in sorted(SF):
        a, b = bracket["sf_pairs"][m]
        print(f"  SF-{m:<2d} {fmt_pair(sim, a, b)}")
    print("\n-- Final --")
    fa, fb = bracket["final"]
    print(f"  {fmt_pair(sim, fa, fb)}")
    print(f"\n  >>> PREDICTED CHAMPION: {bracket['champion']} <<<")

    print("\n" + "=" * 70)
    print(" MONTE-CARLO TITLE ODDS (top 12)")
    print("=" * 70)
    top = probs.head(12)
    for _, r in top.iterrows():
        bar = "#" * int(round(r.win_title * 100))
        print(f"  {r.team:<14s} {r.win_title*100:5.1f}%  {bar}")


def make_chart(probs):
    top = probs.head(12)[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top["team"], top["win_title"] * 100, color="#2563eb")
    ax.set_xlabel("Probability of winning the World Cup (%)")
    ax.set_title("FIFA World Cup 2026 — Title Odds (Monte-Carlo, Poisson/Elo model)")
    for i, v in enumerate(top["win_title"] * 100):
        ax.text(v + 0.2, i, f"{v:.1f}%", va="center", fontsize=9)
    ax.margins(x=0.12)
    fig.tight_layout()
    path = OUT / "wc2026_title_odds.png"
    fig.savefig(path, dpi=130)
    print(f"\nSaved chart -> {path}")


def main():
    import sys, warnings
    warnings.filterwarnings("ignore")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000
    sim = Simulator(n_sims=n)
    tables = expected_group_table(sim)
    bracket = most_likely_bracket(sim, tables)
    print(f"Running {n:,} Monte-Carlo tournaments for title odds...")
    probs = sim.run()
    probs.to_csv(OUT / "wc2026_probabilities.csv", index=False)
    print_report(sim, tables, bracket, probs)
    make_chart(probs)

    # save bracket as json
    serial = {
        "champion": bracket["champion"],
        "final": list(bracket["final"]),
        "group_winners": bracket["firsts"],
        "group_runners_up": bracket["seconds"],
    }
    with open(OUT / "wc2026_predicted_bracket.json", "w", encoding="utf-8") as f:
        json.dump(serial, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
