from app.coverage.natures import effective_stat
from app.models import Nature


def test_neutral_nature_has_no_effect():
    assert effective_stat(100, "attack", Nature.hardy) == 100


def test_no_nature_has_no_effect():
    assert effective_stat(100, "attack", None) == 100


def test_adamant_boosts_attack():
    assert effective_stat(100, "attack", Nature.adamant) == 110


def test_adamant_lowers_special_attack():
    assert effective_stat(100, "special_attack", Nature.adamant) == 90


def test_adamant_does_not_affect_unrelated_stats():
    assert effective_stat(100, "defense", Nature.adamant) == 100


def test_hp_is_never_affected_by_any_nature():
    # no nature's boosted/lowered stat is ever "hp" - real in-game rule
    for nature in Nature:
        assert effective_stat(80, "hp", nature) == 80


def test_uses_floor_rounding_like_the_real_games():
    # 91 * 1.1 = 100.1 -> floors to 100, not rounds to 100 (same result here,
    # but proves truncation not banker's rounding) - and 91 * 0.9 = 81.9 -> 81
    assert effective_stat(91, "speed", Nature.jolly) == 100
    assert effective_stat(91, "special_attack", Nature.jolly) == 81
