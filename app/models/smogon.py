from sqlalchemy import Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.teams import Nature


class SmogonSet(Base):
    """A named competitive build for a species (e.g. Kingambit's "Swords Dance" set),
    ingested from the pkmn/smogon project - see docs/notes/ for the data source."""

    __tablename__ = "smogon_sets"
    __table_args__ = (UniqueConstraint("pokemon_id", "tier", "set_name", name="uq_smogon_set"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    pokemon_id: Mapped[int] = mapped_column(ForeignKey("pokemon.id"))
    tier: Mapped[str]
    set_name: Mapped[str]
    ability: Mapped[str | None]
    nature: Mapped[Nature | None] = mapped_column(Enum(Nature, name="nature"))
    item: Mapped[str | None]

    pokemon: Mapped["Pokemon"] = relationship()
    moves: Mapped[list["SmogonSetMove"]] = relationship(
        back_populates="smogon_set", cascade="all, delete-orphan", order_by="SmogonSetMove.slot"
    )


class SmogonSetMove(Base):
    """A move slot (1-4) within a SmogonSet. May have fewer than 4 rows if none of a
    slot's slash-option alternatives were resolvable to a learnable move."""

    __tablename__ = "smogon_set_moves"

    smogon_set_id: Mapped[int] = mapped_column(ForeignKey("smogon_sets.id"), primary_key=True)
    slot: Mapped[int] = mapped_column(primary_key=True)
    move_id: Mapped[int] = mapped_column(ForeignKey("moves.id"))

    smogon_set: Mapped["SmogonSet"] = relationship(back_populates="moves")
    move: Mapped["Move"] = relationship()
