"""Compare title odds with vs. without the squad-quality layer."""
import sys
import warnings

import pandas as pd

from simulate import Simulator

warnings.filterwarnings("ignore")

n = int(sys.argv[1]) if len(sys.argv) > 1 else 20_000

base = Simulator(n_sims=n, use_squads=False).run()[["team", "win_title"]]
base = base.rename(columns={"win_title": "base"})
squad = Simulator(n_sims=n, use_squads=True).run()[["team", "win_title"]]
squad = squad.rename(columns={"win_title": "squad"})

m = base.merge(squad, on="team")
m["delta"] = m["squad"] - m["base"]
m = m.sort_values("squad", ascending=False).head(16)

print(f"\nTitle odds: baseline (Elo only) vs squad-aware  ({n:,} sims each)\n")
print(f"{'team':<16}{'Elo-only':>10}{'squad-aware':>13}{'change':>9}")
for _, r in m.iterrows():
    print(f"{r.team:<16}{r.base*100:9.1f}%{r.squad*100:12.1f}%{(r.delta*100):+8.1f}")
