from collections.abc import Iterable

from app.coverage.chart import TYPES, effectiveness


def defensive_multipliers(types: tuple[str, ...]) -> dict[str, float]:
    """Damage multiplier this typing takes from each of the 18 attacking types.

    Dual types multiply: e.g. fire/flying takes rock at 2.0 * 2.0 = 4.0.
    """
    return {
        attacking_type: _product(effectiveness(attacking_type, t) for t in types)
        for attacking_type in TYPES
    }


def _product(values: Iterable[float]) -> float:
    result = 1.0
    for v in values:
        result *= v
    return result


def team_defensive_profile(team: list[tuple[str, ...]]) -> dict[str, list[float]]:
    """For each attacking type, the list of multipliers each team member takes (team order preserved)."""
    per_member = [defensive_multipliers(types) for types in team]
    return {
        attacking_type: [member[attacking_type] for member in per_member]
        for attacking_type in TYPES
    }


def shared_weaknesses(team: list[tuple[str, ...]], min_weak_members: int = 2) -> dict[str, int]:
    """Attacking types that threaten multiple team members with no one able to wall them.

    A single Pokemon being weak to a type is normal - every typing is weak to
    something. This flags the more dangerous case: >= min_weak_members take
    2x+ damage from the same attacking type, and nothing on the team resists
    or is immune to it, so the team has no answer at all.
    """
    profile = team_defensive_profile(team)
    gaps = {}
    for attacking_type, multipliers in profile.items():
        weak_count = sum(1 for m in multipliers if m >= 2.0)
        has_answer = any(m <= 0.5 for m in multipliers)
        if weak_count >= min_weak_members and not has_answer:
            gaps[attacking_type] = weak_count
    return gaps
