from app.coverage.defense import defensive_multipliers, shared_weaknesses, team_defensive_profile


def test_charizard_quad_weak_to_rock():
    # fire/flying: rock is 2x vs fire AND 2x vs flying -> 4x combined
    result = defensive_multipliers(("fire", "flying"))
    assert result["rock"] == 4.0


def test_gengar_immune_to_normal_and_fighting():
    # ghost/poison: ghost is immune to normal & fighting regardless of the second type
    result = defensive_multipliers(("ghost", "poison"))
    assert result["normal"] == 0.0
    assert result["fighting"] == 0.0


def test_gengar_weak_to_ground_only_2x():
    # ground is neutral vs ghost but 2x vs poison -> 2x combined, not 4x
    result = defensive_multipliers(("ghost", "poison"))
    assert result["ground"] == 2.0


def test_single_type_pokemon():
    result = defensive_multipliers(("water",))
    assert result["electric"] == 2.0
    assert result["fire"] == 0.5
    assert result["water"] == 0.5


def test_excadrill_immune_to_electric_via_ground_typing():
    # steel/ground: steel resists electric (0.5x), ground is immune to electric (0x)
    # -> combined 0.5 * 0 = 0x, immunity wins out over the resistance
    result = defensive_multipliers(("steel", "ground"))
    assert result["electric"] == 0.0


def test_shared_weakness_flagged_when_nothing_resists_it():
    # fire/flying (4x rock) and fire (2x rock): both weak, and grass is neutral
    # to rock -> nobody on the team resists rock, so it's a real team gap
    team = [("fire", "flying"), ("fire",), ("grass",)]
    gaps = shared_weaknesses(team)
    assert gaps["rock"] == 2


def test_shared_weakness_not_flagged_when_team_has_an_answer():
    # same two rock-weak members, but steel resists rock -> team has an answer,
    # so this should NOT be reported as an unaddressed gap
    team = [("fire", "flying"), ("fire",), ("steel",)]
    gaps = shared_weaknesses(team)
    assert "rock" not in gaps


def test_single_weak_member_is_not_a_shared_weakness():
    # only one member weak to rock -> below the min_weak_members threshold
    team = [("fire", "flying"), ("grass",), ("water",)]
    gaps = shared_weaknesses(team)
    assert "rock" not in gaps
