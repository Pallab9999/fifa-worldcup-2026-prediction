"""Structural invariants for the 2026 draw and knockout bracket."""

from config import GROUPS, R32, R16, QF, SF, FINAL, THIRD_PLACE_HOSTS, canon


def test_groups_have_48_unique_teams():
    assert len(GROUPS) == 12
    assert all(len(members) == 4 for members in GROUPS.values())
    teams = [t for members in GROUPS.values() for t in members]
    assert len(teams) == 48
    assert len(set(teams)) == 48


def test_round_of_32_has_16_matches():
    assert sorted(R32) == list(range(1, 17))


def test_third_place_hosts_reference_real_r32_matches():
    assert set(THIRD_PLACE_HOSTS).issubset(set(R32))


def test_knockout_rounds_consume_each_previous_round_once():
    assert {m for pair in R16.values() for m in pair} == set(R32)
    assert {m for pair in QF.values() for m in pair} == set(R16)
    assert {m for pair in SF.values() for m in pair} == set(QF)
    assert set(FINAL) == set(SF)


def test_name_normalisation():
    assert canon("Czechia") == "Czech Republic"
    assert canon("USA") == "United States"
    assert canon("Korea Republic") == "South Korea"
    # unmapped names pass through unchanged
    assert canon("Brazil") == "Brazil"
