"""
One-command pipeline: features -> training/backtest -> simulation + report.

Usage:
    python run_all.py [n_sims]      # default 50000
"""

import subprocess
import sys

N = sys.argv[1] if len(sys.argv) > 1 else "50000"
# club_features must run before report/export so the simulator picks up the
# squad-quality adjustments (simulate.py reads outputs/club_adjustments.csv).
STEPS = [
    ["python", "elo_features.py"],
    ["python", "train.py"],
    ["python", "club_features.py"],
    ["python", "report.py", N],
    ["python", "export_bracket.py"],
]

for step in STEPS:
    print(f"\n>>> {' '.join(step)}")
    r = subprocess.run(step)
    if r.returncode != 0:
        sys.exit(f"Step failed: {' '.join(step)}")
print("\nDone. See ../outputs/ for results.")
