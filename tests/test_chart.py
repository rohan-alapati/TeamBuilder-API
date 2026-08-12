from app.coverage.chart import effectiveness


def test_default_is_neutral():
    assert effectiveness("normal", "psychic") == 1.0


def test_water_super_effective_against_fire():
    assert effectiveness("water", "fire") == 2.0


def test_water_resisted_by_water():
    assert effectiveness("water", "water") == 0.5


def test_electric_no_effect_on_ground():
    assert effectiveness("electric", "ground") == 0.0


def test_ghost_immune_to_normal_and_fighting():
    assert effectiveness("normal", "ghost") == 0.0
    assert effectiveness("fighting", "ghost") == 0.0


def test_steel_no_longer_resists_ghost_or_dark():
    # Removed in Gen 6 when Fairy was introduced - a common source of stale info.
    assert effectiveness("ghost", "steel") == 1.0
    assert effectiveness("dark", "steel") == 1.0
