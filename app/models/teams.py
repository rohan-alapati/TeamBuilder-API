import enum
from datetime import datetime

from sqlalchemy import Enum, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Nature(str, enum.Enum):
    """The 25 real natures - a fixed, universal set (any Pokemon can have any
    nature), unlike abilities which are species-specific. No ingestion needed."""

    hardy = "hardy"
    lonely = "lonely"
    brave = "brave"
    adamant = "adamant"
    naughty = "naughty"
    bold = "bold"
    docile = "docile"
    relaxed = "relaxed"
    impish = "impish"
    lax = "lax"
    timid = "timid"
    hasty = "hasty"
    serious = "serious"
    jolly = "jolly"
    naive = "naive"
    modest = "modest"
    mild = "mild"
    quiet = "quiet"
    bashful = "bashful"
    rash = "rash"
    calm = "calm"
    gentle = "gentle"
    sassy = "sassy"
    careful = "careful"
    quirky = "quirky"


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    members: Mapped[list["TeamMember"]] = relationship(
        back_populates="team", cascade="all, delete-orphan", order_by="TeamMember.slot"
    )


class TeamMember(Base):
    """One Pokemon slot (1-6) on a team."""

    __tablename__ = "team_members"
    __table_args__ = (UniqueConstraint("team_id", "slot", name="uq_team_member_slot"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"))
    pokemon_id: Mapped[int] = mapped_column(ForeignKey("pokemon.id"))
    slot: Mapped[int]
    nickname: Mapped[str | None]
    ability_id: Mapped[int | None] = mapped_column(ForeignKey("abilities.id"))
    nature: Mapped[Nature | None] = mapped_column(Enum(Nature, name="nature"))
    held_item: Mapped[str | None]

    team: Mapped["Team"] = relationship(back_populates="members")
    pokemon: Mapped["Pokemon"] = relationship()
    ability: Mapped["Ability | None"] = relationship()
    moves: Mapped[list["TeamMemberMove"]] = relationship(
        back_populates="team_member", cascade="all, delete-orphan", order_by="TeamMemberMove.slot"
    )


class TeamMemberMove(Base):
    """The (up to 4) moves chosen for a given team slot, out of that Pokemon's learnset."""

    __tablename__ = "team_member_moves"

    team_member_id: Mapped[int] = mapped_column(ForeignKey("team_members.id"), primary_key=True)
    move_id: Mapped[int] = mapped_column(ForeignKey("moves.id"), index=True)
    slot: Mapped[int] = mapped_column(primary_key=True)

    team_member: Mapped["TeamMember"] = relationship(back_populates="moves")
    move: Mapped["Move"] = relationship()
