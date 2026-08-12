# The type-coverage engine — architecture reference

How `app/coverage/` actually works, written up as pre-reading for the k-means/
team-rating work, since that feature builds directly on top of this rather than
being a separate system. Verified against the current code, not recalled from
memory - if this ever drifts, the modules themselves are the source of truth.

## Layering

Three layers, deliberately kept separate:

1. **`chart.py`/`defense.py`/`offense.py`/`suggest.py`** — pure functions, zero
   database dependency, take/return plain Python data (strings, tuples, dataclasses).
   Unit-tested with literals - see [notes/pytest-testing.md](notes/pytest-testing.md).
2. **`adapters.py`** — the only place that touches SQLAlchemy. Converts ORM objects
   (a `Team`, a `TeamMember`) into the plain data the pure layer expects.
3. **`app/api/teams.py`** — calls the adapter, then the pure engine, then returns
   a Pydantic response. The CLI and HTMX frontend never call the engine directly;
   they go through this API layer (or, for the frontend, the same functions
   in-process - see [notes/cli-architecture.md](notes/cli-architecture.md) and
   [notes/htmx-server-rendering.md](notes/htmx-server-rendering.md)).

## `chart.py` — the type effectiveness table

```python
TYPES: frozenset[str]                                    # the 18 type names
TYPE_CHART: dict[tuple[str, str], float]                  # (attacker, defender) -> multiplier, non-1.0 pairs only
effectiveness(attacking_type: str, defending_type: str) -> float
```

Everything else in the engine is built from `effectiveness()` alone. Storage is
"exceptions only" - a missing `(atk, def)` pair means neutral (1.0x), so the table
only lists the ~130 non-neutral matchups instead of all 324.

## `defense.py` — defensive analysis

```python
defensive_multipliers(types: tuple[str, ...]) -> dict[str, float]
```
One Pokémon's (1 or 2 types) multiplier against each of the 18 attacking types.
Dual types *multiply*: `("fire", "flying")` takes Rock at `2.0 * 2.0 = 4.0`.

```python
team_defensive_profile(team: list[tuple[str, ...]]) -> dict[str, list[float]]
```
Raw data only - for each attacking type, the list of multipliers every team member
takes (team order preserved). No judgment calls yet.

```python
shared_weaknesses(team: list[tuple[str, ...]], min_weak_members: int = 2) -> dict[str, int]
```
The judgment layer: an attacking type counts as a real team weakness only if **≥2
members** take 2x+ **and nothing on the team resists or is immune** to it (`<= 0.5`).
One Pokémon being weak to something is normal (every typing is); this flags the
specifically dangerous case where the team has *no answer at all*.

## `offense.py` — offensive analysis

```python
offensive_coverage(move_types: list[str]) -> dict[str, float]     # best multiplier vs each defending type
offensive_gaps(move_types: list[str]) -> list[str]                 # defending types with no answer (<=1.0x)
```
Takes **move types**, not Pokémon types - offense is about what a team can actually
hit with, not what it *is*. Status moves are filtered out before this ever gets
called (see `adapters.py` below) since they deal no damage.

## `suggest.py` — ranking candidates and autofilling moves

```python
@dataclass(frozen=True)
class Candidate:
    id: int; name: str; types: tuple[str, ...]; move_types: frozenset[str]

rank_defensive_candidates(gap_type: str, other_gaps: list[str], candidates: list[Candidate]) -> list[DefensiveSuggestion]
rank_offensive_candidates(gap_type: str, other_gaps: list[str], candidates: list[Candidate]) -> list[OffensiveSuggestion]
```
Both filter to candidates that actually help with `gap_type`, then rank by a
**holistic bonus**: how many of the team's *other* current gaps the same candidate
would also address. A Pokémon that patches multiple gaps at once outranks a narrow
specialist, since a team only has 6 slots.

```python
@dataclass(frozen=True)
class MoveOption:
    id: int; name: str; type: str

autofill_moves(gaps: list[str], available_moves: list[MoveOption], num_slots: int) -> list[MoveOption]
```
Greedy set-cover: repeatedly picks whichever available move closes the *most*
still-open gaps, stops once a pick would close zero (never pads with an unrelated
"fine" move). This is the one genuinely algorithmic piece - see
[notes/pytest-testing.md](notes/pytest-testing.md) for how it's tested (a real
overlap case: Grass closes both Water and Ground gaps in one slot).

## `adapters.py` — the ORM bridge

```python
team_defensive_input(team: Team) -> list[tuple[str, ...]]
team_offensive_input(team: Team) -> list[str]              # excludes MoveCategory.status
build_candidate_pool(session: Session, exclude_ids: set[int]) -> list[Candidate]
member_available_moves(session: Session, member: TeamMember) -> list[MoveOption]
```
`build_candidate_pool` is the one worth knowing before writing anything similar for
archetypes: it's **two bulk queries**, not one query per Pokémon, specifically to
avoid the N+1 problem across ~1000 rows (`joinedload` for the scalar type
relationships, one grouped query for the many-to-many learnset data). See
[notes/sqlalchemy-orm.md](notes/sqlalchemy-orm.md).

## `rating.py` — archetypes + coverage combined into one score

K-means clustering (see [notes/scikit-learn-and-kmeans.md](notes/scikit-learn-and-kmeans.md),
`app/ml/fit_archetypes.py`) produces a `cluster_id`/label per Pokémon, stored the
same way ingested reference data is - a table (`pokemon_archetypes`), populated by
an offline fit script, no runtime ML dependency. `rating.py` is a fourth pure module
in this same package, same shape as the rest: plain functions over plain data, no
DB access, unit-tested with literals.

```python
@dataclass(frozen=True)
class TeamRating:
    overall_score: int; coverage_score: int; diversity_score: int
    archetype_counts: dict[str, int]; notes: list[str]

rate_team(team_types: list[tuple[str, ...]], team_move_types: list[str], archetypes: list[str]) -> TeamRating
```

Two sub-scores, both starting at 100 and losing points for real problems:
- **`coverage_score`** calls the existing `shared_weaknesses`/`offensive_gaps`
  directly - a shared weakness costs 15 points (severe, since `shared_weaknesses`'
  own criteria are already strict), an offensive gap costs 3 (milder, since a few
  gaps are normal even for a strong team).
- **`diversity_score`** is the ratio of distinct archetype labels to team size
  (relative to team size, not a fixed team-of-6 assumption), penalized 20 points per
  archetype that 3+ members share (over-invested in one role).

`overall_score` is a 50/50 blend of the two. `adapters.py` grew one matching
function, `team_archetype_input(team) -> list[str]` (reads `member.pokemon.archetype.label`,
mirroring `team_defensive_input` exactly - falls back to `"Unclustered"` if a
Pokémon somehow has no archetype row).
