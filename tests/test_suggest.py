from app.coverage.suggest import (
    Candidate,
    MoveOption,
    autofill_moves,
    rank_defensive_candidates,
    rank_offensive_candidates,
)

# A team weak to rock, electric, and water (the real Charizard/Moltres/Talonflame
# gap set from the milestone 3 checkpoint) - suggesting answers for the "rock" gap.
EXCADRILL = Candidate(id=530, name="excadrill", types=("ground", "steel"), move_types=frozenset())
MACHAMP = Candidate(id=68, name="machamp", types=("fighting",), move_types=frozenset())
PIKACHU = Candidate(id=25, name="pikachu", types=("electric",), move_types=frozenset())


def test_only_candidates_that_resist_the_gap_are_suggested():
    suggestions = rank_defensive_candidates("rock", ["electric", "water"], [EXCADRILL, MACHAMP, PIKACHU])
    names = [s.candidate.name for s in suggestions]
    assert "pikachu" not in names  # pure electric is neutral to rock, not a fit
    assert "machamp" in names
    assert "excadrill" in names


def test_better_resistance_ranks_first():
    # excadrill: ground resists rock (0.5x) AND steel resists rock (0.5x) -> 0.25x combined
    # machamp: fighting resists rock (0.5x), single type -> 0.5x
    # excadrill is the strictly better rock answer and must rank first.
    suggestions = rank_defensive_candidates("rock", ["electric", "water"], [MACHAMP, EXCADRILL])
    assert suggestions[0].candidate.name == "excadrill"
    assert suggestions[0].multiplier == 0.25
    assert suggestions[1].candidate.name == "machamp"
    assert suggestions[1].multiplier == 0.5


def test_bonus_credits_covering_other_gaps_too():
    # excadrill also resists electric (ground is immune x steel resists = 0x) -> bonus 1.
    # excadrill does NOT resist water (ground is weak to water x steel resists = neutral).
    # machamp (pure fighting) is neutral to both electric and water -> bonus 0.
    suggestions = rank_defensive_candidates("rock", ["electric", "water"], [EXCADRILL, MACHAMP])
    by_name = {s.candidate.name: s for s in suggestions}
    assert by_name["excadrill"].bonus_gaps_covered == 1
    assert by_name["machamp"].bonus_gaps_covered == 0


def test_pikachu_is_excluded_it_does_not_resist_rock():
    suggestions = rank_defensive_candidates("rock", [], [PIKACHU])
    assert suggestions == []


# Offensive: team can't hit "steel" or "ghost" super-effectively. Ranking candidates
# for the "steel" gap.
GROUND_DARK_MON = Candidate(id=1, name="ground-dark-mon", types=(), move_types=frozenset({"ground", "dark"}))
FIRE_MON = Candidate(id=2, name="fire-mon", types=(), move_types=frozenset({"fire", "normal"}))
WATER_MON = Candidate(id=3, name="water-mon", types=(), move_types=frozenset({"water"}))


def test_offensive_candidates_must_have_a_super_effective_move():
    suggestions = rank_offensive_candidates("steel", ["ghost"], [GROUND_DARK_MON, FIRE_MON, WATER_MON])
    names = [s.candidate.name for s in suggestions]
    assert "water-mon" not in names  # water is neutral against steel, not super effective
    assert "ground-dark-mon" in names
    assert "fire-mon" in names


def test_offensive_bonus_prefers_candidate_that_also_covers_other_gap():
    # ground-dark-mon's dark move is also SE against ghost -> bonus 1
    # fire-mon has nothing super-effective against ghost -> bonus 0
    suggestions = rank_offensive_candidates("steel", ["ghost"], [FIRE_MON, GROUND_DARK_MON])
    assert suggestions[0].candidate.name == "ground-dark-mon"
    assert suggestions[0].bonus_gaps_covered == 1
    assert suggestions[1].candidate.name == "fire-mon"
    assert suggestions[1].bonus_gaps_covered == 0


# Autofill: team is weak to water, ground, and dragon. Grass covers water+ground in
# one move; ice covers ground+dragon in one move; normal covers nothing.
ENERGY_BALL = MoveOption(id=1, name="energy-ball", type="grass")
ICE_BEAM = MoveOption(id=2, name="ice-beam", type="ice")
TACKLE = MoveOption(id=3, name="tackle", type="normal")


def test_autofill_prefers_the_move_that_covers_the_most_gaps_first():
    # energy-ball and ice-beam both cover exactly 2 of the 3 gaps - energy-ball
    # comes first in the pool, so ties break by pool order.
    picks = autofill_moves(["water", "ground", "dragon"], [ENERGY_BALL, ICE_BEAM, TACKLE], num_slots=4)
    assert picks[0] == ENERGY_BALL  # covers water + ground in one slot
    assert picks[1] == ICE_BEAM  # covers the remaining "dragon" gap


def test_autofill_covers_three_gaps_in_two_moves_via_overlap():
    picks = autofill_moves(["water", "ground", "dragon"], [ENERGY_BALL, ICE_BEAM, TACKLE], num_slots=4)
    assert len(picks) == 2  # 3 gaps closed using only 2 of the 4 available slots


def test_autofill_never_picks_a_move_that_covers_nothing():
    picks = autofill_moves(["water", "ground", "dragon"], [ENERGY_BALL, ICE_BEAM, TACKLE], num_slots=4)
    assert TACKLE not in picks


def test_autofill_stops_once_no_remaining_move_helps():
    # only water/ground are gaps here - energy-ball closes both immediately,
    # leaving nothing for ice-beam or tackle to contribute.
    picks = autofill_moves(["water", "ground"], [ENERGY_BALL, ICE_BEAM, TACKLE], num_slots=4)
    assert picks == [ENERGY_BALL]


def test_autofill_respects_num_slots_even_with_gaps_remaining():
    picks = autofill_moves(["water", "ground", "dragon"], [ENERGY_BALL, ICE_BEAM, TACKLE], num_slots=1)
    assert picks == [ENERGY_BALL]


def test_autofill_with_no_gaps_picks_nothing():
    picks = autofill_moves([], [ENERGY_BALL, ICE_BEAM, TACKLE], num_slots=4)
    assert picks == []
