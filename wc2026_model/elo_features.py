"""
Leak-free feature engineering.

Walks every international match in results.csv in chronological order and
maintains a World-Football-style Elo rating per team. For each match we record
the *pre-match* ratings and form (so there is zero information leakage from the
result into its own features), then update ratings using the final score.

Outputs:
  - a feature table (one row per match) for model training / backtesting
  - the final rating + form state for every team (used to seed the WC2026 sim)
"""

from __future__ import annotations

import json
from collections import defaultdict, deque

import numpy as np
import pandas as pd

from config import RESULTS_CSV, OUT

BASE_RATING = 1500.0
HFA = 80.0  # home-field advantage in Elo points (0 on neutral ground)


def k_factor(tournament: str) -> float:
    """Match-importance weight, World Football Elo style."""
    t = tournament.lower()
    if "friendly" in t:
        return 20.0
    if "world cup" in t and "qualif" not in t:
        return 60.0
    if any(w in t for w in ["euro", "copa amÃ©rica", "copa america", "african cup",
                            "afc asian cup", "gold cup", "confederations", "nations league",
                            "uefa euro", "championship"]):
        return 50.0
    if "qualif" in t or "qualification" in t:
        return 40.0
    return 30.0


def goal_multiplier(goal_diff: int) -> float:
    g = abs(goal_diff)
    if g <= 1:
        return 1.0
    if g == 2:
        return 1.5
    return (11.0 + g) / 8.0


def expected_score(elo_a: float, elo_b: float) -> float:
    return 1.0 / (1.0 + 10.0 ** (-(elo_a - elo_b) / 400.0))


def load_results() -> pd.DataFrame:
    df = pd.read_csv(RESULTS_CSV, parse_dates=["date"])
    df = df.dropna(subset=["home_score", "away_score"])
    df = df.sort_values("date").reset_index(drop=True)
    df["home_score"] = df["home_score"].astype(int)
    df["away_score"] = df["away_score"].astype(int)
    return df


def build_feature_table(df: pd.DataFrame):
    """Return (features_df, final_elo, final_form_points, final_form_gd, last_played)."""
    elo: dict[str, float] = defaultdict(lambda: BASE_RATING)
    form_pts: dict[str, deque] = defaultdict(lambda: deque(maxlen=10))
    form_gd: dict[str, deque] = defaultdict(lambda: deque(maxlen=10))

    rows = []
    for r in df.itertuples(index=False):
        h, a = r.home_team, r.away_team
        neutral = bool(r.neutral)
        eh, ea = elo[h], elo[a]
        hfa = 0.0 if neutral else HFA

        # pre-match features
        elo_diff = (eh + hfa) - ea
        h_form = float(np.mean(form_pts[h])) if form_pts[h] else 1.0
        a_form = float(np.mean(form_pts[a])) if form_pts[a] else 1.0
        h_gd = float(np.mean(form_gd[h])) if form_gd[h] else 0.0
        a_gd = float(np.mean(form_gd[a])) if form_gd[a] else 0.0

        hs, as_ = r.home_score, r.away_score
        if hs > as_:
            res = 0          # home win
            wh, wa = 1.0, 0.0
            ph, pa = 3, 0
        elif hs < as_:
            res = 2          # away win
            wh, wa = 0.0, 1.0
            ph, pa = 0, 3
        else:
            res = 1          # draw
            wh, wa = 0.5, 0.5
            ph, pa = 1, 1

        rows.append((
            r.date, h, a, neutral, k_factor(r.tournament) > 25,
            eh, ea, hfa, elo_diff,
            h_form, a_form, h_gd, a_gd,
            hs, as_, res,
        ))

        # update Elo
        k = k_factor(r.tournament)
        g = goal_multiplier(hs - as_)
        we = expected_score(eh + hfa, ea)
        delta = k * g * (wh - we)
        elo[h] = eh + delta
        elo[a] = ea - delta

        form_pts[h].append(ph); form_pts[a].append(pa)
        form_gd[h].append(hs - as_); form_gd[a].append(as_ - hs)

    cols = ["date", "home", "away", "neutral", "competitive",
            "elo_home", "elo_away", "hfa", "elo_diff",
            "home_form", "away_form", "home_gd", "away_gd",
            "home_score", "away_score", "result"]
    feats = pd.DataFrame(rows, columns=cols)

    final_form_pts = {t: (float(np.mean(d)) if d else 1.0) for t, d in form_pts.items()}
    final_form_gd = {t: (float(np.mean(d)) if d else 0.0) for t, d in form_gd.items()}
    return feats, dict(elo), final_form_pts, final_form_gd


def main():
    df = load_results()
    feats, elo, fpts, fgd = build_feature_table(df)
    feats.to_csv(OUT / "match_features.csv", index=False)

    state = {
        "elo": elo,
        "form_pts": fpts,
        "form_gd": fgd,
    }
    with open(OUT / "team_state.json", "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

    print(f"Built features for {len(feats):,} matches "
          f"({feats.date.min().date()} -> {feats.date.max().date()}).")
    top = sorted(elo.items(), key=lambda kv: -kv[1])[:15]
    print("\nTop 15 teams by current Elo:")
    for i, (t, r) in enumerate(top, 1):
        print(f"{i:2d}. {t:<22s} {r:7.1f}")


if __name__ == "__main__":
    main()
