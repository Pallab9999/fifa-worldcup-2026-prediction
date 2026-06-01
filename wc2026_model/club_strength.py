"""
Club-strength rating engine.

Maps a club name to a 0-100 quality score that proxies the level a player
competes at week-to-week. This is the bridge from "which players are called up"
to a per-team squad-quality number.

Scores are tiered by competitive level (Champions-League elite down to minor
domestic leagues). Names are normalised (lowercased, accents stripped, common
variants merged) so the lookup is robust. Unknown clubs fall back to a modest
default, and a few league-keyword heuristics catch the long tail.
"""

from __future__ import annotations

import unicodedata


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().replace(".", "").replace("-", " ").split())


# --- tiers ----------------------------------------------------------------
_ELITE = 96      # CL-winning calibre
_TOP = 89        # top-5 league heavyweights / strong CL sides
_STRONG = 81     # solid top-5 league clubs
_GOOD = 72       # top clubs of strong secondary leagues (NED/POR/BEL/TUR/SCO...)
_MIDEU = 62      # mid secondary-league / lower top-5 league / big Saudi
_DEV = 55        # MLS / Liga MX / Brazil-Arg big / Gulf / Russia
_MINOR = 47      # smaller domestic leagues (default)

_RAW = {
    _ELITE: ["real madrid", "manchester city", "bayern munich", "paris saint germain",
             "liverpool", "arsenal", "barcelona", "inter milan", "internazionale"],
    _TOP: ["atletico madrid", "chelsea", "manchester united", "tottenham",
           "tottenham hotspur", "juventus", "napoli", "ac milan", "borussia dortmund",
           "bayer leverkusen", "atalanta", "newcastle united", "newcastle",
           "aston villa", "benfica", "sporting cp", "sporting lisbon", "rb leipzig",
           "porto", "marseille"],
    _STRONG: ["brighton", "brighton & hove albion", "brighton and hove albion",
              "crystal palace", "fulham", "west ham", "west ham united",
              "bournemouth", "afc bournemouth", "brentford", "nottingham forest",
              "wolverhampton", "wolverhampton wanderers", "wolves", "everton",
              "sunderland", "leeds united", "leeds", "burnley", "southampton",
              "as monaco", "monaco", "lille", "lyon", "nice", "ogc nice", "rennes",
              "lens", "strasbourg", "as roma", "roma", "fiorentina", "bologna",
              "torino", "como", "udinese", "sassuolo", "genoa", "athletic club",
              "athletic bilbao", "real sociedad", "real betis", "villarreal",
              "valencia", "girona", "celta vigo", "osasuna", "mallorca",
              "vfb stuttgart", "stuttgart", "eintracht frankfurt", "sc freiburg",
              "freiburg", "tsg hoffenheim", "hoffenheim", "mainz", "mainz 05",
              "werder bremen", "fc augsburg", "augsburg", "vfl wolfsburg", "wolfsburg",
              "borussia monchengladbach", "monchengladbach", "psv eindhoven", "psv",
              "ajax", "feyenoord"],
    _GOOD: ["galatasaray", "fenerbahce", "besiktas", "celtic", "rangers",
            "club brugge", "genk", "racing genk", "anderlecht",
            "union saint gilloise", "royale union saint gilloise",
            "union st gilloise", "union st gilloise", "rb salzburg",
            "red bull salzburg", "young boys", "slavia prague", "sparta prague",
            "viktoria plzen", "dinamo zagreb", "olympiacos", "paok", "aek athens",
            "braga", "copenhagen", "kobenhavn", "midtjylland", "fc midtjylland",
            "shakhtar", "red star belgrade", "hajduk split", "rijeka", "pisa",
            "pafos", "rb salzburg", "ludogorets razgrad", "fcsb"],
    _MIDEU: ["hull city", "norwich city", "norwich", "middlesbrough", "swansea city",
             "stoke city", "derby county", "watford", "coventry city",
             "birmingham city", "ipswich town", "charlton athletic", "wrexham",
             "sheffield united", "hamburger sv", "hamburg sv", "hamburg", "schalke 04",
             "fortuna dusseldorf", "hannover 96", "karlsruher sc", "holstein kiel",
             "st pauli", "cremonese", "sampdoria", "venezia", "le havre", "le havre ac",
             "auxerre", "aj auxerre", "metz", "angers", "nantes", "reims", "brest",
             "toulouse", "paris fc", "saint etienne", "granada", "levante", "espanyol",
             "real oviedo", "castellon", "elche", "leganes", "cultural leonesa",
             "lugano", "servette", "lorient", "lecce", "parma", "cagliari",
             "valladolid", "almere", "nec nijmegen", "rkc waalwijk", "pec zwolle",
             "sparta rotterdam", "go ahead eagles", "twente", "fc twente", "utrecht",
             "fc utrecht", "az alkmaar", "heracles almelo", "volendam", "telstar",
             "dender", "fcv dender", "gent", "kv mechelen", "cercle brugge",
             "standard liege", "westerlo", "charleroi", "oh leuven", "stade nyonnaise"],
    _DEV: ["inter miami", "lafc", "columbus crew", "new york city fc", "nycfc",
           "seattle sounders", "philadelphia union", "fc cincinnati", "charlotte fc",
           "new england revolution", "chicago fire", "orlando city",
           "vancouver whitecaps", "minnesota united", "toronto fc", "portland timbers",
           "san diego fc", "colorado rapids", "real salt lake", "fc dallas",
           "atlanta united", "miami fc", "el paso locomotive",
           "colorado springs switchbacks", "flamengo", "palmeiras", "botafogo",
           "internacional", "sao paulo", "gremio", "corinthians", "fluminense",
           "red bull bragantino", "athletico paranaense", "vasco da gama",
           "atletico mineiro", "santos", "river plate", "boca juniors", "lanus",
           "talleres", "san lorenzo", "cerro porteno", "olimpia", "independiente",
           "independiente rivadavia", "huracan", "ldu quito", "independiente del valle",
           "pachuca", "tigres uani", "tigres", "tigres uanl", "america",
           "club america", "cruz azul", "pumas", "pumas unam", "chivas", "toluca",
           "monterrey", "leon", "juarez", "mazatlan", "tijuana", "club tijuana",
           "saprissa", "al hilal", "al nassr", "al ahli", "al ittihad", "al qadsiah",
           "al ettifaq", "al duhail", "al sadd", "al rayyan", "al gharafa",
           "al ain", "al wakrah", "al shabab", "neom", "zenit st petersburg",
           "krasnodar", "spartak moscow", "dinamo moscow", "dynamo moscow",
           "lokomotiv moscow", "rostov", "akron tolyatti", "pari nizhny novgorod"],
}

CLUB_SCORE = {}
for score, names in _RAW.items():
    for n in names:
        CLUB_SCORE[_norm(n)] = score

# small secondary leagues / federations whose clubs default lower
_LOW_KEYWORDS = [
    "al ", "esteghlal", "persepolis", "sepahan", "tractor", "foolad", "malavan",
    "pakhtakor", "neftchi", "nasaf", "agmk", "navbahor", "buxoro", "surkhon",
    "sogdiana", "khorazm", "dinamo samarqand", "mamelodi", "orlando pirates",
    "kaizer chiefs", "polokwane", "sundowns", "zamalek", "ahly", "pyramids",
    "el gouna", "zed", "najma", "wehdat", "faisaly", "hussein", "ramtha",
    "quwa", "karma", "sailiaya", "zawraa", "shorta", "talaba", "duhok",
    "accra hearts", "violette", "tatran",
]


def club_score(club: str) -> float:
    n = _norm(club)
    if n in CLUB_SCORE:
        return CLUB_SCORE[n]
    # keyword fallbacks for the long tail of minor-league clubs
    for kw in _LOW_KEYWORDS:
        if n.startswith(kw) or kw in n:
            return _MINOR
    return _MINOR  # conservative default for anything unrecognised


if __name__ == "__main__":
    for c in ["Real Madrid", "Bayern Munich", "Mamelodi Sundowns", "Al Nassr",
              "Inter Miami", "Slavia Prague", "Pumas", "Persepolis", "Tottenham"]:
        print(f"{c:<22s} {club_score(c):.0f}")
