"""
Monte-Carlo simulation of the FIFA World Cup 2026.

Engine: the trained Poisson goals model. For every ordered pair of the 48
qualified teams we precompute expected goals (mu) on neutral ground; a match is
then two Poisson draws. Host nations get an Elo bump. Knockout draws go to
extra time and then a (lightly Elo-weighted) penalty shootout.

We run N independent tournaments following the official 2026 group draw and
knockout bracket, then aggregate each team's probability of winning its group,
qualifying, and reaching every subsequent round including lifting the trophy.
"""

from __future__ import annotations

import json
from collections import defaultdict

import joblib
import numpy as np
import pandas as pd

from config import (GROUPS, R32, R16, QF, SF, FINAL, THIRD_PLACE_HOSTS,
                    HOSTS, OUT, canon)
from train import poisson_mus

HOST_BUMP = 50.0       # Elo bonus for USA / Canada / Mexico (home tournament)
KO_EXTRA_FACTOR = 0.35  # extra-time goals scale relative to 90-min mu


def load_state():
    with open(OUT / "team_state.json", encoding="utf-8") as f:
        return json.load(f)


def load_squad_adjustments():
    """team -> Elo adjustment from the squad-quality layer (0 if unavailable)."""
    path = OUT / "club_adjustments.csv"
    if not path.exists():
        return {}
    df = pd.read_csv(path)
    return dict(zip(df["team"], df["elo_adjust"]))


def build_team_table(use_squads=True):
    """Return ordered team list + effective Elo and form for the 48 teams."""
    state = load_state()
    elo, form = state["elo"], state["form_pts"]
    adjust = load_squad_adjustments() if use_squads else {}
    teams, base_elo, base_form, group_of = [], {}, {}, {}
    for g, members in GROUPS.items():
        for t in members:
            tc = canon(t)
            teams.append(tc)
            e = elo.get(tc, 1500.0)
            if tc in HOSTS:
                e += HOST_BUMP
            e += adjust.get(tc, 0.0)
            base_elo[tc] = e
            base_form[tc] = form.get(tc, 1.0)
            group_of[tc] = g
    return teams, base_elo, base_form, group_of


def build_mu_matrix(teams, base_elo, base_form, model):
    """mu[i, j] = expected goals of team i vs team j on neutral ground."""
    n = len(teams)
    mu = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            ma, _ = poisson_mus(model, base_elo[teams[i]], base_elo[teams[j]],
                                comp=1, fa=base_form[teams[i]],
                                fb=base_form[teams[j]], home_a=0, home_b=0)
            mu[i, j] = ma
    return mu


class Simulator:
    def __init__(self, n_sims=50_000, seed=7, use_squads=True):
        self.teams, self.base_elo, self.base_form, self.group_of = build_team_table(use_squads)
        self.idx = {t: i for i, t in enumerate(self.teams)}
        self.elo_arr = np.array([self.base_elo[t] for t in self.teams])
        model = joblib.load(OUT / "poisson_model.joblib")
        self.mu = build_mu_matrix(self.teams, self.base_elo, self.base_form, model)
        self.n_sims = n_sims
        self.rng = np.random.default_rng(seed)

    # ---- single match -----------------------------------------------------
    def play(self, a, b, knockout=False):
        """Return (winner_idx, ga, gb). a, b are team indices."""
        ga = self.rng.poisson(self.mu[a, b])
        gb = self.rng.poisson(self.mu[b, a])
        if ga > gb:
            return a, ga, gb
        if gb > ga:
            return b, ga, gb
        if not knockout:
            return None, ga, gb  # draw allowed in group stage
        # extra time
        ea = self.rng.poisson(self.mu[a, b] * KO_EXTRA_FACTOR)
        eb = self.rng.poisson(self.mu[b, a] * KO_EXTRA_FACTOR)
        if ea != eb:
            return (a if ea > eb else b), ga + ea, gb + eb
        # penalty shootout: lightly weighted by Elo
        pa = 1.0 / (1.0 + 10.0 ** (-(self.elo_arr[a] - self.elo_arr[b]) / 800.0))
        return (a if self.rng.random() < pa else b), ga + ea, gb + eb

    # ---- group stage ------------------------------------------------------
    def play_group(self, members):
        idxs = [self.idx[t] for t in members]
        pts = defaultdict(int); gf = defaultdict(int); ga = defaultdict(int)
        for x in range(4):
            for y in range(x + 1, 4):
                a, b = idxs[x], idxs[y]
                w, sa, sb = self.play(a, b)
                gf[a] += sa; ga[a] += sb; gf[b] += sb; ga[b] += sa
                if w is None:
                    pts[a] += 1; pts[b] += 1
                elif w == a:
                    pts[a] += 3
                else:
                    pts[b] += 3
        # rank: points, GD, GF, tiny random jitter
        def key(t):
            return (pts[t], gf[t] - ga[t], gf[t], self.rng.random())
        ranked = sorted(idxs, key=key, reverse=True)
        third = ranked[2]
        third_key = (pts[third], gf[third] - ga[third], gf[third])
        return ranked, third, third_key

    # ---- full tournament --------------------------------------------------
    def play_tournament(self):
        firsts, seconds, thirds = {}, {}, []
        for g, members in GROUPS.items():
            ranked, third, tkey = self.play_group(members)
            firsts[g] = ranked[0]
            seconds[g] = ranked[1]
            thirds.append((g, third, tkey))

        # best 8 of 12 third-place teams
        thirds_sorted = sorted(thirds, key=lambda x: (x[2][0], x[2][1], x[2][2],
                                                      self.rng.random()), reverse=True)
        qualified_thirds = thirds_sorted[:8]

        # allocate thirds to the 8 winner-slots, avoiding same-group rematch
        host_groups = [THIRD_PLACE_HOSTS[m] for m in sorted(THIRD_PLACE_HOSTS)]
        third_assign = self._assign_thirds(host_groups, qualified_thirds)

        # resolve R32 participants
        def resolve(slot):
            pos, grp = slot
            if pos == "1":
                return firsts[grp]
            if pos == "2":
                return seconds[grp]
            return None  # placeholder, filled for thirds below

        r32_win = {}
        reached = defaultdict(set)  # team_idx -> set of rounds reached
        for t in list(firsts.values()) + list(seconds.values()):
            reached[t].add("R32")
        for _, t, _ in qualified_thirds:
            reached[t].add("R32")

        for m, (sa, sb) in R32.items():
            wg = THIRD_PLACE_HOSTS.get(m)
            a = firsts[wg] if wg else resolve(sa)
            if sa[0] == "3":
                a = third_assign[m]
            b = third_assign[m] if sb[0] == "3" else resolve(sb)
            w, _, _ = self.play(a, b, knockout=True)
            r32_win[m] = w
            reached[w].add("R16")

        r16_win = {}
        for m, (m1, m2) in R16.items():
            w, _, _ = self.play(r32_win[m1], r32_win[m2], knockout=True)
            r16_win[m] = w
            reached[w].add("QF")

        qf_win = {}
        for m, (m1, m2) in QF.items():
            w, _, _ = self.play(r16_win[m1], r16_win[m2], knockout=True)
            qf_win[m] = w
            reached[w].add("SF")

        sf_win = {}
        for m, (m1, m2) in SF.items():
            w, _, _ = self.play(qf_win[m1], qf_win[m2], knockout=True)
            sf_win[m] = w
            reached[w].add("FINAL")

        champ, _, _ = self.play(sf_win[FINAL[0]], sf_win[FINAL[1]], knockout=True)
        reached[champ].add("CHAMP")
        return firsts, seconds, reached, champ

    def _assign_thirds(self, host_groups, qualified_thirds):
        """Greedily map qualifying thirds to winner-slots, avoiding same group."""
        r32_slots = [m for m in sorted(THIRD_PLACE_HOSTS)]  # match numbers
        winners_group = {m: THIRD_PLACE_HOSTS[m] for m in r32_slots}
        thirds = [(g, t) for g, t, _ in qualified_thirds]
        self.rng.shuffle(thirds)
        assign = {}
        used = set()
        for m in r32_slots:
            wg = winners_group[m]
            choice = None
            for k, (g, t) in enumerate(thirds):
                if k in used:
                    continue
                if g != wg:
                    choice = (k, t); break
            if choice is None:  # fallback: take any remaining
                for k, (g, t) in enumerate(thirds):
                    if k not in used:
                        choice = (k, t); break
            used.add(choice[0])
            assign[m] = choice[1]
        return assign

    # ---- Monte Carlo ------------------------------------------------------
    def run(self):
        n = self.n_sims
        win_group = defaultdict(int)
        runner_up = defaultdict(int)
        rounds = {r: defaultdict(int) for r in ["R32", "R16", "QF", "SF", "FINAL", "CHAMP"]}
        for _ in range(n):
            firsts, seconds, reached, champ = self.play_tournament()
            for g in GROUPS:
                win_group[self.teams[firsts[g]]] += 1
                runner_up[self.teams[seconds[g]]] += 1
            for ti, rset in reached.items():
                for r in rset:
                    rounds[r][self.teams[ti]] += 1

        rows = []
        for t in self.teams:
            rows.append({
                "team": t,
                "group": self.group_of[t],
                "elo": round(self.base_elo[t], 1),
                "win_group": win_group[t] / n,
                "qualify_R32": rounds["R32"][t] / n,
                "reach_R16": rounds["R16"][t] / n,
                "reach_QF": rounds["QF"][t] / n,
                "reach_SF": rounds["SF"][t] / n,
                "reach_final": rounds["FINAL"][t] / n,
                "win_title": rounds["CHAMP"][t] / n,
            })
        df = pd.DataFrame(rows).sort_values("win_title", ascending=False).reset_index(drop=True)
        return df


def main():
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000
    sim = Simulator(n_sims=n)
    print(f"Running {n:,} Monte-Carlo tournaments...")
    df = sim.run()
    df.to_csv(OUT / "wc2026_probabilities.csv", index=False)

    pd.set_option("display.width", 150)
    pd.set_option("display.max_rows", 60)
    show = df.copy()
    for c in ["win_group", "qualify_R32", "reach_R16", "reach_QF",
              "reach_SF", "reach_final", "win_title"]:
        show[c] = (show[c] * 100).round(1)
    print("\n===== WC 2026 — title & round probabilities (%) =====")
    print(show[["team", "group", "elo", "qualify_R32", "reach_QF",
                "reach_SF", "reach_final", "win_title"]].head(24).to_string(index=False))
    print(f"\nSaved full table -> {OUT / 'wc2026_probabilities.csv'}")


if __name__ == "__main__":
    main()
