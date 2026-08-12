"""The 25 natures' stat effects - a fixed, unchanging game-mechanic table (like
chart.py's type chart), not something ingested from any data source.

Each non-neutral nature boosts one stat by 10% and lowers a different one by 10%.
HP is never affected by nature. This applies the modifier directly to the base
stat for a quick, illustrative comparison - the real in-game formula applies it to
the fully-calculated stat at a given level (which also factors in IVs/EVs, both
out of scope for this project), so treat this as directionally accurate, not a
literal in-game stat calculator.
"""

from app.models.teams import Nature

NATURE_EFFECTS: dict[Nature, tuple[str | None, str | None]] = {
    Nature.hardy: (None, None),
    Nature.lonely: ("attack", "defense"),
    Nature.brave: ("attack", "speed"),
    Nature.adamant: ("attack", "special_attack"),
    Nature.naughty: ("attack", "special_defense"),
    Nature.bold: ("defense", "attack"),
    Nature.docile: (None, None),
    Nature.relaxed: ("defense", "speed"),
    Nature.impish: ("defense", "special_attack"),
    Nature.lax: ("defense", "special_defense"),
    Nature.timid: ("speed", "attack"),
    Nature.hasty: ("speed", "defense"),
    Nature.serious: (None, None),
    Nature.jolly: ("speed", "special_attack"),
    Nature.naive: ("speed", "special_defense"),
    Nature.modest: ("special_attack", "attack"),
    Nature.mild: ("special_attack", "defense"),
    Nature.quiet: ("special_attack", "speed"),
    Nature.bashful: (None, None),
    Nature.rash: ("special_attack", "special_defense"),
    Nature.calm: ("special_defense", "attack"),
    Nature.gentle: ("special_defense", "defense"),
    Nature.sassy: ("special_defense", "speed"),
    Nature.careful: ("special_defense", "special_attack"),
    Nature.quirky: (None, None),
}


def effective_stat(base_stat: int, stat_name: str, nature: Nature | None) -> int:
    """Apply nature's +10%/-10% modifier to a base stat, using the standard
    in-game rounding (floor)."""
    if nature is None:
        return base_stat
    boosted, lowered = NATURE_EFFECTS[nature]
    if stat_name == boosted:
        return int(base_stat * 1.1)
    if stat_name == lowered:
        return int(base_stat * 0.9)
    return base_stat
