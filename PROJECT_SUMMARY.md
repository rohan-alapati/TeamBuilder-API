# teambuilder-api — project summary

A from-scratch Pokémon team-building backend, built as a self-directed learning
project to develop backend engineering skills ahead of SWE internship applications.
Covers schema design, ETL/data engineering, algorithm design, REST API design, CLI
tooling, and a server-rendered web frontend — end to end, with every feature verified
against real data, not just passing tests.

## Stack

- **Language**: Python 3.13
- **Web framework**: FastAPI
- **ORM / migrations**: SQLAlchemy 2.0 (Core + ORM, used deliberately for different purposes) + Alembic
- **Database**: PostgreSQL 16, containerized via Docker Compose
- **CLI**: Typer + Rich, packaged as an installable console script (`pip install -e .`)
- **Frontend**: HTMX + Jinja2 (server-rendered, no build tooling)
- **HTTP client**: httpx (async for bulk ingestion, sync for the CLI)
- **Testing**: pytest
- **Data sources**: PokéAPI (canonical game data), pkmn/smogon (real competitive movesets)

## What's built

**Data model** — a from-scratch relational schema (~12 tables) covering reference
data (types, moves, Pokémon species/stats, abilities, learnsets), user-created data
(teams, team members, chosen movesets/ability/nature/item), and third-party
competitive build data — with deliberate indexing (composite-key leading-column
awareness), cascade-delete relationships, and PK strategy (external ids reused
directly for ingested reference data vs. local serial ids for user-created records).

**ETL pipeline** — a two-phase (fetch-then-load) ingestion system pulling ~2,000
resources from PokéAPI: bounded-concurrency async fetching (semaphore-limited,
exponential backoff on rate limits), disk-cache-based idempotency (safe to re-run
after a crash without re-fetching), and batched upserts respecting Postgres's
parameter limits. Extended later to ingest real competitive builds from a
community-maintained Smogon data mirror, including non-trivial data-matching work
(name normalization between data sources, resolving move-slot ambiguity, filtering
out non-canon/rule-bent data) with graceful degradation instead of hard failures.

**Type-coverage engine** — a pure, dependency-free module implementing the full
18-type Pokémon effectiveness system: per-Pokémon defensive multipliers, team-wide
"shared weakness" detection (a type threatening multiple members with no answer),
and offensive-gap analysis. Fully unit-tested against real, independently-verifiable
Pokémon facts (not synthetic data).

**Suggestion + autofill engines** — given a team's coverage gap, ranks real candidate
Pokémon (searched across ~1,000 species) using a greedy algorithm with holistic
tie-breaking (crediting candidates that close multiple gaps at once); a companion
greedy set-cover algorithm auto-assigns real, learnable moves to close a team's
current gaps using the minimum number of move slots. Both built with careful N+1
query avoidance (bulk queries + in-memory grouping instead of per-row DB round trips).

**REST API** — full CRUD for teams/members, moves/ability/nature/item assignment
(validated against each species' real in-game constraints, not free text), a
coverage-analysis endpoint, and suggestion/autofill endpoints — with deliberate REST
semantics (404 vs. 409 vs. 422 differentiation) and a Pydantic schema layer kept
intentionally separate from the ORM models.

**CLI tool** (`teambuilder`) — a full command-line client covering team management,
coverage analysis, suggestions, and competitive-build application, architected as a
pure HTTP client of its own API (the same pattern real dev tools like `gh`/`stripe`
CLIs use), so it inherits every validation rule the API enforces for free.

**Web frontend** — a server-rendered HTMX + Jinja2 UI with full parity to the CLI:
team/member CRUD, move and ability/nature/item assignment, move autofill, applying
competitive builds, and an interactive coverage panel with clickable weakness/gap
tags that load ranked suggestions inline. Reuses the API's existing business logic
in-process rather than duplicating it, since it runs in the same process (unlike the
CLI, which is a separate process and therefore does need real HTTP calls).

## Notable engineering moments

- Found and fixed a real latent bug in a shared ingestion helper (an upsert routine
  that could silently attempt to overwrite a primary key under specific schema
  shapes) before it caused data corruption.
- Diagnosed and worked around a non-obvious Alembic/Postgres interaction (enum-type
  creation isn't automatic for `ADD COLUMN` on an existing table, only for brand-new
  tables).
- Evaluated a real third-party data source with no official API (Smogon) and
  integrated a community-maintained structured mirror of it, including reasoning
  through licensing and data-quality caveats.

## Planned next

- **Unsupervised ML**: k-means clustering over each Pokémon's 6-dimensional base
  stat vector to discover natural role archetypes (walls, sweepers, tanks) without
  hand-coded rules, feeding into a team-composition rating system built on top.
