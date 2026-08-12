# pkmn/smogon: where the competitive build data comes from

## The problem

Smogon (smogon.com) is the actual authority on competitive Pokémon "sets" — real,
community-vetted movesets per Pokémon per tier, informed by both expert analysis and
real ranked-ladder usage stats. PokéAPI has none of this (deliberately — it's
factual reference data, not value judgments about what's "good"). But Smogon itself
has **no official public API** — its data lives on human-readable strategy pages.

## What actually solves this: pkmn/smogon

The community-maintained [`pkmn/smogon`](https://github.com/pkmn/smogon) project
scrapes Smogon every 24 hours and republishes the result as plain, structured JSON —
built specifically so third parties don't have to scrape HTML themselves. The file
this project uses, `https://pkmn.github.io/smogon/data/sets/gen9.json`, is a single
~1MB aggregate covering every Gen 9 competitive tier at once, structured as:

```
species display name -> tier -> set name -> { moves, ability, item, nature, evs, teratypes }
```

Verified live (this is real data, not an example): Kingambit's Gen9 OU "Swords
Dance" set is `moves: ["Swords Dance", "Sucker Punch", ["Kowtow Cleave", "Low Kick"],
["Iron Head", "Low Kick"]]` — note the last two slots are **arrays**, meaning
"pick either alternative," not a single fixed move. See
[app/ingestion/transform_smogon.py](../../app/ingestion/transform_smogon.py)'s
`resolve_move_slot()` for how this project resolves that ambiguity (prefer whichever
alternative is actually a real, learnable move in our own data).

## Some tiers deliberately break real learnset rules

A handful of Gen 9 tiers are "Other Metagame" formats — house-ruled variants, not
standard competitive play. `stabmons`, for example, lets a Pokémon use *any* move
matching one of its own types, ignoring what it can actually learn in a real game.
Concrete real example from this project's data: Slowbro's `stabmons` "Take Heart"
set lists 4 moves (`Steam Eruption`, `Psystrike`, `Take Heart`, `Slack Off`), but
only `Slack Off` is a move Slowbro can genuinely learn per PokéAPI - the other 3 are
only legal under `stabmons`' bent rules. Since `resolve_move_slot()` cross-checks
every move against the real `pokemon_moves` learnset (never just "is this a real
move"), those 3 correctly fail to resolve and get dropped, leaving that particular
build with only 1 stored move instead of 4. This is the same mechanism as slash-option
resolution failing, just a different root cause - both end in "drop the slot" rather
than storing something not actually true of the Pokémon in a normal game.

## Why this matters here

This is the data source behind `smogon_sets`/`smogon_set_moves`
([app/models/smogon.py](../../app/models/smogon.py)) and the
`teambuilder pokemon builds` / `teambuilder team apply-build` commands. It's also a
concrete example of a recurring theme in this project: when the "obvious" official
source doesn't exist (no Smogon API, same way there's no "official" PokéAPI bulk
sets), the right move is to look for a **purpose-built structured mirror** community
tooling has already produced, rather than either scraping HTML directly or giving up.

## Licensing note

Code in `pkmn/smogon` is MIT-licensed, but the set/analysis data itself is
"copyrighted by Smogon and its contributors" per that repo's README — fine for a
personal/learning project like this one, but worth knowing if this project's scope
ever changed to something public-facing or commercial.

## Further reading

- [pkmn/smogon repo](https://github.com/pkmn/smogon)
- [Smogon University](https://www.smogon.com/) (the human-facing strategy site this mirrors)
