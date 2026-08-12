"""The Gen 6+ (current) 18-type effectiveness chart.

Only non-neutral (attacker, defender) pairs are listed; anything absent
defaults to 1.0 (neutral) in `effectiveness()`.
"""

TYPES = frozenset(
    {
        "normal", "fire", "water", "electric", "grass", "ice", "fighting", "poison",
        "ground", "flying", "psychic", "bug", "rock", "ghost", "dragon", "dark",
        "steel", "fairy",
    }
)

TYPE_CHART: dict[tuple[str, str], float] = {
    # normal
    ("normal", "rock"): 0.5, ("normal", "steel"): 0.5, ("normal", "ghost"): 0.0,
    # fire
    ("fire", "grass"): 2.0, ("fire", "ice"): 2.0, ("fire", "bug"): 2.0, ("fire", "steel"): 2.0,
    ("fire", "fire"): 0.5, ("fire", "water"): 0.5, ("fire", "rock"): 0.5, ("fire", "dragon"): 0.5,
    # water
    ("water", "fire"): 2.0, ("water", "ground"): 2.0, ("water", "rock"): 2.0,
    ("water", "water"): 0.5, ("water", "grass"): 0.5, ("water", "dragon"): 0.5,
    # electric
    ("electric", "water"): 2.0, ("electric", "flying"): 2.0,
    ("electric", "electric"): 0.5, ("electric", "grass"): 0.5, ("electric", "dragon"): 0.5,
    ("electric", "ground"): 0.0,
    # grass
    ("grass", "water"): 2.0, ("grass", "ground"): 2.0, ("grass", "rock"): 2.0,
    ("grass", "fire"): 0.5, ("grass", "grass"): 0.5, ("grass", "poison"): 0.5,
    ("grass", "flying"): 0.5, ("grass", "bug"): 0.5, ("grass", "dragon"): 0.5, ("grass", "steel"): 0.5,
    # ice
    ("ice", "grass"): 2.0, ("ice", "ground"): 2.0, ("ice", "flying"): 2.0, ("ice", "dragon"): 2.0,
    ("ice", "fire"): 0.5, ("ice", "water"): 0.5, ("ice", "ice"): 0.5, ("ice", "steel"): 0.5,
    # fighting
    ("fighting", "normal"): 2.0, ("fighting", "ice"): 2.0, ("fighting", "rock"): 2.0,
    ("fighting", "dark"): 2.0, ("fighting", "steel"): 2.0,
    ("fighting", "poison"): 0.5, ("fighting", "flying"): 0.5, ("fighting", "psychic"): 0.5,
    ("fighting", "bug"): 0.5, ("fighting", "fairy"): 0.5, ("fighting", "ghost"): 0.0,
    # poison
    ("poison", "grass"): 2.0, ("poison", "fairy"): 2.0,
    ("poison", "poison"): 0.5, ("poison", "ground"): 0.5, ("poison", "rock"): 0.5, ("poison", "ghost"): 0.5,
    ("poison", "steel"): 0.0,
    # ground
    ("ground", "fire"): 2.0, ("ground", "electric"): 2.0, ("ground", "poison"): 2.0,
    ("ground", "rock"): 2.0, ("ground", "steel"): 2.0,
    ("ground", "grass"): 0.5, ("ground", "bug"): 0.5, ("ground", "flying"): 0.0,
    # flying
    ("flying", "grass"): 2.0, ("flying", "fighting"): 2.0, ("flying", "bug"): 2.0,
    ("flying", "electric"): 0.5, ("flying", "rock"): 0.5, ("flying", "steel"): 0.5,
    # psychic
    ("psychic", "fighting"): 2.0, ("psychic", "poison"): 2.0,
    ("psychic", "psychic"): 0.5, ("psychic", "steel"): 0.5, ("psychic", "dark"): 0.0,
    # bug
    ("bug", "grass"): 2.0, ("bug", "psychic"): 2.0, ("bug", "dark"): 2.0,
    ("bug", "fire"): 0.5, ("bug", "fighting"): 0.5, ("bug", "poison"): 0.5, ("bug", "flying"): 0.5,
    ("bug", "ghost"): 0.5, ("bug", "steel"): 0.5, ("bug", "fairy"): 0.5,
    # rock
    ("rock", "fire"): 2.0, ("rock", "ice"): 2.0, ("rock", "flying"): 2.0, ("rock", "bug"): 2.0,
    ("rock", "fighting"): 0.5, ("rock", "ground"): 0.5, ("rock", "steel"): 0.5,
    # ghost
    ("ghost", "ghost"): 2.0, ("ghost", "psychic"): 2.0,
    ("ghost", "dark"): 0.5, ("ghost", "normal"): 0.0,
    # dragon
    ("dragon", "dragon"): 2.0, ("dragon", "steel"): 0.5, ("dragon", "fairy"): 0.0,
    # dark
    ("dark", "ghost"): 2.0, ("dark", "psychic"): 2.0,
    ("dark", "fighting"): 0.5, ("dark", "dark"): 0.5, ("dark", "fairy"): 0.5,
    # steel
    ("steel", "ice"): 2.0, ("steel", "rock"): 2.0, ("steel", "fairy"): 2.0,
    ("steel", "fire"): 0.5, ("steel", "water"): 0.5, ("steel", "electric"): 0.5, ("steel", "steel"): 0.5,
    # fairy
    ("fairy", "fighting"): 2.0, ("fairy", "dragon"): 2.0, ("fairy", "dark"): 2.0,
    ("fairy", "fire"): 0.5, ("fairy", "poison"): 0.5, ("fairy", "steel"): 0.5,
}


def effectiveness(attacking_type: str, defending_type: str) -> float:
    """Multiplier a single defending type takes from a single attacking type."""
    return TYPE_CHART.get((attacking_type, defending_type), 1.0)
