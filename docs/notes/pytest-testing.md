# pytest and automated testing

## The problem this solves

Without automated tests, "does this code work?" means manually running it and
eyeballing the output — which is exactly what you do while actively building
something, but doesn't scale. Change one line in
[app/coverage/chart.py](../../app/coverage/chart.py) six months from now and you'd
have to remember, and manually re-check, every fact that line was responsible for
(is Water still 2x against Fire? Is Ghost still immune to Normal?).

An **automated test** is just a small script that runs some code and asserts the
result is what you expect, so that "did I break anything" becomes "run one command"
instead of "manually re-verify everything I can remember to check."

## What pytest specifically does

`pytest` is a **test runner** — it discovers test files (anything matching
`test_*.py`, like [tests/test_chart.py](../../tests/test_chart.py)), runs every
function starting with `test_`, and reports which passed/failed:

```python
def test_water_super_effective_against_fire():
    assert effectiveness("water", "fire") == 2.0
```

`assert` is plain Python — if the expression is falsy, the test fails and pytest
prints exactly what was expected vs what was actually returned. There's no special
syntax to learn beyond that; pytest's value is entirely in *discovering and running*
these functions automatically and giving readable failure output, across
[tests/test_chart.py](../../tests/test_chart.py),
[tests/test_defense.py](../../tests/test_defense.py), and
[tests/test_offense.py](../../tests/test_offense.py) in one `pytest` invocation.

## Why the coverage engine specifically was built test-first

`app/coverage/` (the type chart, defensive/offensive coverage functions) was
deliberately built to take plain data (tuples of type-name strings) rather than
database objects — see [sqlalchemy-orm.md](sqlalchemy-orm.md) for the ORM side of
that split. That decision exists *because of* testing: a test like
`defensive_multipliers(("fire", "flying"))` needs zero database setup, zero running
server, zero fixtures — just call the function with literal data and check the
answer. That's what makes "test-driven against a few teams I already know the answer
for" (Charizard's real 4x Rock weakness, Gengar's real Normal/Fighting immunity)
practical to write at all.

## Further reading

- [pytest documentation](https://docs.pytest.org/en/stable/)
