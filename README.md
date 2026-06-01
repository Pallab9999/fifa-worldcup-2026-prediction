# FIFA World Cup 2026 — Match & Tournament Prediction Model

A machine-learning pipeline that predicts every stage of the 2026 FIFA World Cup
(group stage → knockouts → champion) from historical international football data,
plus a squad-quality adjustment layer derived from the actual 2026 call-ups.

The model produces calibrated match probabilities, expected group tables, a
single most-likely knockout bracket, and Monte-Carlo title odds.

**Live interactive bracket:** https://pallab9999.github.io/fifa-worldcup-2026-prediction/

## Project purpose

The 2026 World Cup is the first with **48 teams, 12 groups, and a top-2 +
8-best-thirds** qualification format. This project:

1. Builds a **leak-free Elo rating** for every national team from 150 years of
   results (pre-match ratings only — no information from a match leaks into its
   own features).
2. Trains two complementary models: an **XGBoost** outcome classifier for
   calibrated match probabilities, and a **Poisson goals model** that generates
   scorelines (so group tables and knockout tie-breaks fall out naturally).
3. Adds a **squad-quality layer** that turns each team's called-up players'
   clubs into a modest Elo adjustment.
4. Runs a **Monte-Carlo simulation** of the official 2026 draw and bracket to
   estimate each team's probability of winning its group, advancing, and
   lifting the trophy.

## Repository structure

```
.
├── wc2026_model/            # source package (the "/src" of this project)
│   ├── config.py            # group draw, knockout bracket, name normalisation
│   ├── elo_features.py      # leak-free Elo + form feature engineering
│   ├── train.py             # XGBoost + Poisson models, walk-forward backtest
│   ├── simulate.py          # Monte-Carlo tournament engine
│   ├── report.py            # group tables, most-likely bracket, title-odds chart
│   ├── club_strength.py     # club name -> 0-100 quality score
│   ├── squads_2026.py       # 2026 call-ups (team -> player clubs)
│   ├── club_features.py     # squad-quality -> per-team Elo adjustment
│   ├── export_bracket.py    # export full bracket + odds to JSON (for the visualizer)
│   ├── compare_squads.py    # utility: title odds with vs. without the squad layer
│   └── run_all.py           # one-command pipeline
├── docs/                    # standalone web visualizer (GitHub Pages site)
│   └── index.html           # self-contained interactive bracket (no build step)
├── visualizer/              # Cursor Canvas source of the visualizer
│   └── wc2026-bracket.canvas.tsx
├── extracted/               # input datasets (git-ignored — see "Data sources")
├── outputs/                 # generated models, features, results (git-ignored)
├── tests/                   # lightweight invariant tests
├── requirements.txt
└── README.md
```

`extracted/` and `outputs/` are intentionally **not committed** (see
[`.gitignore`](.gitignore)) — datasets are third-party and outputs are fully
reproducible from `run_all.py`.

## Data sources

The pipeline trains on one file; the others are reference/exploratory.

| Path | Used by code | Role | Source |
|---|---|---|---|
| `extracted/archive5/results.csv` | **Yes** (`elo_features.py`, `train.py`) | Training corpus — all internationals (1872–2026) | [Kaggle: International football results](https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017) |
| `extracted/archive1/elo_ratings_wc2026.csv` | No (reference) | Pre-tournament Elo & team metadata for the 48 qualifiers | eloratings.net via Kaggle (CC BY-SA 4.0) |
| `extracted/archive2/fifa_mens_rank.csv` | No (reference) | FIFA ranking cross-check | [Kaggle: FIFA rankings](https://www.kaggle.com/datasets/cashncarry/fifaworldranking) |
| `extracted/archive3`, `extracted/archive4` | No (context) | Historical World Cup match archives | Kaggle |

Download the datasets from the links above and place them under `extracted/`
preserving the `archiveN/` folder names referenced in `config.py`. Only
`archive5/results.csv` is required to run the full pipeline.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### One command

```bash
cd wc2026_model
python run_all.py 50000          # 50,000 Monte-Carlo tournaments (default)
```

This runs feature engineering → model training/backtest → squad layer →
report, and writes everything to `outputs/`.

### Step by step

```bash
cd wc2026_model
python elo_features.py           # -> outputs/match_features.csv, team_state.json
python train.py                  # -> outputs/clf_model.joblib, poisson_model.joblib (+ backtest)
python club_features.py          # -> outputs/club_adjustments.csv (squad layer)
python report.py 50000           # -> group tables, bracket, title-odds chart + table
python export_bracket.py         # -> outputs/bracket_full.json (for the visualizer)
```

### Outputs

| File | Contents |
|---|---|
| `wc2026_probabilities.csv` | Per-team round-by-round probabilities |
| `wc2026_predicted_bracket.json` | Concrete predicted bracket + champion |
| `bracket_full.json` | Full bracket with per-match probabilities + title odds |
| `wc2026_title_odds.png` | Title-odds chart |
| `clf_model.joblib`, `poisson_model.joblib` | Trained models |

## Approach

- **Elo (`elo_features.py`)** — World-Football-style Elo with importance-weighted
  K-factor, goal-difference multiplier, and home-field advantage. Ratings are
  recorded *before* each match, then updated, so backtests are leak-free.
- **Models (`train.py`)** — XGBoost 3-class classifier for reported match
  probabilities; symmetric Poisson goals model as the simulation engine.
- **Squad layer (`club_features.py`, `club_strength.py`)** — call-ups → club
  quality, elite share, and cohesion, z-scored into a deliberately modest Elo
  adjustment so Elo remains the backbone.
- **Simulation (`simulate.py`)** — Monte-Carlo over the official 2026 group draw
  and knockout bracket (`config.py`); hosts get a home-advantage bump; knockout
  draws go to extra time then an Elo-weighted shootout.

### Backtest accuracy (out-of-sample, walk-forward)

| Tournament | Elo baseline | Poisson | XGBoost |
|---|---|---|---|
| 2018 WC | 56.2% | 54.7% | 53.1% |
| 2022 WC | 54.7% | 56.2% | 51.6% |

~55% match accuracy is near the realistic ceiling for football outcome
prediction (draws make it inherently noisy); the value is in the *calibrated
probabilities* that drive the simulation.

## Bracket visualizer

The exported `bracket_full.json` feeds an interactive React bracket visualizer
(group standings, knockout propagation, prediction modes, and Monte-Carlo
champion odds). The visualizer is maintained separately from this model package.

## Limitations

- Football outcomes are inherently noisy; treat probabilities, not the single
  most-likely bracket, as the real output.
- The squad-quality coefficients are a reasoned prior — there is no historical
  squad dataset to backtest them, so they are kept intentionally small.
- The squad layer relies on a hand-maintained club-strength table; unrecognised
  clubs fall back to a conservative default.
- The Elo variant used is not FIFA's official ranking formula.

## Future improvements

- Pin dependency versions and add CI to run the test suite.
- Backtest the squad-quality layer once historical call-up data is available.
- Add player-level availability (injuries/form) rather than club-level proxies.
- Calibrate knockout extra-time/shootout parameters against historical data.

## License & attribution

Code in this repository is provided for research and educational use. Datasets
remain under their original licenses — notably the Elo dataset is **CC BY-SA
4.0**, crediting *World Football Elo Ratings* (eloratings.net). Please credit
the upstream dataset authors when reusing the data.
