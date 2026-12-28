"""Tests for HCP name matching - the fix that stops duplicate doctors."""

from agent.hcp_matching import find_hcps_by_name, name_tokens, normalize_name


def test_normalize_name_strips_titles_and_punctuation():
    assert normalize_name("Dr. Priya  Sharma") == "priya sharma"
    assert normalize_name("PROF. Rajesh Mehta, MD") == "rajesh mehta"
    assert normalize_name("") == ""


def test_name_tokens():
    assert name_tokens("Dr. Priya Sharma") == ["priya", "sharma"]


def test_surname_only_finds_the_full_name(db, sample_hcps):
    """The original bug: 'Dr. Sharma' used to match nothing."""
    matches = find_hcps_by_name(db, "Dr. Sharma")
    names = {h.name for h in matches}
    assert names == {"Dr. Priya Sharma", "Dr. Anil Sharma"}


def test_exact_name_wins_over_partial(db, sample_hcps):
    """An exact name must not drag in the other Sharma."""
    matches = find_hcps_by_name(db, "Dr. Priya Sharma")
    assert [h.name for h in matches] == ["Dr. Priya Sharma"]


def test_match_ignores_title_and_case(db, sample_hcps):
    assert [h.name for h in find_hcps_by_name(db, "priya sharma")] == ["Dr. Priya Sharma"]
    assert [h.name for h in find_hcps_by_name(db, "PRIYA SHARMA")] == ["Dr. Priya Sharma"]


def test_partial_word_matches_by_substring(db, sample_hcps):
    assert [h.name for h in find_hcps_by_name(db, "Meht")] == ["Dr. Rajesh Mehta"]


def test_unknown_name_matches_nothing(db, sample_hcps):
    assert find_hcps_by_name(db, "Dr. Nobody Here") == []


def test_blank_and_title_only_queries_match_nothing(db, sample_hcps):
    assert find_hcps_by_name(db, "") == []
    assert find_hcps_by_name(db, "   ") == []
    assert find_hcps_by_name(db, "Dr.") == []


def test_empty_database_matches_nothing(db):
    assert find_hcps_by_name(db, "Dr. Sharma") == []
