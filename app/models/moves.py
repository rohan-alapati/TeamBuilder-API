import enum

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class MoveCategory(str, enum.Enum):
    physical = "physical"
    special = "special"
    status = "status"


class LearnMethod(str, enum.Enum):
    level_up = "level-up"
    machine = "machine"
    egg = "egg"
    tutor = "tutor"


class Move(Base):
    __tablename__ = "moves"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(unique=True, index=True)
    type_id: Mapped[int] = mapped_column(ForeignKey("types.id"))
    category: Mapped[MoveCategory] = mapped_column(Enum(MoveCategory, name="move_category"))
    power: Mapped[int | None]
    accuracy: Mapped[int | None]
    pp: Mapped[int]

    type: Mapped["Type"] = relationship()


class PokemonMove(Base):
    """A species' learnset: which moves a Pokemon can learn, and how."""

    __tablename__ = "pokemon_moves"

    pokemon_id: Mapped[int] = mapped_column(ForeignKey("pokemon.id"), primary_key=True)
    move_id: Mapped[int] = mapped_column(ForeignKey("moves.id"), primary_key=True, index=True)
    learn_method: Mapped[LearnMethod | None] = mapped_column(Enum(LearnMethod, name="learn_method"))
    level: Mapped[int | None]
