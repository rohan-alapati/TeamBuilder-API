"""Bridges ORM data to the plain-data inputs the coverage engine expects.

Kept separate from chart.py/defense.py/offense.py deliberately: those modules
have zero DB dependency and are unit-tested with plain literals. Everything
here touches SQLAlchemy models and is exercised by integration-style tests
(or the API layer) instead.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.coverage.suggest import Candidate, MoveOption
from app.models import Move, MoveCategory, Pokemon, PokemonMove, Team, TeamMember, Type


def team_defensive_input(team: Team) -> list[tuple[str, ...]]:
    result = []
    for member in team.members:
        types = (member.pokemon.primary_type.name,)
        if member.pokemon.secondary_type:
            types += (member.pokemon.secondary_type.name,)
        result.append(types)
    return result


def team_offensive_input(team: Team) -> list[str]:
    """Move types across the team, excluding status moves (they deal no damage,
    so their type shouldn't count toward offensive coverage)."""
    return [
        move.move.type.name
        for member in team.members
        for move in member.moves
        if move.move.category != MoveCategory.status
    ]


def team_archetype_input(team: Team) -> list[str]:
    """Archetype label per team member, in team order. "Unclustered" for any
    Pokemon that somehow has no archetype row (shouldn't happen once
    app/ml/fit_archetypes.py has been run against the full dataset)."""
    return [
        member.pokemon.archetype.label if member.pokemon.archetype else "Unclustered"
        for member in team.members
    ]


def build_candidate_pool(session: Session, exclude_ids: set[int]) -> list[Candidate]:
    """Every Pokemon not already on the team, as plain Candidates for the suggestion engine.

    Deliberately two bulk queries, not one-query-per-Pokemon: looping over ~1000
    Pokemon and touching `.primary_type.name` (or querying that Pokemon's learnset)
    one at a time would be the classic ORM N+1 problem - see
    docs/notes/sqlalchemy-orm.md. `joinedload` fetches each Pokemon with its types
    in one query via a JOIN; the second query fetches every non-status learnset
    entry in one shot, grouped into a dict afterward in plain Python.
    """
    pokemon_stmt = (
        select(Pokemon)
        .options(joinedload(Pokemon.primary_type), joinedload(Pokemon.secondary_type))
        .where(Pokemon.id.notin_(exclude_ids))
    )
    all_pokemon = session.execute(pokemon_stmt).unique().scalars().all()

    move_types_stmt = (
        select(PokemonMove.pokemon_id, Type.name)
        .join(Move, Move.id == PokemonMove.move_id)
        .join(Type, Type.id == Move.type_id)
        .where(Move.category != MoveCategory.status)
    )
    move_types_by_pokemon: dict[int, set[str]] = {}
    for pokemon_id, type_name in session.execute(move_types_stmt).all():
        move_types_by_pokemon.setdefault(pokemon_id, set()).add(type_name)

    candidates = []
    for p in all_pokemon:
        types = (p.primary_type.name,)
        if p.secondary_type:
            types += (p.secondary_type.name,)
        candidates.append(
            Candidate(
                id=p.id,
                name=p.name,
                types=types,
                move_types=frozenset(move_types_by_pokemon.get(p.id, set())),
            )
        )
    return candidates


def member_available_moves(session: Session, member: TeamMember) -> list[MoveOption]:
    """This member's learnable non-status moves, excluding ones already assigned to it."""
    already_assigned = {mv.move_id for mv in member.moves}
    stmt = (
        select(Move)
        .join(PokemonMove, PokemonMove.move_id == Move.id)
        .where(
            PokemonMove.pokemon_id == member.pokemon_id,
            Move.category != MoveCategory.status,
            Move.id.notin_(already_assigned),
        )
        .options(joinedload(Move.type))
    )
    moves = session.execute(stmt).scalars().all()
    return [MoveOption(id=m.id, name=m.name, type=m.type.name) for m in moves]
