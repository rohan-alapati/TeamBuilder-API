# Why the CLI is an HTTP client, not a direct DB tool

## The decision

[cli/main.py](../../cli/main.py) never imports anything from
[app/models/](../../app/models/) or opens a database connection. Every single CLI
command works by sending an HTTP request to the running FastAPI server (see
[fastapi-framework.md](fastapi-framework.md)) and printing whatever JSON comes back —
`request("POST", "/teams", json={"name": name})` in `create_team`, for example.

## Why, concretely

The API server already enforces real rules: a move can only be assigned if it's in
that Pokémon's actual learnset ([app/api/teams.py](../../app/api/teams.py)
`assign_move`), a team slot can't be double-booked, a missing team returns a clean
404. If the CLI talked to the database directly, every one of those rules would need
to be re-implemented in the CLI too — or factored out into some shared library first —
otherwise the CLI could silently create data the API would have rejected (a Pikachu
"knowing" Hydro Pump, two Pokémon both claiming slot 3).

Going through HTTP means the CLI automatically inherits every validation rule the API
already enforces, for free, forever — even rules added after the CLI was written.

## The general pattern this reflects

This is the same shape as real developer tools: the `gh` CLI is a client of GitHub's
REST API, `stripe` CLI is a client of Stripe's API, `heroku` CLI is a client of
Heroku's API. None of them talk to GitHub's/Stripe's/Heroku's actual database — they
go through the same API surface any other client (a web frontend, another program)
would use. A future teambuilder-api frontend, if one gets built, would be just another
client sitting behind the exact same API this CLI already uses — no new backend logic
needed to support it.

## The cost

The CLI genuinely requires the API server running in a separate terminal
(`uvicorn app.main:app --reload`) — if it's not running, every CLI command fails with
a connection error (`request()` in [cli/main.py](../../cli/main.py) checks for exactly
this and prints a clear message rather than a raw stack trace). That's the real
tradeoff being made here: one extra terminal window, in exchange for zero duplicated
business logic.

## Further reading

- [`gh` CLI source](https://github.com/cli/cli) (a real-world example of this same pattern)
