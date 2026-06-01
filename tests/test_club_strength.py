"""Club-strength lookup: normalisation, known tiers, and fallback."""

from club_strength import club_score, _norm, _ELITE, _TOP, _MINOR


def test_normalisation_strips_accents_and_case():
    assert _norm("Atlético Madrid") == "atletico madrid"
    assert _norm("Real  Madrid") == "real madrid"


def test_known_clubs_get_expected_tiers():
    assert club_score("Real Madrid") == _ELITE
    assert club_score("Bayern Munich") == _ELITE
    assert club_score("Atlético Madrid") == _TOP


def test_unknown_club_falls_back_to_minor():
    assert club_score("Some Unknown Town FC") == _MINOR
