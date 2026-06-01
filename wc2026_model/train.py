"""
Model training + honest temporal backtest.

Two models, both trained on the leak-free match features:

1. Outcome classifier (XGBoost, 3-class: home win / draw / away win)
   -> used to report calibrated match probabilities.

2. Symmetric Poisson goals model (sklearn PoissonRegressor)
   -> predicts expected goals for either side of any match-up; this is the
      engine that drives the Monte-Carlo tournament simulation (it yields
      scorelines, so group tables and knockout tie-breaks fall out naturally).

Backtest = walk-forward: for each of the 2018 and 2022 World Cups we train only
on matches that happened *before* the tournament and score the tournament's
matches. We compare against a pure-Elo baseline.
"""

from __future__ import annotations

import math
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import accuracy_score, log_loss
from xgboost import XGBClassifier

from config import OUT, RESULTS_CSV

warnings.filterwarnings("ignore")

# Elo differences are in the hundreds; rescale so the Poisson log-link stays
# numerically stable (otherwise exp(coef * 800) overflows -> NaN coefficients).
ELO_SCALE = 100.0

CLF_FEATURES = ["elo_diff", "neutral", "competitive", "home_form", "away_form",
                "home_gd", "away_gd"]


def load_features() -> pd.DataFrame:
    df = pd.read_csv(OUT / "match_features.csv", parse_dates=["date"])
    df["neutral"] = df["neutral"].astype(int)
    df["competitive"] = df["competitive"].astype(int)
    return df


# ---------------------------------------------------------------------------
# Poisson goals model (symmetric, one row per team per match)
# ---------------------------------------------------------------------------
def make_poisson_frame(df: pd.DataFrame) -> pd.DataFrame:
    home = pd.DataFrame({
        "elo_adv": df["elo_diff"] / ELO_SCALE,
        "is_home": (1 - df["neutral"]),
        "competitive": df["competitive"],
        "form_att": df["home_form"],
        "form_def": df["away_form"],
        "goals": df["home_score"],
    })
    away = pd.DataFrame({
        "elo_adv": -df["elo_diff"] / ELO_SCALE,
        "is_home": 0,
        "competitive": df["competitive"],
        "form_att": df["away_form"],
        "form_def": df["home_form"],
        "goals": df["away_score"],
    })
    return pd.concat([home, away], ignore_index=True)


POIS_FEATURES = ["elo_adv", "is_home", "competitive", "form_att", "form_def"]


def fit_poisson(df: pd.DataFrame) -> PoissonRegressor:
    frame = make_poisson_frame(df)
    model = PoissonRegressor(alpha=1e-4, max_iter=500)
    model.fit(frame[POIS_FEATURES], frame["goals"])
    return model


def poisson_mus(model: PoissonRegressor, elo_a, elo_b, comp=1, fa=1.5, fb=1.5,
                home_a=0, home_b=0):
    """Expected goals (mu_a, mu_b) for A vs B given Elo and context."""
    x = pd.DataFrame(
        [[(elo_a - elo_b) / ELO_SCALE, home_a, comp, fa, fb],
         [(elo_b - elo_a) / ELO_SCALE, home_b, comp, fb, fa]],
        columns=POIS_FEATURES,
    )
    mu = model.predict(x)
    return float(mu[0]), float(mu[1])


def poisson_outcome_probs(mu_a, mu_b, max_goals=10):
    """P(A win), P(draw), P(B win) from independent Poissons."""
    ga = np.array([np.exp(-mu_a) * mu_a ** k / math.factorial(k) for k in range(max_goals + 1)])
    gb = np.array([np.exp(-mu_b) * mu_b ** k / math.factorial(k) for k in range(max_goals + 1)])
    m = np.outer(ga, gb)
    p_a = np.tril(m, -1).sum()
    p_draw = np.trace(m)
    p_b = np.triu(m, 1).sum()
    s = p_a + p_draw + p_b
    return p_a / s, p_draw / s, p_b / s


# ---------------------------------------------------------------------------
# Classifier
# ---------------------------------------------------------------------------
def fit_classifier(df: pd.DataFrame) -> XGBClassifier:
    clf = XGBClassifier(
        n_estimators=400, max_depth=4, learning_rate=0.03,
        subsample=0.85, colsample_bytree=0.85, min_child_weight=5,
        objective="multi:softprob", num_class=3, eval_metric="mlogloss",
        n_jobs=-1, random_state=42,
    )
    clf.fit(df[CLF_FEATURES], df["result"])
    return clf


# ---------------------------------------------------------------------------
# Baseline: pure Elo win/draw/loss probabilities
# ---------------------------------------------------------------------------
def elo_baseline_probs(elo_diff: np.ndarray) -> np.ndarray:
    p_home = 1.0 / (1.0 + 10.0 ** (-elo_diff / 400.0))
    p_away = 1.0 - p_home
    draw = 0.26 * np.exp(-((elo_diff / 350.0) ** 2))  # draw most likely near parity
    p_home_adj = p_home * (1 - draw)
    p_away_adj = p_away * (1 - draw)
    return np.vstack([p_home_adj, draw, p_away_adj]).T


# ---------------------------------------------------------------------------
# Backtest
# ---------------------------------------------------------------------------
def backtest(df: pd.DataFrame):
    print("=" * 68)
    print("WALK-FORWARD BACKTEST  (train on past only, test on the WC)")
    print("=" * 68)
    for year in (2018, 2022):
        start = pd.Timestamp(f"{year}-06-01")
        end = pd.Timestamp(f"{year}-12-31")
        train = df[df.date < start]
        test = df[(df.date >= start) & (df.date <= end) & df.tournament_is_wc]
        if test.empty:
            continue

        clf = fit_classifier(train)
        pois = fit_poisson(train)

        y = test["result"].values
        # classifier
        p_clf = clf.predict_proba(test[CLF_FEATURES])
        acc_clf = accuracy_score(y, p_clf.argmax(1))
        ll_clf = log_loss(y, p_clf, labels=[0, 1, 2])
        # poisson
        p_pois = np.array([
            poisson_outcome_probs(*poisson_mus(
                pois, r.elo_home, r.elo_away, int(r.competitive),
                r.home_form, r.away_form, 1 - int(r.neutral), 0))
            for r in test.itertuples()
        ])
        acc_pois = accuracy_score(y, p_pois.argmax(1))
        ll_pois = log_loss(y, p_pois, labels=[0, 1, 2])
        # elo baseline
        p_elo = elo_baseline_probs(test["elo_diff"].values)
        acc_elo = accuracy_score(y, p_elo.argmax(1))
        ll_elo = log_loss(y, p_elo, labels=[0, 1, 2])

        print(f"\n{year} World Cup  ({len(test)} matches)")
        print(f"  {'model':<14}{'accuracy':>10}{'log-loss':>11}")
        print(f"  {'Elo baseline':<14}{acc_elo:>10.3f}{ll_elo:>11.3f}")
        print(f"  {'Poisson':<14}{acc_pois:>10.3f}{ll_pois:>11.3f}")
        print(f"  {'XGBoost':<14}{acc_clf:>10.3f}{ll_clf:>11.3f}")


def main():
    df = load_features()
    # mark World Cup finals matches using the raw tournament column
    raw = pd.read_csv(RESULTS_CSV, parse_dates=["date"])
    raw = raw.dropna(subset=["home_score", "away_score"]).sort_values("date").reset_index(drop=True)
    df = df.reset_index(drop=True)
    df["tournament_is_wc"] = (raw["tournament"] == "FIFA World Cup").values

    backtest(df)

    print("\nTraining final models on ALL data through", df.date.max().date(), "...")
    clf = fit_classifier(df)
    pois = fit_poisson(df)
    joblib.dump(clf, OUT / "clf_model.joblib")
    joblib.dump(pois, OUT / "poisson_model.joblib")
    print("Saved clf_model.joblib and poisson_model.joblib")

    imp = pd.Series(clf.feature_importances_, index=CLF_FEATURES).sort_values(ascending=False)
    print("\nClassifier feature importance:")
    for k, v in imp.items():
        print(f"  {k:<12s} {v:.3f}")


if __name__ == "__main__":
    main()
