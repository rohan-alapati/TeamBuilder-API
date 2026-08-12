# Devtools, explained from fundamentals

What each tool in this project's stack actually is, what problem it solves, and why
it was chosen over the realistic alternatives — not bug write-ups, tool write-ups.
Each assumes no prior background and builds up from first principles.

Looking for the actual data model instead? See [../schema.md](../schema.md).
Looking for how the type-coverage engine itself works? See [../coverage-engine.md](../coverage-engine.md).

**Environment & tooling**
| Note | What it's about |
|---|---|
| [python-venv-and-pip.md](python-venv-and-pip.md) | Virtual environments, `pip`, why isolate dependencies per project |
| [docker-and-containers.md](docker-and-containers.md) | Images vs containers, what docker-compose adds |

**Data layer**
| Note | What it's about |
|---|---|
| [postgresql-and-databases.md](postgresql-and-databases.md) | What a relational DBMS is, client-server architecture, why Postgres |
| [sqlalchemy-orm.md](sqlalchemy-orm.md) | Drivers vs ORMs, what SQLAlchemy actually abstracts over |
| [alembic-migrations.md](alembic-migrations.md) | What a migration is, why not hand-edit a live schema |

**Web layer**
| Note | What it's about |
|---|---|
| [asgi-and-uvicorn.md](asgi-and-uvicorn.md) | What uvicorn does, ASGI vs WSGI |
| [fastapi-framework.md](fastapi-framework.md) | What a web framework does, why FastAPI |
| [pydantic-validation.md](pydantic-validation.md) | Data validation, why API schemas are separate from DB models |
| [htmx-server-rendering.md](htmx-server-rendering.md) | Server-rendered HTML + HTMX, why it avoids duplicating the API's logic |

**Testing & clients**
| Note | What it's about |
|---|---|
| [pytest-testing.md](pytest-testing.md) | What automated testing is, why the coverage engine was built test-first |
| [httpx-http-client.md](httpx-http-client.md) | HTTP client libraries, sync vs async |
| [cli-architecture.md](cli-architecture.md) | Why the CLI talks HTTP to the API instead of the DB directly |
| [typer-cli-framework.md](typer-cli-framework.md) | What a CLI framework (typer) and rich give you |

**External data sources**
| Note | What it's about |
|---|---|
| [pkmn-smogon-data-source.md](pkmn-smogon-data-source.md) | Where real competitive build data comes from when there's no official API |

**Machine learning**
| Note | What it's about |
|---|---|
| [scikit-learn-and-kmeans.md](scikit-learn-and-kmeans.md) | The k-means algorithm, feature scaling, choosing k, why it's a fit-time not runtime dependency |
