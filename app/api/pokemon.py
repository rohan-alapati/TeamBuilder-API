from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.deps import get_db
from app.models import Ability, Move, Pokemon, PokemonAbility, PokemonMove, SmogonSet, SmogonSetMove
from app.schemas import AbilityRead, MoveRead, PokemonDetail, PokemonSummary, SmogonSetRead

router = APIRouter(prefix="/pokemon", tags=["pokemon"])


@router.get("", response_model=list[PokemonSummary])
def search_pokemon(name: str = Query(min_length=1), db: Session = Depends(get_db)) -> list[Pokemon]:
    stmt = select(Pokemon).where(Pokemon.name.ilike(f"%{name}%")).order_by(Pokemon.id).limit(25)
    return list(db.execute(stmt).scalars().all())


@router.get("/{pokemon_id}", response_model=PokemonDetail)
def get_pokemon(pokemon_id: int, db: Session = Depends(get_db)) -> Pokemon:
    pokemon = db.get(Pokemon, pokemon_id)
    if pokemon is None:
        raise HTTPException(404, f"Pokemon {pokemon_id} not found")
    return pokemon


@router.get("/{pokemon_id}/moves", response_model=list[MoveRead])
def get_learnset(pokemon_id: int, db: Session = Depends(get_db)) -> list[Move]:
    if db.get(Pokemon, pokemon_id) is None:
        raise HTTPException(404, f"Pokemon {pokemon_id} not found")
    stmt = (
        select(Move)
        .join(PokemonMove, PokemonMove.move_id == Move.id)
        .where(PokemonMove.pokemon_id == pokemon_id)
        .order_by(Move.name)
    )
    return list(db.execute(stmt).scalars().all())


@router.get("/{pokemon_id}/abilities", response_model=list[AbilityRead])
def get_abilities(pokemon_id: int, db: Session = Depends(get_db)) -> list[Ability]:
    if db.get(Pokemon, pokemon_id) is None:
        raise HTTPException(404, f"Pokemon {pokemon_id} not found")
    stmt = (
        select(Ability)
        .join(PokemonAbility, PokemonAbility.ability_id == Ability.id)
        .where(PokemonAbility.pokemon_id == pokemon_id)
        .order_by(Ability.name)
    )
    return list(db.execute(stmt).scalars().all())


@router.get("/{pokemon_id}/sets", response_model=list[SmogonSetRead])
def get_sets(pokemon_id: int, db: Session = Depends(get_db)) -> list[SmogonSet]:
    if db.get(Pokemon, pokemon_id) is None:
        raise HTTPException(404, f"Pokemon {pokemon_id} not found")
    stmt = (
        select(SmogonSet)
        .where(SmogonSet.pokemon_id == pokemon_id)
        .options(selectinload(SmogonSet.moves).joinedload(SmogonSetMove.move).joinedload(Move.type))
        .order_by(SmogonSet.tier, SmogonSet.set_name)
    )
    return list(db.execute(stmt).scalars().all())
