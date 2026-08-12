# Current schema

The live database structure, grouped by where the data comes from. Verified against
the running database, not just the models — if this ever drifts from reality, the
migrations in [alembic/versions/](../alembic/versions/) are the actual source of
truth; this is a snapshot for orientation.

```mermaid
erDiagram
    TYPES ||--o{ POKEMON : "primary/secondary type"
    TYPES ||--o{ MOVES : "move type"

    POKEMON ||--o{ POKEMON_MOVES : learnset
    MOVES ||--o{ POKEMON_MOVES : learnset
    POKEMON ||--o{ POKEMON_ABILITIES : "real abilities"
    ABILITIES ||--o{ POKEMON_ABILITIES : "real abilities"

    POKEMON ||--o{ SMOGON_SETS : "competitive builds"
    SMOGON_SETS ||--o{ SMOGON_SET_MOVES : "build's 4 moves"
    MOVES ||--o{ SMOGON_SET_MOVES : "build's 4 moves"

    POKEMON ||--o| POKEMON_ARCHETYPES : "k-means cluster label"

    TEAMS ||--o{ TEAM_MEMBERS : slots
    POKEMON ||--o{ TEAM_MEMBERS : "which species"
    ABILITIES ||--o{ TEAM_MEMBERS : "chosen ability"
    TEAM_MEMBERS ||--o{ TEAM_MEMBER_MOVES : "chosen moves"
    MOVES ||--o{ TEAM_MEMBER_MOVES : "chosen moves"
```

## PokéAPI reference data (read-only, ingested once - milestone 2)

Every id here is PokéAPI's own numeric id, reused directly as our primary key -
see [pytest-testing.md](notes/pytest-testing.md)/[sqlalchemy-orm.md](notes/sqlalchemy-orm.md)
for why (idempotent re-ingestion via upsert, no separate id-mapping step needed).

| Table | Key columns | What it is |
|---|---|---|
| `types` | `id`, `name` | The 18 types. |
| `moves` | `id`, `name`, `type_id`, `category` (physical/special/status), `power`, `accuracy`, `pp` | Every move. |
| `pokemon` | `id`, `name`, `primary_type_id`, `secondary_type_id`, base stats, `sprite_url` | Every species, default forms only. |
| `pokemon_moves` | `(pokemon_id, move_id)` PK, `learn_method`, `level` | Learnsets - which moves a species can learn. |
| `abilities` | `id`, `name` | Every ability. |
| `pokemon_abilities` | `(pokemon_id, ability_id)` PK, `slot`, `is_hidden` | Which abilities a species can actually have. |

## Smogon reference data (read-only, ingested once - see [pkmn-smogon-data-source.md](notes/pkmn-smogon-data-source.md))

| Table | Key columns | What it is |
|---|---|---|
| `smogon_sets` | `id` (local, not external), `pokemon_id`, `tier`, `set_name`, `ability` (free text), `nature` (validated enum, shared with `team_members.nature`), `item` (free text) | A named competitive build, e.g. Kingambit's OU "Swords Dance". |
| `smogon_set_moves` | `(smogon_set_id, slot)` PK, `move_id` | That build's up-to-4 moves. |

## Derived/computed data (neither ingested nor user-created)

| Table | Key columns | What it is |
|---|---|---|
| `pokemon_archetypes` | `pokemon_id` PK, `cluster_id`, `label` | Stat-based archetype (Wall, Tank, Sweeper, ...) from k-means clustering - see [notes/scikit-learn-and-kmeans.md](notes/scikit-learn-and-kmeans.md), [coverage-engine.md](coverage-engine.md). Computed by an offline fit script (`app/ml/fit_archetypes.py`), not ingested from any external source. |

## User-created team data (read/write, this project's actual output)

| Table | Key columns | What it is |
|---|---|---|
| `teams` | `id`, `name`, `created_at` | A team the user built. |
| `team_members` | `id`, `team_id`, `pokemon_id`, `slot` (1-6, unique per team), `nickname`, `ability_id`, `nature` (25-value enum), `held_item` (free text) | One Pokémon slot on a team. |
| `team_member_moves` | `(team_member_id, slot)` PK (slot 1-4), `move_id` | The moves chosen for that slot. |

## Why some things are validated and others are free text

- **`pokemon_moves`/`pokemon_abilities`** exist specifically so assignment can be
  validated: `PUT .../moves` and `PATCH .../members/{id}` both check "can this
  species actually have this move/ability" before writing, returning 422 if not.
- **`nature`** needs no such table - it's a fixed 25-value enum, not species-specific
  (any Pokémon can have any nature).
- **`held_item`** and **`smogon_sets.ability`** are plain free text - items have no
  per-species constraint in the real games to validate against, and the latter is a
  pragmatic v1 scope call (see the plan that introduced Smogon sets) rather than a
  hard technical limit.

## Further reading

- [alembic-migrations.md](notes/alembic-migrations.md) - how schema changes actually get applied
- [sqlalchemy-orm.md](notes/sqlalchemy-orm.md) - what the FK/relationship layer on top of this means
