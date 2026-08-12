from app.coverage.rating import TeamRating, _coverage_score, _diversity_score, rate_team


def test_coverage_score_penalizes_shared_weakness_more_than_gaps():
    # team = [("fire","flying"), ("fire",), ("grass",)] -> exactly 1 shared
    # weakness ("rock", verified against test_defense.py's known scenario).
    # move_types=["water"] -> exactly 15 offensive gaps (verified: water covers
    # only fire/ground/rock, leaving the other 15 types uncovered).
    score, notes = _coverage_score([("fire", "flying"), ("fire",), ("grass",)], ["water"])
    assert score == 100 - 1 * 15 - 15 * 3  # == 40
    assert any("rock" in n for n in notes)
    assert any("gap" in n.lower() or "answer" in n.lower() for n in notes)


def test_coverage_score_clamps_at_zero_not_negative():
    # ice/flying shares 4 real weaknesses (steel, electric, fire, rock - verified),
    # plus 18 gaps from having no moves: 100 - 4*15 - 18*3 = -14 -> clamps to 0
    team = [("ice", "flying")] * 6
    score, _ = _coverage_score(team, [])
    assert score == 0


def test_coverage_score_perfect_team_has_no_notes():
    # single-type team with no shared weakness and moves covering every type
    all_types = [
        "normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison",
        "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark",
        "steel", "fairy",
    ]
    score, notes = _coverage_score([("normal",)], all_types)
    assert notes == []
    assert score == 100


def test_diversity_score_fully_diverse_team_scores_100():
    score, notes = _diversity_score(["Wall", "Tank", "Sweeper", "Wallbreaker"])
    assert score == 100
    assert notes == []


def test_diversity_score_penalizes_redundancy():
    # 3+ members sharing an archetype triggers the redundancy penalty
    score, notes = _diversity_score(["Tank", "Tank", "Tank", "Wall"])
    distinct_ratio_score = round(2 / 4 * 100)  # 2 distinct labels / 4 members
    assert score == distinct_ratio_score - 20
    assert any("Tank" in n for n in notes)


def test_diversity_score_fully_redundant_team_clamps_at_zero():
    score, notes = _diversity_score(["Tank"] * 6)
    assert score == 0
    assert any("Tank" in n for n in notes)


def test_diversity_score_empty_team():
    score, notes = _diversity_score([])
    assert score == 0
    assert notes == ["No members yet"]


def test_rate_team_combines_both_scores_50_50():
    rating = rate_team(
        team_types=[("fire", "flying"), ("fire",), ("grass",)],
        team_move_types=["water"],
        archetypes=["Mixed Sweeper", "Physical Attacker", "Tank"],
    )
    assert isinstance(rating, TeamRating)
    coverage, _ = _coverage_score([("fire", "flying"), ("fire",), ("grass",)], ["water"])
    diversity, _ = _diversity_score(["Mixed Sweeper", "Physical Attacker", "Tank"])
    assert rating.coverage_score == coverage
    assert rating.diversity_score == diversity
    assert rating.overall_score == round(coverage * 0.5 + diversity * 0.5)
    assert rating.archetype_counts == {"Mixed Sweeper": 1, "Physical Attacker": 1, "Tank": 1}
