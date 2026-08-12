from app.coverage.chart import TYPES, effectiveness


def offensive_coverage(move_types: list[str]) -> dict[str, float]:
    """For each defending type, the best multiplier any of the team's move types achieves."""
    return {
        defending_type: max((effectiveness(mt, defending_type) for mt in move_types), default=1.0)
        for defending_type in TYPES
    }


def offensive_gaps(move_types: list[str]) -> list[str]:
    """Defending types the team has no super-effective move against."""
    coverage = offensive_coverage(move_types)
    return sorted(t for t, multiplier in coverage.items() if multiplier <= 1.0)
