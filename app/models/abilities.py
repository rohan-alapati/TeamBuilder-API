from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Ability(Base):
    __tablename__ = "abilities"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(unique=True, index=True)


class PokemonAbility(Base):
    """A species' real possible abilities (a Pokemon has 1-2 normal ability slots
    plus sometimes a hidden ability)."""

    __tablename__ = "pokemon_abilities"

    pokemon_id: Mapped[int] = mapped_column(ForeignKey("pokemon.id"), primary_key=True)
    ability_id: Mapped[int] = mapped_column(ForeignKey("abilities.id"), primary_key=True)
    slot: Mapped[int]
    is_hidden: Mapped[bool]
