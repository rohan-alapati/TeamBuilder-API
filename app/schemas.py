from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import Nature


class TypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class AbilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class PokemonRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class PokemonSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    primary_type: TypeRead
    secondary_type: TypeRead | None


class PokemonDetail(PokemonSummary):
    hp: int
    attack: int
    defense: int
    special_attack: int
    special_defense: int
    speed: int


class MoveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    type: TypeRead


class TeamMemberMoveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    slot: int
    move: MoveRead


class TeamMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slot: int
    nickname: str | None
    pokemon: PokemonRead
    ability: AbilityRead | None
    nature: Nature | None
    held_item: str | None
    moves: list[TeamMemberMoveRead] = []


class TeamCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class TeamRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    created_at: datetime
    members: list[TeamMemberRead] = []


class TeamMemberCreate(BaseModel):
    pokemon_id: int
    slot: int = Field(ge=1, le=6)
    nickname: str | None = None


class MoveAssignment(BaseModel):
    move_id: int
    slot: int = Field(ge=1, le=4)


class TeamMemberDetailsUpdate(BaseModel):
    """All fields optional - only the ones provided get changed."""

    ability_id: int | None = None
    nature: Nature | None = None
    held_item: str | None = None


class CoverageResponse(BaseModel):
    defensive_weaknesses: dict[str, int]
    offensive_gaps: list[str]


class DefensiveSuggestionRead(BaseModel):
    pokemon_id: int
    name: str
    multiplier: float
    bonus_gaps_covered: int


class OffensiveSuggestionRead(BaseModel):
    pokemon_id: int
    name: str
    bonus_gaps_covered: int


class SmogonSetMoveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    slot: int
    move: MoveRead


class SmogonSetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    tier: str
    set_name: str
    ability: str | None
    nature: Nature | None
    item: str | None
    moves: list[SmogonSetMoveRead]


class TeamRatingResponse(BaseModel):
    overall_score: int
    coverage_score: int
    diversity_score: int
    archetype_counts: dict[str, int]
    notes: list[str]
