# SQLAlchemy and what an ORM actually is

## The layers between Python code and Postgres

At the bottom, Postgres speaks its own wire protocol over a TCP connection — raw
bytes, not Python. **psycopg** (installed as `psycopg[binary]` in this project) is a
**driver**: a library that knows how to speak that protocol, so Python code can send
a query string and get rows back as Python values. Using just psycopg directly looks
like:

```python
cursor.execute("SELECT id, name FROM pokemon WHERE name = %s", ("charizard",))
row = cursor.fetchone()  # a plain tuple: (6, "charizard")
```

That works, but it's easy to reach for real problems: every query is a hand-written
string (typo-prone, no editor autocomplete, SQL injection risk if you concatenate
strings instead of parameterizing), and results come back as untyped tuples/dicts
with no connection to your actual Python domain objects.

## What SQLAlchemy adds

**SQLAlchemy** sits on top of psycopg and gives you two things, at two different
levels:

- **Core** — build SQL using Python objects/expressions instead of raw strings
  (`select(Pokemon).where(Pokemon.name == "charizard")` generates the SQL for you,
  with real parameterization). Still thinks in terms of tables and rows.
- **ORM** (Object-Relational Mapper) — the actual "mapping" part: a Python class like
  `Pokemon` in [app/models/pokemon.py](../../app/models/pokemon.py) *is* the `pokemon`
  table, and a `Pokemon` instance *is* a row. `pokemon.primary_type.name` navigates a
  foreign-key relationship as a plain attribute access, with SQLAlchemy generating the
  join underneath.

This project uses **both**, deliberately: the ORM in [app/models/](../../app/models/)
and throughout the API layer (where you're working with individual rows/objects and
their relationships), and Core directly in the ingestion loader
([app/ingestion/transform.py](../../app/ingestion/transform.py)), for bulk-inserting
tens of thousands of rows where instantiating a Python object per row would be pure
overhead.

## The important part: the ORM still runs real SQL, just implicitly

It's tempting to read "Core = SQL, ORM = Python" as the distinction. That's wrong, and
worth being precise about: **both layers ultimately generate and execute real SQL** —
there's no way around that, since SQL is the only thing Postgres understands. The
actual difference is *when* and *how visibly* that SQL gets generated:

- **Core**: you explicitly write the query shape. Reading the Python tells you exactly
  what SQL will run.
- **ORM**: SQL gets generated as a *side effect* of things that look like ordinary
  Python. `pokemon.primary_type.name` looks like a plain attribute access, but if
  `primary_type` isn't already loaded, touching it fires a real `SELECT` (with a join)
  against `types` at that exact moment. Similarly, `team.name = "new name"` doesn't
  touch the database by itself — but when `session.commit()` runs, the ORM's "unit of
  work" notices that mutation and generates the `UPDATE` for you.

This implicitness is exactly why the **N+1 query problem** is the single most common
ORM performance bug in real backend work: loop over 100 `Pokemon` objects and access
`.primary_type` on each without eager-loading it first, and you silently fire 100
separate queries — one per attribute touch — where a Core query with one explicit
`JOIN` would've done it in a single round trip. The code looks identical to harmless
Python either way; only knowing this mechanism tells you which one you're looking at.

**`joinedload` is the fix**, used for real in
[app/coverage/adapters.py](../../app/coverage/adapters.py) `build_candidate_pool`,
which needs every Pokémon's types to build the milestone 5 suggestion engine's
candidate pool (~1000 Pokémon):

```python
select(Pokemon).options(joinedload(Pokemon.primary_type), joinedload(Pokemon.secondary_type))
```

This tells SQLAlchemy "fetch `Pokemon` and its `primary_type`/`secondary_type` in the
*same* query, via a `JOIN`" — one round trip for all ~1000 rows and their types
together, instead of 1 (for the Pokémon) + ~2000 (one per type attribute touched
per row) separate queries. The second half of that same function — bulk-fetching
every non-status learnset entry in a single grouped query, then building a
`{pokemon_id: {move_types}}` dict in plain Python — is the same principle applied
somewhere `joinedload` doesn't directly reach (a derived, filtered many-to-many
lookup): one bulk query plus in-memory grouping, instead of one query per Pokémon.

## Why an ORM specifically, not just Core everywhere

The ORM's value is in code like [app/api/teams.py](../../app/api/teams.py):
`team.members` returns real `TeamMember` objects, each with `.pokemon` and `.moves`
already navigable, without a single JOIN written by hand anywhere in that file.
`relationship()` (see [app/models/teams.py](../../app/models/teams.py)) is what wires
that navigation up — it's a pure Python-side construct on top of the foreign keys
that already exist in the actual schema.

## Further reading

- [SQLAlchemy: Core vs ORM](https://docs.sqlalchemy.org/en/20/tutorial/index.html#tutorial-orm-and-core)
- [psycopg documentation](https://www.psycopg.org/psycopg3/docs/)
