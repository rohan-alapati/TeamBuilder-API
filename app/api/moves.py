from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Move
from app.schemas import MoveRead

router = APIRouter(prefix="/moves", tags=["moves"])


@router.get("", response_model=list[MoveRead])
def search_moves(name: str = Query(min_length=1), db: Session = Depends(get_db)) -> list[Move]:
    stmt = select(Move).where(Move.name.ilike(f"%{name}%")).order_by(Move.name).limit(25)
    return list(db.execute(stmt).scalars().all())
