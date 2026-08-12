from dataclasses import dataclass

from app.coverage.chart import effectiveness
from app.coverage.defense import defensive_multipliers


@dataclass(frozen=True)
class Candidate:
    id: int
    name: str
    types: tuple[str, ...]
    move_types: frozenset[str]  # types of this Pokemon's learnable non-status moves


@dataclass(frozen=True)
class DefensiveSuggestion:
    candidate: Candidate
    multiplier: float  # damage taken from gap_type: 0.0 (immune) is best, then 0.25, 0.5
    bonus_gaps_covered: int  # how many of the team's OTHER current gaps this also resists/is-immune-to


@dataclass(frozen=True)
class OffensiveSuggestion:
    candidate: Candidate
    bonus_gaps_covered: int  # how many of the team's OTHER current gaps this can also hit super-effectively


def rank_defensive_candidates(
    gap_type: str, other_gaps: list[str], candidates: list[Candidate]
) -> list[DefensiveSuggestion]:
    """Candidates that resist/are-immune to gap_type, best answer first.

    Ties broken by how many of the team's other current weaknesses the same
    candidate would also help with - a Pokemon patching multiple gaps at once
    is worth more than a narrow specialist, since a team only has so many slots.
    """
    suggestions = []
    for candidate in candidates:
        multipliers = defensive_multipliers(candidate.types)
        if multipliers[gap_type] > 0.5:
            continue
        bonus = sum(
            1 for other in other_gaps if other != gap_type and multipliers[other] <= 0.5
        )
        suggestions.append(DefensiveSuggestion(candidate, multipliers[gap_type], bonus))

    suggestions.sort(key=lambda s: (s.multiplier, -s.bonus_gaps_covered))
    return suggestions


def rank_offensive_candidates(
    gap_type: str, other_gaps: list[str], candidates: list[Candidate]
) -> list[OffensiveSuggestion]:
    """Candidates that can learn a real damaging move super-effective against gap_type.

    Every qualifying move hits exactly 2.0x against a single defending type (there's
    no equivalent of a dual-type defender's 4x here), so "qualifies at all" doesn't
    rank candidates by itself - the tiebreaker is the same holistic bonus used on the
    defensive side.
    """
    suggestions = []
    for candidate in candidates:
        if not any(effectiveness(mt, gap_type) >= 2.0 for mt in candidate.move_types):
            continue
        bonus = sum(
            1
            for other in other_gaps
            if other != gap_type
            and any(effectiveness(mt, other) >= 2.0 for mt in candidate.move_types)
        )
        suggestions.append(OffensiveSuggestion(candidate, bonus))

    suggestions.sort(key=lambda s: -s.bonus_gaps_covered)
    return suggestions


@dataclass(frozen=True)
class MoveOption:
    id: int
    name: str
    type: str


def autofill_moves(gaps: list[str], available_moves: list[MoveOption], num_slots: int) -> list[MoveOption]:
    """Greedily pick up to num_slots moves that together close as many gaps as possible.

    Each pick is whichever available move's type covers the most still-open gaps -
    a move that closes 2 gaps at once (its type is super-effective against both)
    beats two separate moves that close 1 each, since a team only has 4 move slots
    per Pokemon. Stops as soon as a slot can't close any remaining gap; it does not
    pad leftover slots with an unrelated "still fine" move, since "best" here means
    "closes a real gap this team has" specifically, not "generically strong."
    """
    remaining_gaps = set(gaps)
    pool = list(available_moves)
    picks: list[MoveOption] = []

    while len(picks) < num_slots and remaining_gaps and pool:
        best_move = max(
            pool, key=lambda mv: sum(1 for g in remaining_gaps if effectiveness(mv.type, g) >= 2.0)
        )
        covered = {g for g in remaining_gaps if effectiveness(best_move.type, g) >= 2.0}
        if not covered:
            break
        picks.append(best_move)
        remaining_gaps -= covered
        pool.remove(best_move)

    return picks
