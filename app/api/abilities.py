from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Ability
from app.schemas import AbilityRead

router = APIRouter(prefix="/abilities", tags=["abilities"])


@router.get("", response_model=list[AbilityRead])
def search_abilities(name: str = Query(min_length=1), db: Session = Depends(get_db)) -> list[Ability]:
    stmt = select(Ability).where(Ability.name.ilike(f"%{name}%")).order_by(Ability.name).limit(25)
    return list(db.execute(stmt).scalars().all())
