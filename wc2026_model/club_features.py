"""
Squad-aware team adjustments derived from the actual 2026 call-ups.

For each team we turn its players' clubs into:
  - squad_quality : mean club-score of the projected core (top-N players)
  - elite_share   : fraction of the core playing at elite/top clubs
  - cohesion      : Herfindahl concentration of clubs (shared-club chemistry)

These are z-scored across the 48 teams and combined into a single Elo
adjustment that is blended into the simulator. The coefficients are a reasoned
prior (we have no historical squad data to backtest squad effects), deliberately
modest so Elo remains the backbone and the squad layer is a correction.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from club_strength import club_score
from squads_2026 import SQUADS
from config import OUT, canon

CORE_N = 17            # projected matchday core (XI + key rotation)
ELITE_CUTOFF = 85      # club_score >= this counts as an "elite" club

# How strongly each z-scored feature moves a team's effective Elo.
W_QUALITY = 26.0       # +/- ~2 sd of squad quality -> ~+/-52 Elo
W_COHESION = 7.0
QUALITY_CLIP = 2.5


def team_metrics():
    rows = []
    for team, clubs in SQUADS.items():
        scores = sorted((club_score(c) for c in clubs), reverse=True)
        core = scores[:CORE_N]
        quality = float(np.mean(core))
        elite_share = float(np.mean([s >= ELITE_CUTOFF for s in core]))
        # cohesion: Herfindahl index over clubs (full squad)
        counts = pd.Series(clubs).value_counts(normalize=True)
        cohesion = float((counts ** 2).sum())
        rows.append({
            "team": canon(team), "squad_quality": quality,
            "elite_share": elite_share, "cohesion": cohesion,
            "n_players": len(clubs),
        })
    return pd.DataFrame(rows)


def build_adjustments() -> pd.DataFrame:
    df = team_metrics()
    q_z = (df["squad_quality"] - df["squad_quality"].mean()) / df["squad_quality"].std()
    c_z = (df["cohesion"] - df["cohesion"].mean()) / df["cohesion"].std()
    df["quality_z"] = q_z
    df["cohesion_z"] = c_z
    df["elo_adjust"] = (W_QUALITY * q_z.clip(-QUALITY_CLIP, QUALITY_CLIP)
                        + W_COHESION * c_z.clip(-2, 2))
    df = df.sort_values("elo_adjust", ascending=False).reset_index(drop=True)
    df.to_csv(OUT / "club_adjustments.csv", index=False)
    return df


def main():
    df = build_adjustments()
    pd.set_option("display.width", 160)
    show = df.copy()
    show["squad_quality"] = show["squad_quality"].round(1)
    show["elite_share"] = (show["elite_share"] * 100).round(0)
    show["elo_adjust"] = show["elo_adjust"].round(1)
    print("Squad-quality adjustments (top 15 and bottom 8):\n")
    cols = ["team", "squad_quality", "elite_share", "elo_adjust", "n_players"]
    print(show[cols].head(15).to_string(index=False))
    print("  ...")
    print(show[cols].tail(8).to_string(index=False))
    print(f"\nSaved -> {OUT / 'club_adjustments.csv'}")


if __name__ == "__main__":
    main()
