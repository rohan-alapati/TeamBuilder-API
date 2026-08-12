"""Combines archetype diversity (from k-means clustering, see
app/ml/fit_archetypes.py) with type coverage (defense.py/offense.py) into one team
rating. Pure functions, same shape as the rest of this package - no DB access,
unit-tested with literals. ML produced the archetype labels; everything from here
on is plain, explainable rules on top of them.
"""

from dataclasses import dataclass

from app.coverage.defense import shared_weaknesses
from app.coverage.offense import offensive_gaps

# A shared weakness costs more than an offensive gap: defense.py's criteria for
# "shared weakness" are already strict (>=2 members, nothing resists), so each one
# represents a real, serious hole. Offensive gaps are numerous (18 possible types)
# and having a few is normal even for a strong team.
SHARED_WEAKNESS_PENALTY = 15
OFFENSIVE_GAP_PENALTY = 3

# 3+ members sharing one archetype counts as over-invested in a single role, with
# nothing distinct to fall back on if that role gets outplayed.
REDUNDANCY_THRESHOLD = 3
REDUNDANCY_PENALTY = 20


@dataclass(frozen=True)
class TeamRating:
    overall_score: int
    coverage_score: int
    diversity_score: int
    archetype_counts: dict[str, int]
    notes: list[str]


def _coverage_score(team_types: list[tuple[str, ...]], team_move_types: list[str]) -> tuple[int, list[str]]:
    weaknesses = shared_weaknesses(team_types)
    gaps = offensive_gaps(team_move_types)

    score = 100 - len(weaknesses) * SHARED_WEAKNESS_PENALTY - len(gaps) * OFFENSIVE_GAP_PENALTY

    notes = []
    if weaknesses:
        notes.append(f"Shared defensive weaknesses: {', '.join(sorted(weaknesses))}")
    if gaps:
        notes.append(f"No offensive answer to: {', '.join(gaps)}")

    return max(0, min(100, score)), notes


def _diversity_score(archetypes: list[str]) -> tuple[int, list[str]]:
    if not archetypes:
        return 0, ["No members yet"]

    counts: dict[str, int] = {}
    for label in archetypes:
        counts[label] = counts.get(label, 0) + 1

    # Diversity relative to team size, not a fixed team-of-6 assumption - a 3-member
    # team with 3 distinct archetypes is just as "diverse" as a full 6-member team
    # with 6 distinct ones.
    distinct_ratio = len(counts) / len(archetypes)
    score = round(distinct_ratio * 100)

    notes = []
    for label, count in counts.items():
        if count >= REDUNDANCY_THRESHOLD:
            score -= REDUNDANCY_PENALTY
            notes.append(f"{count} members are {label} - little role variety")

    return max(0, min(100, score)), notes


def rate_team(
    team_types: list[tuple[str, ...]], team_move_types: list[str], archetypes: list[str]
) -> TeamRating:
    coverage_score, coverage_notes = _coverage_score(team_types, team_move_types)
    diversity_score, diversity_notes = _diversity_score(archetypes)
    overall = round(coverage_score * 0.5 + diversity_score * 0.5)

    counts: dict[str, int] = {}
    for label in archetypes:
        counts[label] = counts.get(label, 0) + 1

    return TeamRating(
        overall_score=overall,
        coverage_score=coverage_score,
        diversity_score=diversity_score,
        archetype_counts=counts,
        notes=coverage_notes + diversity_notes,
    )
