# Pydantic and why the API has its own schemas separate from the DB models

## What "validation" means here

Any data arriving from outside your program (an HTTP request body, in this case) is
untrusted until checked — the client might send `slot: "one"` instead of `slot: 1`, or
omit a required field entirely, or send extra fields you never asked for. **Pydantic**
is a library for describing "what shape of data is acceptable" as a Python class, then
checking (and converting) incoming data against that description:

```python
class TeamMemberCreate(BaseModel):
    pokemon_id: int
    slot: int = Field(ge=1, le=6)
    nickname: str | None = None
```

Send `{"pokemon_id": 6, "slot": 7}` against this and Pydantic rejects it (`slot` must
be `<= 6`) before any of this project's own code runs at all — see
[app/schemas.py](../../app/schemas.py) for every shape used across the API.

## Why not just use the SQLAlchemy models directly as the API's input/output shape

It's tempting to think "we already have a `Pokemon` class in
[app/models/pokemon.py](../../app/models/pokemon.py), why define `PokemonRead` again in
`schemas.py`?" A few concrete reasons this project keeps them separate:

- **Different concerns.** The DB model's job is "accurately represent a table."
  The API schema's job is "define exactly what a client is allowed to send, and
  exactly what they'll get back." These aren't always the same shape — `TeamCreate`
  (API input) has no `id` or `created_at` field at all, because the client doesn't
  supply those; the database generates them.
- **Controlled exposure.** `PokemonRead` in [app/schemas.py](../../app/schemas.py)
  only exposes `id` and `name`, deliberately, even though the underlying `Pokemon` ORM
  object also carries base stats and a sprite URL. The API's public shape is a
  conscious choice, not just "whatever columns happen to exist."
- **The DB model can change without breaking the API contract, and vice versa** —
  e.g. renaming an internal column wouldn't need to touch `schemas.py` at all if the
  Pydantic model still reads it via a different attribute name.

`model_config = ConfigDict(from_attributes=True)` is the specific setting that lets a
Pydantic model read its fields from a SQLAlchemy object's *attributes*
(`pokemon.name`) rather than requiring a plain dict (`pokemon["name"]`) — that's the
actual bridge between the two layers.

## Further reading

- [Pydantic documentation](https://docs.pydantic.dev/latest/)
