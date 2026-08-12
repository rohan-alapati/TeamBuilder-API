"""Server-rendered HTMX frontend - full CLI parity.

Lives in the same process as the JSON API (app/api/), unlike the CLI which is a
separate process talking HTTP (see docs/notes/cli-architecture.md for why that
matters there). These routes call the existing endpoint functions directly in
Python rather than looping back over HTTP, so there's no duplicated business logic.
Pick-lists (Pokemon/move/ability) use plain <select> dropdowns, not a JS
autocomplete widget - see docs/notes/htmx-server-rendering.md for why that's a
reasonable fit here.
"""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.pokemon import get_abilities, get_learnset, get_sets
from app.api.teams import (
    add_member,
    apply_set,
    assign_move,
    autofill_member_moves,
    create_team,
    delete_team,
    get_coverage,
    get_rating,
    get_team,
    list_teams,
    remove_member,
    suggest_defensive,
    suggest_offensive,
    update_member_details,
)
from app.coverage.natures import effective_stat
from app.models import Nature, Pokemon
from app.schemas import MoveAssignment, TeamCreate, TeamMemberCreate, TeamMemberDetailsUpdate

router = APIRouter(prefix="/ui", tags=["ui"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))
templates.env.globals["effective_stat"] = effective_stat


def _render(name: str, **context: object) -> str:
    return templates.env.get_template(name).render(**context)


def _coverage_oob_fragment(team_id: int, db: Session) -> str:
    """Re-render the coverage panel as an out-of-band fragment (see
    docs/notes/htmx-server-rendering.md) so any action that changes a team's moves
    or membership can refresh the coverage panel in the same response, without the
    panel needing a separate trigger of its own. Empty string if the team has no
    members left (get_coverage would 422 otherwise)."""
    team = get_team(team_id, db)
    if not team.members:
        return ""
    coverage = get_coverage(team_id, db)
    rating = get_rating(team_id, db)
    return _render("_coverage.html", team_id=team_id, coverage=coverage, rating=rating)


@router.get("", include_in_schema=False)
def ui_root() -> RedirectResponse:
    return RedirectResponse("/ui/teams")


@router.get("/teams", response_class=HTMLResponse)
def teams_list(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    teams = list_teams(db)
    return templates.TemplateResponse(request, "teams_list.html", {"teams": teams})


@router.post("/teams")
def create_team_ui(name: str = Form(...), db: Session = Depends(get_db)) -> RedirectResponse:
    team = create_team(TeamCreate(name=name), db)
    return RedirectResponse(f"/ui/teams/{team.id}", status_code=303)


@router.delete("/teams/{team_id}")
def delete_team_ui(team_id: int, db: Session = Depends(get_db)) -> Response:
    delete_team(team_id, db)
    response = Response(status_code=200)
    response.headers["HX-Redirect"] = "/ui/teams"
    return response


@router.get("/teams/{team_id}", response_class=HTMLResponse)
def team_detail(request: Request, team_id: int, db: Session = Depends(get_db)) -> HTMLResponse:
    team = get_team(team_id, db)
    all_pokemon = db.execute(select(Pokemon).order_by(Pokemon.name)).scalars().all()
    return templates.TemplateResponse(
        request, "team_detail.html", {"team": team, "all_pokemon": all_pokemon}
    )


@router.post("/teams/{team_id}/members")
def add_member_ui(
    team_id: int,
    pokemon_id: int = Form(...),
    slot: int = Form(...),
    nickname: str = Form(""),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    # Plain native form (no hx-post) - a full page navigation is exactly what we
    # want here, so a native 303 redirect handles it with no HTMX involvement.
    add_member(
        team_id, TeamMemberCreate(pokemon_id=pokemon_id, slot=slot, nickname=nickname or None), db
    )
    return RedirectResponse(f"/ui/teams/{team_id}", status_code=303)


@router.delete("/teams/{team_id}/members/{member_id}", response_class=HTMLResponse)
def remove_member_ui(team_id: int, member_id: int, db: Session = Depends(get_db)) -> HTMLResponse:
    remove_member(team_id, member_id, db)
    # hx-swap="delete" on the trigger ignores this body for the member card itself,
    # but HTMX still scans it for the OOB coverage fragment regardless.
    return HTMLResponse(_coverage_oob_fragment(team_id, db))


@router.get("/teams/{team_id}/members/{member_id}/edit", response_class=HTMLResponse)
def member_edit_forms(
    request: Request, team_id: int, member_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    team = get_team(team_id, db)
    member = next(m for m in team.members if m.id == member_id)
    learnset = get_learnset(member.pokemon_id, db)
    abilities = get_abilities(member.pokemon_id, db)
    return templates.TemplateResponse(
        request,
        "_member_edit.html",
        {"member": member, "learnset": learnset, "abilities": abilities, "natures": list(Nature)},
    )


@router.put("/teams/{team_id}/members/{member_id}/moves", response_class=HTMLResponse)
def assign_move_ui(
    team_id: int,
    member_id: int,
    move_id: int = Form(...),
    slot: int = Form(...),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    assign_move(team_id, member_id, MoveAssignment(move_id=move_id, slot=slot), db)
    team = get_team(team_id, db)
    member = next(m for m in team.members if m.id == member_id)
    html = _render("_member.html", member=member) + _coverage_oob_fragment(team_id, db)
    return HTMLResponse(html)


@router.patch("/teams/{team_id}/members/{member_id}", response_class=HTMLResponse)
def update_member_details_ui(
    request: Request,
    team_id: int,
    member_id: int,
    ability_id: str = Form(""),
    nature: str = Form(""),
    held_item: str = Form(""),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    payload = TeamMemberDetailsUpdate(
        ability_id=int(ability_id) if ability_id else None,
        nature=Nature(nature) if nature else None,
        held_item=held_item or None,
    )
    member = update_member_details(team_id, member_id, payload, db)
    return templates.TemplateResponse(request, "_member.html", {"member": member})


@router.post("/teams/{team_id}/members/{member_id}/moves/autofill", response_class=HTMLResponse)
def autofill_moves_ui(
    team_id: int, member_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    member = autofill_member_moves(team_id, member_id, db)
    html = _render("_member.html", member=member) + _coverage_oob_fragment(team_id, db)
    return HTMLResponse(html)


@router.get("/teams/{team_id}/members/{member_id}/builds", response_class=HTMLResponse)
def member_builds(
    request: Request, team_id: int, member_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    team = get_team(team_id, db)
    member = next(m for m in team.members if m.id == member_id)
    sets = get_sets(member.pokemon_id, db)
    return templates.TemplateResponse(
        request, "_builds.html", {"team_id": team_id, "member_id": member_id, "sets": sets}
    )


@router.post("/teams/{team_id}/members/{member_id}/apply-set/{set_id}", response_class=HTMLResponse)
def apply_set_ui(
    team_id: int, member_id: int, set_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    member = apply_set(team_id, member_id, set_id, db)
    html = _render("_member.html", member=member) + _coverage_oob_fragment(team_id, db)
    return HTMLResponse(html)


@router.get("/teams/{team_id}/coverage", response_class=HTMLResponse)
def coverage_ui(request: Request, team_id: int, db: Session = Depends(get_db)) -> HTMLResponse:
    coverage = get_coverage(team_id, db)
    rating = get_rating(team_id, db)
    return templates.TemplateResponse(
        request, "_coverage.html", {"team_id": team_id, "coverage": coverage, "rating": rating}
    )


@router.get("/teams/{team_id}/suggestions/{kind}/{gap_type}", response_class=HTMLResponse)
def suggestions_ui(
    request: Request, team_id: int, kind: str, gap_type: str, db: Session = Depends(get_db)
) -> HTMLResponse:
    if kind == "defensive":
        suggestions = suggest_defensive(team_id, gap_type, db)
    else:
        suggestions = suggest_offensive(team_id, gap_type, db)
    return templates.TemplateResponse(
        request, "_suggestions.html", {"kind": kind, "gap_type": gap_type, "suggestions": suggestions}
    )
