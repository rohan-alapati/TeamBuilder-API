from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class PokemonArchetype(Base):
    """A species' computed stat-based archetype (Wall, Tank, Sweeper, ...) -
    derived data from k-means clustering, not ingested from any external source.
    See docs/notes/scikit-learn-and-kmeans.md and app/ml/fit_archetypes.py."""

    __tablename__ = "pokemon_archetypes"

    pokemon_id: Mapped[int] = mapped_column(ForeignKey("pokemon.id"), primary_key=True)
    cluster_id: Mapped[int]
    label: Mapped[str]

    pokemon: Mapped["Pokemon"] = relationship()
