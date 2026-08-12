import httpx
import typer
from rich.console import Console
from rich.table import Table

BASE_URL = "http://localhost:8000"

app = typer.Typer(help="teambuilder CLI - build Pokemon teams and check type coverage")
team_app = typer.Typer(help="Manage teams")
pokemon_app = typer.Typer(help="Search Pokemon")
move_app = typer.Typer(help="Search moves")
app.add_typer(team_app, name="team")
app.add_typer(pokemon_app, name="pokemon")
app.add_typer(move_app, name="move")

console = Console()


def request(method: str, path: str, **kwargs: object) -> dict | list:
    try:
        response = httpx.request(method, f"{BASE_URL}{path}", timeout=10.0, **kwargs)
    except httpx.ConnectError:
        console.print("[red]Could not reach the API - is `uvicorn app.main:app` running?[/red]")
        raise typer.Exit(1) from None

    if response.status_code >= 400:
        console.print(f"[red]Error {response.status_code}: {response.json().get('detail')}[/red]")
        raise typer.Exit(1)
    return response.json()


def resolve_id(path: str, singular: str, identifier: str) -> int:
    """Accept either a raw id or a name to search for; disambiguate on exact match."""
    if identifier.isdigit():
        return int(identifier)

    results = request("GET", f"/{path}", params={"name": identifier})
    exact = [r for r in results if r["name"] == identifier.lower()]
    if exact:
        return exact[0]["id"]
    if len(results) == 1:
        return results[0]["id"]

    console.print(
        f"[red]'{identifier}' didn't match exactly one {singular} "
        f"- run `teambuilder {singular} search {identifier}` to find the id[/red]"
    )
    raise typer.Exit(1)


@team_app.command("create")
def create_team(name: str) -> None:
    team = request("POST", "/teams", json={"name": name})
    console.print(f"Created team [bold]{team['name']}[/bold] (id={team['id']})")


@team_app.command("list")
def list_teams() -> None:
    teams = request("GET", "/teams")
    table = Table("id", "name", "members")
    for t in teams:
        table.add_row(str(t["id"]), t["name"], str(len(t["members"])))
    console.print(table)


@team_app.command("show")
def show_team(team_id: int) -> None:
    team = request("GET", f"/teams/{team_id}")
    console.print(f"[bold]{team['name']}[/bold] (id={team['id']})")
    table = Table("member_id", "slot", "pokemon", "nickname", "ability", "nature", "item", "moves")
    for m in team["members"]:
        moves = ", ".join(mv["move"]["name"] for mv in m["moves"]) or "-"
        table.add_row(
            str(m["id"]),
            str(m["slot"]),
            m["pokemon"]["name"],
            m["nickname"] or "-",
            m["ability"]["name"] if m["ability"] else "-",
            m["nature"] or "-",
            m["held_item"] or "-",
            moves,
        )
    console.print(table)


@team_app.command("delete")
def delete_team(team_id: int) -> None:
    request("DELETE", f"/teams/{team_id}")
    console.print(f"Deleted team {team_id}")


@team_app.command("add-member")
def add_member(
    team_id: int,
    pokemon: str,
    slot: int = typer.Option(..., help="Slot 1-6"),
    nickname: str | None = typer.Option(None),
) -> None:
    pokemon_id = resolve_id("pokemon", "pokemon", pokemon)
    request(
        "POST",
        f"/teams/{team_id}/members",
        json={"pokemon_id": pokemon_id, "slot": slot, "nickname": nickname},
    )
    console.print(f"Added {pokemon} to slot {slot}")


@team_app.command("remove-member")
def remove_member(team_id: int, member_id: int) -> None:
    request("DELETE", f"/teams/{team_id}/members/{member_id}")
    console.print("Removed")


@team_app.command("set-move")
def set_move(
    team_id: int,
    member_id: int,
    move: str,
    slot: int = typer.Option(..., help="Move slot 1-4"),
) -> None:
    move_id = resolve_id("moves", "move", move)
    request("PUT", f"/teams/{team_id}/members/{member_id}/moves", json={"move_id": move_id, "slot": slot})
    console.print(f"Set move slot {slot} to {move}")


@team_app.command("autofill-moves")
def autofill_moves_cmd(team_id: int, member_id: int) -> None:
    before = request("GET", f"/teams/{team_id}")
    before_member = next(m for m in before["members"] if m["id"] == member_id)
    filled_slots_before = {mv["slot"] for mv in before_member["moves"]}

    member = request("POST", f"/teams/{team_id}/members/{member_id}/moves/autofill")
    new_moves = [mv for mv in member["moves"] if mv["slot"] not in filled_slots_before]

    if not new_moves:
        console.print("No moves added - no learnable move closes any of the team's current gaps.")
        return

    for mv in new_moves:
        console.print(f"Slot {mv['slot']}: {mv['move']['name']} ({mv['move']['type']['name']})")


@team_app.command("coverage")
def coverage(team_id: int) -> None:
    data = request("GET", f"/teams/{team_id}/coverage")

    console.print("[bold]Defensive weaknesses[/bold] (type: # members with no answer)")
    if data["defensive_weaknesses"]:
        for atk_type, count in data["defensive_weaknesses"].items():
            console.print(f"  {atk_type}: {count}")
    else:
        console.print("  none")

    console.print("[bold]Offensive gaps[/bold] (no super-effective move against)")
    console.print("  " + (", ".join(data["offensive_gaps"]) or "none"))


@team_app.command("rating")
def rating(team_id: int) -> None:
    data = request("GET", f"/teams/{team_id}/rating")

    console.print(f"[bold]Overall rating: {data['overall_score']}/100[/bold]")
    console.print(f"  Coverage: {data['coverage_score']}/100")
    console.print(f"  Diversity: {data['diversity_score']}/100")

    console.print("[bold]Archetypes[/bold]")
    for label, count in data["archetype_counts"].items():
        console.print(f"  {label}: {count}")

    if data["notes"]:
        console.print("[bold]Notes[/bold]")
        for note in data["notes"]:
            console.print(f"  - {note}")


@team_app.command("suggest-defense")
def suggest_defense(team_id: int, gap_type: str) -> None:
    results = request("GET", f"/teams/{team_id}/suggestions/defensive/{gap_type}")
    table = Table("pokemon_id", "name", "multiplier", "also fixes")
    for r in results:
        table.add_row(str(r["pokemon_id"]), r["name"], f"{r['multiplier']}x", str(r["bonus_gaps_covered"]))
    console.print(table)


@team_app.command("suggest-offense")
def suggest_offense(team_id: int, gap_type: str) -> None:
    results = request("GET", f"/teams/{team_id}/suggestions/offensive/{gap_type}")
    table = Table("pokemon_id", "name", "also fixes")
    for r in results:
        table.add_row(str(r["pokemon_id"]), r["name"], str(r["bonus_gaps_covered"]))
    console.print(table)


@team_app.command("apply-build")
def apply_build(team_id: int, member_id: int, set_id: int) -> None:
    member = request("POST", f"/teams/{team_id}/members/{member_id}/apply-set/{set_id}")
    console.print(f"Applied build {set_id} to {member['pokemon']['name']}:")
    for mv in member["moves"]:
        console.print(f"  Slot {mv['slot']}: {mv['move']['name']} ({mv['move']['type']['name']})")


@pokemon_app.command("search")
def search_pokemon(query: str) -> None:
    results = request("GET", "/pokemon", params={"name": query})
    table = Table("id", "name", "type")
    for p in results:
        types = p["primary_type"]["name"]
        if p["secondary_type"]:
            types += f"/{p['secondary_type']['name']}"
        table.add_row(str(p["id"]), p["name"], types)
    console.print(table)


@pokemon_app.command("builds")
def builds(pokemon: str) -> None:
    pokemon_id = resolve_id("pokemon", "pokemon", pokemon)
    results = request("GET", f"/pokemon/{pokemon_id}/sets")
    if not results:
        console.print("No builds available for this Pokemon.")
        return
    table = Table("set_id", "tier", "set name", "ability", "nature", "item", "moves")
    for s in results:
        moves = ", ".join(mv["move"]["name"] for mv in s["moves"])
        table.add_row(
            str(s["id"]),
            s["tier"],
            s["set_name"],
            s["ability"] or "-",
            s["nature"] or "-",
            s["item"] or "-",
            moves,
        )
    console.print(table)


@pokemon_app.command("abilities")
def abilities(pokemon: str) -> None:
    pokemon_id = resolve_id("pokemon", "pokemon", pokemon)
    results = request("GET", f"/pokemon/{pokemon_id}/abilities")
    table = Table("id", "name")
    for a in results:
        table.add_row(str(a["id"]), a["name"])
    console.print(table)


@team_app.command("set-details")
def set_details(
    team_id: int,
    member_id: int,
    ability: str = typer.Option(None, help="Ability name or id"),
    nature: str = typer.Option(None, help="e.g. adamant, modest, timid"),
    item: str = typer.Option(None, help="Held item name"),
) -> None:
    payload: dict[str, object] = {}
    if ability is not None:
        payload["ability_id"] = resolve_id("abilities", "ability", ability)
    if nature is not None:
        payload["nature"] = nature.lower()
    if item is not None:
        payload["held_item"] = item

    if not payload:
        console.print("[red]Provide at least one of --ability, --nature, --item[/red]")
        raise typer.Exit(1)

    member = request("PATCH", f"/teams/{team_id}/members/{member_id}", json=payload)
    console.print(f"Updated {member['pokemon']['name']}:")
    console.print(f"  ability: {member['ability']['name'] if member['ability'] else '-'}")
    console.print(f"  nature: {member['nature'] or '-'}")
    console.print(f"  held item: {member['held_item'] or '-'}")


@move_app.command("search")
def search_move(query: str) -> None:
    results = request("GET", "/moves", params={"name": query})
    table = Table("id", "name", "type")
    for m in results:
        table.add_row(str(m["id"]), m["name"], m["type"]["name"])
    console.print(table)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
