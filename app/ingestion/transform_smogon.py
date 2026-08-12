"""Transform pkmn/smogon Gen 9 set data (species -> tier -> set name -> set data)
into smogon_sets/smogon_set_moves rows.

Smogon uses Title Case display names ("Great Tusk", "Iron Head"); our DB uses
PokeAPI's lowercase-hyphenated slugs ("great-tusk", "iron-head"). normalize_name()
does a best-effort conversion; anything that doesn't resolve to a real row is
logged and skipped rather than crashing the whole ingestion run.
"""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingestion.transform import upsert
from app.models import Move, Pokemon, PokemonMove, SmogonSet, SmogonSetMove


def normalize_name(display_name: str) -> str:
    slug = display_name.lower().replace("'", "").replace(".", "").replace(":", "")
    return re.sub(r"[^a-z0-9]+", "-", slug).strip("-")


def resolve_move_slot(candidates: list[str], move_id_by_name: dict[str, int], learnset: set[int]) -> int | None:
    """Pick the first candidate that's both a real move and in this Pokemon's
    learnset. `candidates` is a slash-option list, or a single-item list for a
    plain move slot. Returns None if nothing qualifies - the slot is dropped
    rather than forcing a bad pick."""
    for name in candidates:
        move_id = move_id_by_name.get(normalize_name(name))
        if move_id is not None and move_id in learnset:
            return move_id
    return None


def resolve_pokemon_id(normalized_name: str, pokemon_id_by_name: dict[str, int]) -> int | None:
    """Exact match first; otherwise fall back to a `{name}-*` prefix match.

    Many multi-forme species (Landorus, Shaymin, Urshifu, ...) have their default
    form stored under a suffixed slug (landorus-incarnate, shaymin-land,
    urshifu-single-strike) even though Smogon's plain species name has no suffix.
    Since our `pokemon` table only ever contains ONE row per species (default
    forms only - see milestone 2), a prefix match can't be ambiguous the way it
    would be against the full PokeAPI dataset with every form present.
    """
    if normalized_name in pokemon_id_by_name:
        return pokemon_id_by_name[normalized_name]
    prefix = f"{normalized_name}-"
    for name, pokemon_id in pokemon_id_by_name.items():
        if name.startswith(prefix):
            return pokemon_id
    return None


def load_smogon_sets(session: Session, raw_data: dict) -> None:
    move_id_by_name: dict[str, int] = dict(session.execute(select(Move.name, Move.id)).all())
    pokemon_id_by_name: dict[str, int] = dict(session.execute(select(Pokemon.name, Pokemon.id)).all())

    learnset_by_pokemon: dict[int, set[int]] = {}
    for pokemon_id, move_id in session.execute(select(PokemonMove.pokemon_id, PokemonMove.move_id)).all():
        learnset_by_pokemon.setdefault(pokemon_id, set()).add(move_id)

    set_rows = []
    resolved_moves_by_key: dict[tuple[int, str, str], list[int]] = {}
    unmatched_species: set[str] = set()

    for species_display_name, tiers in raw_data.items():
        pokemon_id = resolve_pokemon_id(normalize_name(species_display_name), pokemon_id_by_name)
        if pokemon_id is None:
            unmatched_species.add(species_display_name)
            continue
        learnset = learnset_by_pokemon.get(pokemon_id, set())

        for tier, sets in tiers.items():
            for set_name, set_data in sets.items():
                ability_raw = set_data.get("ability")
                if isinstance(ability_raw, list):
                    ability = ability_raw[0] if ability_raw else None
                elif isinstance(ability_raw, str):
                    ability = ability_raw
                else:
                    ability = None

                nature_raw = set_data.get("nature")
                if isinstance(nature_raw, list):
                    nature_raw = nature_raw[0] if nature_raw else None
                # Nature is a small fixed enum (unlike ability/species/move names,
                # which need normalize_name's hyphenation) - a plain lowercase is
                # enough to match e.g. "Adamant" -> Nature.adamant.
                nature = nature_raw.lower() if isinstance(nature_raw, str) else None

                item_raw = set_data.get("item")
                if isinstance(item_raw, list):
                    item = item_raw[0] if item_raw else None
                elif isinstance(item_raw, str):
                    item = item_raw
                else:
                    item = None

                resolved_moves = []
                for slot_data in set_data.get("moves", []):
                    candidates = slot_data if isinstance(slot_data, list) else [slot_data]
                    move_id = resolve_move_slot(candidates, move_id_by_name, learnset)
                    if move_id is not None:
                        resolved_moves.append(move_id)

                key = (pokemon_id, tier, set_name)
                set_rows.append(
                    {
                        "pokemon_id": pokemon_id,
                        "tier": tier,
                        "set_name": set_name,
                        "ability": ability,
                        "nature": nature,
                        "item": item,
                    }
                )
                resolved_moves_by_key[key] = resolved_moves

    if unmatched_species:
        sample = ", ".join(sorted(unmatched_species)[:10])
        print(f"Skipped {len(unmatched_species)} unmatched species (e.g. {sample})")

    upsert(session, SmogonSet, set_rows, ["pokemon_id", "tier", "set_name"])

    # smogon_sets.id is a local auto-generated PK (unlike pokemon/moves ids, which
    # reuse PokeAPI's external ids) - we can't know a set's id until after the
    # upsert commits, so look it up back by its natural key before building moves.
    set_id_by_key: dict[tuple[int, str, str], int] = {
        (pokemon_id, tier, set_name): set_id
        for set_id, pokemon_id, tier, set_name in session.execute(
            select(SmogonSet.id, SmogonSet.pokemon_id, SmogonSet.tier, SmogonSet.set_name)
        ).all()
    }

    move_rows = []
    for key, move_ids in resolved_moves_by_key.items():
        set_id = set_id_by_key[key]
        for slot, move_id in enumerate(move_ids, start=1):
            move_rows.append({"smogon_set_id": set_id, "slot": slot, "move_id": move_id})

    upsert(session, SmogonSetMove, move_rows, ["smogon_set_id", "slot"])
