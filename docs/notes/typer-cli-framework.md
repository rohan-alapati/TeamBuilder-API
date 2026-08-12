# typer, rich, and CLI frameworks

## What a CLI framework gives you

Without one, a command-line tool means hand-parsing `sys.argv` yourself — splitting
strings, converting `"7"` to `7`, writing your own `--help` text, deciding what
happens when a required argument is missing. A **CLI framework** does all of that for
you from a declaration of what the command needs, the same way FastAPI generates
routing/validation from type hints (see [fastapi-framework.md](fastapi-framework.md) —
this is deliberately the same idea applied to a terminal instead of HTTP).

## What typer specifically does

```python
@team_app.command("add-member")
def add_member(
    team_id: int,
    pokemon: str,
    slot: int = typer.Option(..., help="Slot 1-6"),
    nickname: str | None = typer.Option(None),
) -> None:
    ...
```

From this one function signature, `typer` (built on top of `click`, an older/lower-level
CLI library) derives: that `team_id` and `pokemon` are required positional arguments,
that `--slot` is a required named option, that `--nickname` is optional, that passing
a non-integer for `slot` should fail with a clear error, *and* generates
`--help` text for the command automatically — none of that is written by hand
anywhere in [cli/main.py](../../cli/main.py).

`typer.Typer()` sub-apps (`team_app`, `pokemon_app`, `move_app`) are how the
`teambuilder team add-member` / `teambuilder pokemon search` grouping structure is
built — each sub-app becomes a subcommand namespace under the main `app`.

## Shell tab-completion, for free

Every `teambuilder` command also exposes `--install-completion` and
`--show-completion` — these come from `typer`/`click`, not anything written in
[cli/main.py](../../cli/main.py). Tab-completion (`teambuilder team <TAB>` suggesting
`create`, `show`, `set-details`, ...) is a *shell* feature, not a Python one — bash/zsh/
fish each intercept Tab and consult a completion script registered for that command
name. Since `typer` already knows every subcommand and option from the `@app.command()`
signatures, it can generate that script automatically instead of you writing one by
hand per shell. `--install-completion` detects `$SHELL` and installs it (e.g. appends
to `~/.zshrc`); `--show-completion` just prints it instead, if you'd rather inspect or
install it yourself. Neither is required for the CLI to work - purely a convenience
layer on top.

## What `rich` adds on top

`typer`'s parsing/help-text generation is one concern; how output actually *looks* in
the terminal is another. `rich.table.Table` in [cli/main.py](../../cli/main.py)
(`team show`, `pokemon search`) is what renders the bordered tables you've been
seeing, and `console.print("[red]...[/red]")` is rich's markup for colored output —
both are purely about presentation, layered on top of typer's argument handling
rather than replacing it.

## Further reading

- [Typer documentation](https://typer.tiangolo.com/)
- [Rich documentation](https://rich.readthedocs.io/)
