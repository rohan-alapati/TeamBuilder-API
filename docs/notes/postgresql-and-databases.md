# PostgreSQL and relational databases

## Why not just store data in files

You could imagine storing Pokémon/team data as JSON files on disk. That breaks down
fast: how do you find "every team with a Charizard" without reading and parsing every
file? What happens if two requests try to modify the same file at the same time? What
guarantees that a half-written file (crash mid-write) doesn't leave corrupted data?

A **database management system (DBMS)** is software whose entire job is solving these
problems: efficient lookups via indexes, safe concurrent access from multiple clients
at once, and durability guarantees (a write that's confirmed as committed survives a
crash). Postgres is one specific, very mature DBMS.

## "Relational" specifically

A **relational database** organizes data into tables (rows/columns) and lets you
declare *relationships* between them via foreign keys — exactly what
[app/models/](../../app/models/) does: `pokemon_moves.pokemon_id` referencing
`pokemon.id` is a foreign key, and the DB itself enforces "you cannot insert a
`pokemon_moves` row pointing at a `pokemon_id` that doesn't exist." That constraint
enforcement, plus the ability to `JOIN` tables together in a single query ("give me
every move each team member knows, with the move's type name"), is the core value
relational databases add over flat files.

**SQL** (Structured Query Language) is the language you use to ask a relational
database for things — `SELECT`, `INSERT`, `JOIN`, etc. SQLAlchemy (see
[sqlalchemy-orm.md](sqlalchemy-orm.md)) is a layer that lets Python code generate SQL
for you instead of writing every query as a raw string.

## Client-server architecture

Postgres runs as a long-lived background **server** process that listens on a TCP port
(5432 by default) for connections speaking the Postgres wire protocol. Everything else
— `psql` (the interactive command-line client), SQLAlchemy from inside this project's
Python code, a GUI tool like pgAdmin — is a **client** that opens a connection to that
port and sends it queries, then reads back results. Multiple clients can be connected
to the same server simultaneously; the server is what handles concurrent access
safely.

This is why `docker exec teambuilder-api-db-1 psql -U teambuilder -d teambuilder` and
this project's own FastAPI code (via `SessionLocal` in
[app/core/db.py](../../app/core/db.py)) can both talk to the same database at once —
they're just two different clients connected to the one server.

## Why Postgres specifically

The realistic alternatives were SQLite (a whole database engine embedded *inside* your
application process — no separate server, no client-server split at all, no
concurrent-writer support) and MySQL (also client-server, roughly comparable in
capability). Postgres was the natural choice here specifically because it's the
default, most-documented pairing with SQLAlchemy/FastAPI in the Python ecosystem, and
because a real client-server database is a more realistic model of what you'd run in
an actual backend job than SQLite's embedded model.

## Further reading

- [PostgreSQL documentation](https://www.postgresql.org/docs/current/)
- [PostgreSQL: "What is PostgreSQL?"](https://www.postgresql.org/docs/current/intro-whatis.html)
