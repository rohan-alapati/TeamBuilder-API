# httpx and HTTP client libraries

## What a client library does

[fastapi-framework.md](fastapi-framework.md) covers the server side of an HTTP
exchange — something has to listen and respond. **The client side** needs its own
piece of code: something to open the connection, format an outgoing request
correctly, send it, and parse the response back into something usable. An **HTTP
client library** is that piece, so application code never has to hand-format raw HTTP
text.

This project makes HTTP requests from three different places:
- [app/ingestion/client.py](../../app/ingestion/client.py) — fetching ~1,980 PokéAPI
  resources.
- [app/ingestion/smogon_client.py](../../app/ingestion/smogon_client.py) — fetching
  the pkmn/smogon competitive-sets data (see
  [pkmn-smogon-data-source.md](pkmn-smogon-data-source.md)).
- [cli/main.py](../../cli/main.py) — the CLI talking to this project's own FastAPI
  server, for *every* command (team management, Pokémon/move/ability search,
  builds - not just teams; see [cli-architecture.md](cli-architecture.md) for why
  the CLI is a client of the API rather than a direct DB consumer).

## Why httpx specifically, not `requests`

`requests` is the most widely-known Python HTTP client, but it's synchronous only —
it has no way to `await` a request. `httpx` was built as a modern successor with the
same familiar API (`httpx.get(url)`, `response.json()`) *plus* an async mode
(`httpx.AsyncClient`, `await client.get(url)`).

Only the PokéAPI ingestion script actually needs the async mode — see
[asyncio-concurrency.md](asyncio-concurrency.md) for why fetching ~1,980 resources
one-at-a-time (what a synchronous client forces) would be far slower than having
several requests in flight concurrently. The other two are both synchronous, for the
same underlying reason: the CLI (`httpx.request(method, url, ...)`) makes one request
and waits for one answer, so there's nothing to overlap. The Smogon fetch is
synchronous for a related but distinct reason - it's not "one request among many
sequential ones," it's genuinely a *single* request total (one ~1MB file covering
every Gen 9 tier at once), so concurrency has nothing to apply to in the first place.
Same library, used in whichever mode actually fits the shape of the job.

## Further reading

- [httpx documentation](https://www.python-httpx.org/)
