# Docker and containers

## The problem this solves

Postgres is a real piece of server software — normally you'd download it, install it
system-wide, configure it, and manage a background process for it, all specific to
your OS (macOS vs Linux vs Windows all differ). If you ever reinstall your machine,
or want a teammate to run the exact same setup, you redo all of that by hand and hope
you remember every step correctly.

**Docker** packages "a piece of software plus everything it needs to run" (the
Postgres binary, its OS-level dependencies, a default config) into a single artifact
you can start, stop, and throw away without touching your actual machine.

## Image vs container — the two core concepts

- An **image** is a read-only template — literally a stack of filesystem layers plus
  metadata like "run this command on startup." `postgres:16` (the image this project
  uses, see [docker-compose.yml](../../docker-compose.yml)) is built and published by
  the Postgres project itself, containing a working Postgres install.
- A **container** is a running instance of an image — an isolated process (or group of
  processes) that *thinks* it has its own filesystem and its own view of the network,
  but is actually still running on your machine's kernel, just walled off from
  everything else via OS-level isolation. Multiple containers from the same image are
  independent — starting a second Postgres container doesn't share state with the
  first unless you explicitly wire that up.

This means "installing Postgres" becomes `docker pull postgres:16` (download the
image once) and "running Postgres" becomes `docker run postgres:16` (start a
container from it) — no OS-specific install steps, and deleting the container leaves
your actual machine exactly as it was before.

## What docker-compose adds

A single `docker run` command for one container is fine, but real setups usually need
several pieces of configuration together — port mappings, environment variables,
persistent storage — and eventually multiple containers that need to talk to each
other. `docker-compose.yml` describes that declaratively instead of as a long,
easy-to-forget command line:

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: teambuilder
      POSTGRES_PASSWORD: teambuilder
      POSTGRES_DB: teambuilder
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
```

- `ports: "5432:5432"` maps port 5432 *inside* the container to port 5432 on your
  actual machine (`localhost`), which is why `psql -h localhost` or SQLAlchemy's
  connection string can reach it as if Postgres were installed natively.
- `volumes: pgdata:/var/lib/postgresql/data` is what makes the data survive a
  container restart. Containers are normally ephemeral — stop one and its filesystem
  changes vanish. A **volume** is storage that lives outside the container's own
  filesystem and gets re-attached each time, so your actual Pokémon/team data
  persists across `docker compose down` / `docker compose up` cycles even though the
  container itself is disposable.

`docker compose up -d` reads that file and starts (or reuses) exactly this
configuration; `docker compose down` stops it. That's the entire tool — a way to
describe "the containers I need and how they're configured" as a checked-in file
instead of a shell history of `docker run` flags.

## Further reading

- [Docker: what is a container?](https://www.docker.com/resources/what-container/)
- [Docker Compose overview](https://docs.docker.com/compose/)
