from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Pokemon(Base):
    __tablename__ = "pokemon"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(unique=True, index=True)
    primary_type_id: Mapped[int] = mapped_column(ForeignKey("types.id"))
    secondary_type_id: Mapped[int | None] = mapped_column(ForeignKey("types.id"))
    hp: Mapped[int]
    attack: Mapped[int]
    defense: Mapped[int]
    special_attack: Mapped[int]
    special_defense: Mapped[int]
    speed: Mapped[int]
    sprite_url: Mapped[str | None]

    primary_type: Mapped["Type"] = relationship(foreign_keys=[primary_type_id])
    secondary_type: Mapped["Type | None"] = relationship(foreign_keys=[secondary_type_id])
    archetype: Mapped["PokemonArchetype | None"] = relationship()
