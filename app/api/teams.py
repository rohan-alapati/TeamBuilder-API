from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.coverage.adapters import (
    build_candidate_pool,
    member_available_moves,
    team_archetype_input,
    team_defensive_input,
    team_offensive_input,
)
from app.coverage.chart import TYPES
from app.coverage.defense import shared_weaknesses
from app.coverage.offense import offensive_gaps
from app.coverage.rating import rate_team
from app.coverage.suggest import autofill_moves, rank_defensive_candidates, rank_offensive_candidates
from app.ingestion.transform_smogon import normalize_name
from app.models import (
    Ability,
    Move,
    Pokemon,
    PokemonAbility,
    PokemonMove,
    SmogonSet,
    Team,
    TeamMember,
    TeamMemberMove,
)
from app.schemas import (
    CoverageResponse,
    DefensiveSuggestionRead,
    MoveAssignment,
    OffensiveSuggestionRead,
    TeamCreate,
    TeamMemberCreate,
    TeamMemberDetailsUpdate,
    TeamMemberRead,
    TeamRatingResponse,
    TeamRead,
)

MAX_SUGGESTIONS = 20
MOVE_SLOTS_PER_MEMBER = 4

router = APIRouter(prefix="/teams", tags=["teams"])


def _get_team_or_404(db: Session, team_id: int) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(404, f"Team {team_id} not found")
    return team


def _get_member_or_404(db: Session, team_id: int, member_id: int) -> TeamMember:
    member = db.get(TeamMember, member_id)
    if member is None or member.team_id != team_id:
        raise HTTPException(404, f"Team member {member_id} not found on team {team_id}")
    return member


@router.post("", response_model=TeamRead, status_code=201)
def create_team(payload: TeamCreate, db: Session = Depends(get_db)) -> Team:
    team = Team(name=payload.name)
    db.add(team)
    db.commit()
    db.refresh(team)
    return team


@router.get("", response_model=list[TeamRead])
def list_teams(db: Session = Depends(get_db)) -> list[Team]:
    return list(db.execute(select(Team)).scalars().all())


@router.get("/{team_id}", response_model=TeamRead)
def get_team(team_id: int, db: Session = Depends(get_db)) -> Team:
    return _get_team_or_404(db, team_id)


@router.delete("/{team_id}", status_code=204)
def delete_team(team_id: int, db: Session = Depends(get_db)) -> None:
    team = _get_team_or_404(db, team_id)
    db.delete(team)
    db.commit()


@router.post("/{team_id}/members", response_model=TeamRead, status_code=201)
def add_member(team_id: int, payload: TeamMemberCreate, db: Session = Depends(get_db)) -> Team:
    team = _get_team_or_404(db, team_id)

    if db.get(Pokemon, payload.pokemon_id) is None:
        raise HTTPException(404, f"Pokemon {payload.pokemon_id} not found")

    if any(m.slot == payload.slot for m in team.members):
        raise HTTPException(409, f"Slot {payload.slot} is already occupied on this team")

    db.add(
        TeamMember(
            team_id=team_id,
            pokemon_id=payload.pokemon_id,
            slot=payload.slot,
            nickname=payload.nickname,
        )
    )
    db.commit()
    db.refresh(team)
    return team


@router.delete("/{team_id}/members/{member_id}", status_code=204)
def remove_member(team_id: int, member_id: int, db: Session = Depends(get_db)) -> None:
    member = _get_member_or_404(db, team_id, member_id)
    db.delete(member)
    db.commit()


@router.patch("/{team_id}/members/{member_id}", response_model=TeamMemberRead)
def update_member_details(
    team_id: int, member_id: int, payload: TeamMemberDetailsUpdate, db: Session = Depends(get_db)
) -> TeamMember:
    """Set ability/nature/held_item - all optional, only provided fields change.
    Nature has no per-species constraint (any Pokemon can have any nature), but
    ability does: validated against that Pokemon's real possible abilities, the
    same way assign_move validates against its learnset."""
    member = _get_member_or_404(db, team_id, member_id)

    if payload.ability_id is not None:
        if db.get(Ability, payload.ability_id) is None:
            raise HTTPException(404, f"Ability {payload.ability_id} not found")
        has_ability = db.execute(
            select(PokemonAbility).where(
                PokemonAbility.pokemon_id == member.pokemon_id,
                PokemonAbility.ability_id == payload.ability_id,
            )
        ).scalar_one_or_none()
        if has_ability is None:
            raise HTTPException(422, f"{member.pokemon.name} cannot have ability {payload.ability_id}")
        member.ability_id = payload.ability_id

    if payload.nature is not None:
        member.nature = payload.nature

    if payload.held_item is not None:
        member.held_item = payload.held_item

    db.commit()
    db.refresh(member)
    return member


@router.put("/{team_id}/members/{member_id}/moves", response_model=TeamRead)
def assign_move(
    team_id: int, member_id: int, payload: MoveAssignment, db: Session = Depends(get_db)
) -> Team:
    member = _get_member_or_404(db, team_id, member_id)

    if db.get(Move, payload.move_id) is None:
        raise HTTPException(404, f"Move {payload.move_id} not found")

    learnable = db.execute(
        select(PokemonMove).where(
            PokemonMove.pokemon_id == member.pokemon_id,
            PokemonMove.move_id == payload.move_id,
        )
    ).scalar_one_or_none()
    if learnable is None:
        raise HTTPException(
            422, f"{member.pokemon.name} cannot learn move {payload.move_id}"
        )

    stmt = pg_insert(TeamMemberMove).values(
        team_member_id=member_id, move_id=payload.move_id, slot=payload.slot
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=["team_member_id", "slot"],
        set_={"move_id": stmt.excluded.move_id},
    )
    db.execute(stmt)
    db.commit()

    team = _get_team_or_404(db, team_id)
    return team


@router.post("/{team_id}/members/{member_id}/moves/autofill", response_model=TeamMemberRead)
def autofill_member_moves(team_id: int, member_id: int, db: Session = Depends(get_db)) -> TeamMember:
    """Fill this member's empty move slots with moves that close the team's current
    offensive gaps, greedily preferring moves that close multiple gaps at once.
    Never touches a slot that already has a move assigned."""
    team = _get_team_or_404(db, team_id)
    member = _get_member_or_404(db, team_id, member_id)

    used_slots = {mv.slot for mv in member.moves}
    empty_slots = [s for s in range(1, MOVE_SLOTS_PER_MEMBER + 1) if s not in used_slots]
    if not empty_slots:
        raise HTTPException(409, f"{member.pokemon.name} already has all {MOVE_SLOTS_PER_MEMBER} move slots filled")

    gaps = offensive_gaps(team_offensive_input(team))
    available = member_available_moves(db, member)
    picks = autofill_moves(gaps, available, len(empty_slots))

    for slot, move in zip(empty_slots, picks):
        db.execute(pg_insert(TeamMemberMove).values(team_member_id=member_id, move_id=move.id, slot=slot))
    db.commit()

    db.refresh(member, attribute_names=["moves"])
    return member


@router.post("/{team_id}/members/{member_id}/apply-set/{set_id}", response_model=TeamMemberRead)
def apply_set(team_id: int, member_id: int, set_id: int, db: Session = Depends(get_db)) -> TeamMember:
    """Assign a specific named Smogon build's moves to this member, overwriting
    every slot the build specifies. A build with fewer than 4 resolved moves
    (some slash-option slots may not have resolved to a learnable move) leaves
    any of this member's other slots untouched, rather than clearing them."""
    member = _get_member_or_404(db, team_id, member_id)

    smogon_set = db.get(SmogonSet, set_id)
    if smogon_set is None:
        raise HTTPException(404, f"Set {set_id} not found")
    if smogon_set.pokemon_id != member.pokemon_id:
        raise HTTPException(422, f"Set {set_id} is not a build for {member.pokemon.name}")

    for set_move in smogon_set.moves:
        stmt = pg_insert(TeamMemberMove).values(
            team_member_id=member_id, move_id=set_move.move_id, slot=set_move.slot
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["team_member_id", "slot"], set_={"move_id": stmt.excluded.move_id}
        )
        db.execute(stmt)

    # smogon_sets.ability is free text (see docs/notes/pkmn-smogon-data-source.md) -
    # best-effort resolve it to a real, validated ability for this species now that
    # we have real ability data; silently skip if it doesn't resolve rather than error,
    # since the moves are the important part of applying a build.
    if smogon_set.ability is not None:
        ability_name = normalize_name(smogon_set.ability)
        ability = db.execute(select(Ability).where(Ability.name == ability_name)).scalar_one_or_none()
        if ability is not None:
            has_ability = db.execute(
                select(PokemonAbility).where(
                    PokemonAbility.pokemon_id == member.pokemon_id,
                    PokemonAbility.ability_id == ability.id,
                )
            ).scalar_one_or_none()
            if has_ability is not None:
                member.ability_id = ability.id

    # unlike ability, smogon_sets.nature is already a real, validated Nature value
    # (no per-species constraint to check - any Pokemon can have any nature).
    if smogon_set.nature is not None:
        member.nature = smogon_set.nature

    # like ability, item is free text with no per-species constraint to validate.
    if smogon_set.item is not None:
        member.held_item = smogon_set.item

    db.commit()

    db.refresh(member, attribute_names=["moves"])
    return member


@router.get("/{team_id}/coverage", response_model=CoverageResponse)
def get_coverage(team_id: int, db: Session = Depends(get_db)) -> CoverageResponse:
    team = _get_team_or_404(db, team_id)
    if not team.members:
        raise HTTPException(422, "Team has no members yet")

    weaknesses = shared_weaknesses(team_defensive_input(team))
    gaps = offensive_gaps(team_offensive_input(team))
    return CoverageResponse(defensive_weaknesses=weaknesses, offensive_gaps=gaps)


@router.get("/{team_id}/rating", response_model=TeamRatingResponse)
def get_rating(team_id: int, db: Session = Depends(get_db)) -> TeamRatingResponse:
    team = _get_team_or_404(db, team_id)
    if not team.members:
        raise HTTPException(422, "Team has no members yet")

    rating = rate_team(
        team_types=team_defensive_input(team),
        team_move_types=team_offensive_input(team),
        archetypes=team_archetype_input(team),
    )
    return TeamRatingResponse(
        overall_score=rating.overall_score,
        coverage_score=rating.coverage_score,
        diversity_score=rating.diversity_score,
        archetype_counts=rating.archetype_counts,
        notes=rating.notes,
    )


@router.get("/{team_id}/suggestions/defensive/{gap_type}", response_model=list[DefensiveSuggestionRead])
def suggest_defensive(team_id: int, gap_type: str, db: Session = Depends(get_db)) -> list[DefensiveSuggestionRead]:
    if gap_type not in TYPES:
        raise HTTPException(422, f"'{gap_type}' is not a valid type")

    team = _get_team_or_404(db, team_id)
    weaknesses = shared_weaknesses(team_defensive_input(team))
    if gap_type not in weaknesses:
        raise HTTPException(422, f"Team has no shared weakness to {gap_type} right now")

    other_gaps = [t for t in weaknesses if t != gap_type]
    exclude_ids = {m.pokemon_id for m in team.members}
    candidates = build_candidate_pool(db, exclude_ids)

    suggestions = rank_defensive_candidates(gap_type, other_gaps, candidates)
    return [
        DefensiveSuggestionRead(
            pokemon_id=s.candidate.id,
            name=s.candidate.name,
            multiplier=s.multiplier,
            bonus_gaps_covered=s.bonus_gaps_covered,
        )
        for s in suggestions[:MAX_SUGGESTIONS]
    ]


@router.get("/{team_id}/suggestions/offensive/{gap_type}", response_model=list[OffensiveSuggestionRead])
def suggest_offensive(team_id: int, gap_type: str, db: Session = Depends(get_db)) -> list[OffensiveSuggestionRead]:
    if gap_type not in TYPES:
        raise HTTPException(422, f"'{gap_type}' is not a valid type")

    team = _get_team_or_404(db, team_id)
    gaps = offensive_gaps(team_offensive_input(team))
    if gap_type not in gaps:
        raise HTTPException(422, f"Team has no offensive gap against {gap_type} right now")

    other_gaps = [t for t in gaps if t != gap_type]
    exclude_ids = {m.pokemon_id for m in team.members}
    candidates = build_candidate_pool(db, exclude_ids)

    suggestions = rank_offensive_candidates(gap_type, other_gaps, candidates)
    return [
        OffensiveSuggestionRead(
            pokemon_id=s.candidate.id, name=s.candidate.name, bonus_gaps_covered=s.bonus_gaps_covered
        )
        for s in suggestions[:MAX_SUGGESTIONS]
    ]
