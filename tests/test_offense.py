from app.coverage.offense import offensive_coverage, offensive_gaps


def test_water_move_covers_fire_ground_rock():
    coverage = offensive_coverage(["water"])
    assert coverage["fire"] == 2.0
    assert coverage["ground"] == 2.0
    assert coverage["rock"] == 2.0


def test_best_move_wins_when_multiple_moves_hit_same_type():
    # electric is only neutral vs ground's counterpart types here; ice covers ground at 2x
    coverage = offensive_coverage(["electric", "ice"])
    assert coverage["ground"] == 2.0  # from ice, since electric has no effect on ground
    assert coverage["water"] == 2.0  # from electric


def test_mono_normal_movepool_has_no_answer_for_rock_or_steel():
    # normal moves: rock and steel both resist normal, and nothing else in the
    # movepool helps -> both should show up as gaps
    gaps = offensive_gaps(["normal"])
    assert "rock" in gaps
    assert "steel" in gaps


def test_water_and_electric_together_cover_most_bulky_water_answers():
    gaps = offensive_gaps(["water", "electric"])
    # water/electric combo (classic "WaterElectric" coverage) still can't touch
    # dragon or grass, which resist/are-neutral to both
    assert "dragon" in gaps
    assert "grass" in gaps
    assert "fire" not in gaps  # water covers fire
