"""
Static configuration for the FIFA World Cup 2026 prediction model:
the official group draw, the official knockout bracket, team-name
normalisation, and host nations.

Sources: FIFA Final Draw (Washington DC, 5 Dec 2025) and the official
2026 match schedule (Round of 32 -> Final).
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "extracted"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

RESULTS_CSV = DATA / "archive5" / "results.csv"
SHOOTOUTS_CSV = DATA / "archive5" / "shootouts.csv"
ELO_CSV = DATA / "archive1" / "elo_ratings_wc2026.csv"
FIFA_RANK_CSV = DATA / "archive2" / "fifa_mens_rank.csv"

# ---------------------------------------------------------------------------
# Team-name normalisation -> canonical names used in results.csv (training)
# ---------------------------------------------------------------------------
NAME_MAP = {
    "Czechia": "Czech Republic",
    "Turkiye": "Turkey",
    "Türkiye": "Turkey",
    "Cabo Verde": "Cape Verde",
    "Korea Republic": "South Korea",
    "USA": "United States",
    "Cote d'Ivoire": "Ivory Coast",
    "Congo DR": "DR Congo",
}


def canon(name: str) -> str:
    """Normalise any team name to the canonical name used in results.csv."""
    name = name.strip()
    return NAME_MAP.get(name, name)


# ---------------------------------------------------------------------------
# Host nations (get a home-advantage bump in their own country)
# ---------------------------------------------------------------------------
HOSTS = {"United States", "Canada", "Mexico"}

# ---------------------------------------------------------------------------
# Official group draw (canonical names). Order within a group is the seeding
# pot order (pot 1 -> pot 4) which only matters cosmetically.
# ---------------------------------------------------------------------------
GROUPS = {
    "A": ["Mexico", "South Korea", "South Africa", "Czech Republic"],
    "B": ["Canada", "Switzerland", "Qatar", "Bosnia and Herzegovina"],
    "C": ["Brazil", "Morocco", "Scotland", "Haiti"],
    "D": ["United States", "Australia", "Paraguay", "Turkey"],
    "E": ["Germany", "Ecuador", "Ivory Coast", "Curaçao"],
    "F": ["Netherlands", "Japan", "Tunisia", "Sweden"],
    "G": ["Belgium", "Iran", "Egypt", "New Zealand"],
    "H": ["Spain", "Uruguay", "Saudi Arabia", "Cape Verde"],
    "I": ["France", "Senegal", "Norway", "Iraq"],
    "J": ["Argentina", "Austria", "Algeria", "Jordan"],
    "K": ["Portugal", "Colombia", "Uzbekistan", "DR Congo"],
    "L": ["England", "Croatia", "Panama", "Ghana"],
}

# ---------------------------------------------------------------------------
# Official Round of 32 bracket (from the published 2026 schedule).
# Each entry: (slotA, slotB) where a slot is one of:
#   ("1", "E")  -> winner of group E
#   ("2", "C")  -> runner-up of group C
#   ("3", None) -> a qualifying best-third-place team (assigned at sim time)
# ---------------------------------------------------------------------------
R32 = {
    1:  (("2", "A"), ("2", "B")),
    2:  (("1", "E"), ("3", None)),
    3:  (("1", "F"), ("2", "C")),
    4:  (("1", "C"), ("2", "F")),
    5:  (("1", "I"), ("3", None)),
    6:  (("2", "E"), ("2", "I")),
    7:  (("1", "A"), ("3", None)),
    8:  (("1", "L"), ("3", None)),
    9:  (("1", "D"), ("3", None)),
    10: (("1", "G"), ("3", None)),
    11: (("2", "K"), ("2", "L")),
    12: (("1", "H"), ("2", "J")),
    13: (("1", "B"), ("3", None)),
    14: (("1", "J"), ("2", "H")),
    15: (("1", "K"), ("3", None)),
    16: (("2", "D"), ("2", "G")),
}

# Group winners that face a third-place team, in R32 match order.
# Used together with the FIFA third-place allocation logic.
THIRD_PLACE_HOSTS = {  # r32_match -> group whose WINNER hosts a 3rd-placer
    2: "E", 5: "I", 7: "A", 8: "L", 9: "D", 10: "G", 13: "B", 15: "K",
}

# Round of 16: each match = winners of two R32 matches.
R16 = {
    1: (2, 5),
    2: (1, 3),
    3: (4, 6),
    4: (7, 8),
    5: (11, 12),
    6: (9, 10),
    7: (14, 16),
    8: (13, 15),
}

# Quarter-finals: winners of R16 matches.
QF = {
    1: (1, 2),
    2: (5, 6),
    3: (3, 4),
    4: (7, 8),
}

# Semi-finals: winners of QF matches.
SF = {
    1: (1, 2),
    2: (3, 4),
}

# Final: winners of the two semi-finals.
FINAL = (1, 2)
