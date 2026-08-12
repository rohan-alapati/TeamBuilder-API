# FastAPI as a web framework

## What an HTTP request/response actually is

When the CLI (or `curl`, or a browser) hits `GET /teams/3/coverage`, it opens a TCP
connection and sends plain text over it, roughly:

```
GET /teams/3/coverage HTTP/1.1
Host: localhost:8000
```

The server sends back equally plain text: a status line (`HTTP/1.1 200 OK`), some
headers, then a body (in this project, JSON). That's the entire protocol at its core
— a request is "method + path + headers + optional body," a response is "status code
+ headers + optional body." See [asgi-and-uvicorn.md](asgi-and-uvicorn.md) for who
actually handles the raw TCP/socket side of this.

## What a web framework gives you

Without a framework, you'd be parsing that raw request text yourself, manually
figuring out which path was requested and which function should handle it. A **web
framework** is the layer that does that routing for you:

```python
@router.get("/{team_id}/coverage", response_model=CoverageResponse)
def get_coverage(team_id: int, db: Session = Depends(get_db)) -> CoverageResponse:
    ...
```

This one decorator ([app/api/teams.py](../../app/api/teams.py)) tells FastAPI: "when a
`GET` request comes in matching this path pattern, call this function, and extract
`team_id` from the URL as an `int`." FastAPI (via Starlette underneath) handles
matching the incoming path against every registered route, extracting path/query
parameters, and calling the right function — all so this project's code only has to
express *what* happens for a given route, not *how* routing works.

## Why FastAPI specifically

FastAPI's specific bet: your Python type hints (`team_id: int`, `payload:
TeamCreate`) *are* the interface for request validation and API documentation, not a
separate config format. Concretely:

- A request body is validated against a Pydantic model (see
  [pydantic-validation.md](pydantic-validation.md)) automatically — send `slot: "abc"`
  instead of an int and FastAPI rejects it with a 422 before your function even runs.
- `/docs` (the Swagger UI you've been using) is generated automatically from the same
  type hints and Pydantic models — no separate API spec to hand-write and keep in
  sync.
- Native `async def` support, since FastAPI is built on ASGI rather than the older
  WSGI standard (Flask, classic Django) — relevant if this project ever needs
  concurrent I/O in a request handler, the same way the ingestion script uses
  `asyncio` for concurrent PokéAPI fetches.

The realistic alternative in the Python ecosystem is Flask (simpler, but you'd bolt on
separate libraries for validation and docs generation yourself) or Django (a much
larger, more opinionated full-stack framework including its own ORM, admin panel,
templating — more than this project needs, and would compete with the SQLAlchemy/
Alembic setup already in place). Spring Boot is the equivalent-weight-class choice in
Java, discussed and passed over at project kickoff in favor of staying in Python.

## Further reading

- [FastAPI documentation](https://fastapi.tiangolo.com/)
- [MDN: HTTP overview](https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview)
