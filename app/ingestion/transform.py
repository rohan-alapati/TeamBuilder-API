import json
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.ingestion.client import RAW_DIR
from app.models import Ability, Move, Pokemon, PokemonAbility, PokemonMove, Type

STAT_FIELD_MAP = {
    "hp": "hp",
    "attack": "attack",
    "defense": "defense",
    "special-attack": "special_attack",
    "special-defense": "special_defense",
    "speed": "speed",
}


def id_from_url(url: str) -> int:
    return int(url.rstrip("/").rsplit("/", 1)[-1])


def resolve_learn(move_entry: dict) -> tuple[str | None, int | None]:
    """Collapse per-version-group learn data into one (method, level) pair.

    A move counts as learnable if ANY version group allows it. Level-up takes
    priority (using the lowest level seen across games); otherwise we fall
    back to whichever of egg/tutor/machine appears. Rare event-only methods
    (e.g. "stadium-surfing-pikachu") map to (None, None) rather than raising,
    since they're not modeled as a real learn method.
    """
    details = move_entry["version_group_details"]
    level_up_levels = [
        d["level_learned_at"] for d in details if d["move_learn_method"]["name"] == "level-up"
    ]
    if level_up_levels:
        best_level = min(level_up_levels)
        return "level-up", (best_level or None)

    for method in ("egg", "tutor", "machine"):
        if any(d["move_learn_method"]["name"] == method for d in details):
            return method, None

    return None, None


def upsert(session: Session, model: type, rows: list[dict], conflict_columns: list[str], batch_size: int = 500) -> None:
    if not rows:
        return
    table = model.__table__
    primary_key_columns = {c.name for c in table.primary_key.columns}
    excluded_from_update = set(conflict_columns) | primary_key_columns
    update_columns = [c.name for c in table.columns if c.name not in excluded_from_update]

    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        stmt = pg_insert(table).values(batch)
        stmt = stmt.on_conflict_do_update(
            index_elements=conflict_columns,
            set_={col: getattr(stmt.excluded, col) for col in update_columns},
        )
        session.execute(stmt)
    session.commit()


def _load_json(category: str):
    for path in sorted((RAW_DIR / category).glob("*.json"), key=lambda p: int(p.stem)):
        yield json.loads(path.read_text())


def load_types(session: Session) -> None:
    rows = [{"id": data["id"], "name": data["name"]} for data in _load_json("type")]
    upsert(session, Type, rows, ["id"])


def _is_real_type(type_id: int) -> bool:
    return type_id <= 18  # ids 1-18 are the 18 real types; 10001+ are shadow/unknown


def load_moves(session: Session) -> set[int]:
    valid_ids: set[int] = set()
    rows = []
    for data in _load_json("move"):
        type_id = id_from_url(data["type"]["url"])
        if not _is_real_type(type_id):
            continue  # e.g. Colosseum/XD "shadow" moves - not part of any real learnset
        valid_ids.add(data["id"])
        rows.append(
            {
                "id": data["id"],
                "name": data["name"],
                "type_id": type_id,
                "category": data["damage_class"]["name"],
                "power": data["power"],
                "accuracy": data["accuracy"],
                "pp": data["pp"],
            }
        )
    upsert(session, Move, rows, ["id"])
    return valid_ids


def load_pokemon(session: Session) -> None:
    rows = []
    for data in _load_json("pokemon"):
        types = {t["slot"]: id_from_url(t["type"]["url"]) for t in data["types"]}
        stats = {STAT_FIELD_MAP[s["stat"]["name"]]: s["base_stat"] for s in data["stats"]}
        rows.append(
            {
                "id": data["id"],
                "name": data["name"],
                "primary_type_id": types[1],
                "secondary_type_id": types.get(2),
                "sprite_url": data["sprites"]["front_default"],
                **stats,
            }
        )
    upsert(session, Pokemon, rows, ["id"])


def load_pokemon_moves(session: Session, valid_move_ids: set[int]) -> None:
    rows = []
    for data in _load_json("pokemon"):
        pokemon_id = data["id"]
        for move_entry in data["moves"]:
            move_id = id_from_url(move_entry["move"]["url"])
            if move_id not in valid_move_ids:
                continue
            method, level = resolve_learn(move_entry)
            rows.append(
                {
                    "pokemon_id": pokemon_id,
                    "move_id": move_id,
                    "learn_method": method,
                    "level": level,
                }
            )
    upsert(session, PokemonMove, rows, ["pokemon_id", "move_id"])


def load_abilities(session: Session) -> None:
    """Abilities and which species can have them - both come from data already
    cached in data/raw/pokemon/*.json (each pokemon's "abilities" list), so this
    needs zero new network calls beyond milestone 2's original ingestion."""
    ability_rows: dict[int, dict] = {}
    pokemon_ability_rows = []

    for data in _load_json("pokemon"):
        for entry in data["abilities"]:
            ability_id = id_from_url(entry["ability"]["url"])
            ability_rows[ability_id] = {"id": ability_id, "name": entry["ability"]["name"]}
            pokemon_ability_rows.append(
                {
                    "pokemon_id": data["id"],
                    "ability_id": ability_id,
                    "slot": entry["slot"],
                    "is_hidden": entry["is_hidden"],
                }
            )

    upsert(session, Ability, list(ability_rows.values()), ["id"])
    upsert(session, PokemonAbility, pokemon_ability_rows, ["pokemon_id", "ability_id"])
