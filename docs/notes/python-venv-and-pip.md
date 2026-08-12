# Python virtual environments and pip

## The problem this solves

Every Python *package* (a chunk of someone else's code you can `import`, like
`fastapi` or `sqlalchemy`) gets installed into a specific directory that Python
searches when you `import` something — normally something like
`/usr/lib/python3.13/site-packages` for the one Python interpreter installed
system-wide on your machine.

That's fine until you have two projects that need different, incompatible versions
of the same package — Project A needs `sqlalchemy==1.4`, Project B needs
`sqlalchemy==2.0`. If both installed into the same global `site-packages`, one of
them breaks. Multiply this across every project you'll ever work on and a single
shared package directory becomes unworkable.

## What a virtual environment actually is

A **virtual environment** is just a directory (`.venv/` in this project) containing:
- its own copy of (or symlink to) a Python interpreter
- its own empty `site-packages` directory

When you run `.venv/bin/python`, that interpreter looks for packages in `.venv/`'s
`site-packages`, not the system one. So `pip install fastapi` while "inside" this
venv installs it only there — completely invisible to any other project or the
system Python. That's the entire mechanism: no magic, just a different interpreter
binary pointed at a different, empty package directory.

`source .venv/bin/activate` doesn't do anything deep either — it just prepends
`.venv/bin` to your shell's `PATH`, so typing `python` or `pip` (unqualified) resolves
to the venv's copies instead of the system ones. That's why your prompt shows
`(.venv)` and why, once activated, plain `python` and `teambuilder` (this project's
installed CLI command) just work without the `.venv/bin/` prefix.

## What pip does

`pip` is the package installer. `pip install fastapi` does roughly:
1. Ask PyPI (the Python Package Index, pypi.org) for the `fastapi` package
2. Download it (and, recursively, everything *it* depends on)
3. Unpack it into the active environment's `site-packages`

`pip freeze` prints every package currently installed with its exact version, which is
how [requirements.txt](../../requirements.txt) was generated — a snapshot letting
anyone recreate an identical environment with `pip install -r requirements.txt`.

## Why this project uses plain venv, not Poetry

Poetry (a more featureful alternative that manages both the venv and a dependency
lockfile for you) was already installed on this machine but broken — its own CLI
entrypoint pointed at a Python environment where the `poetry` package itself wasn't
actually present. Plain `venv` + `pip` is more manual (no automatic lockfile) but has
zero moving parts beyond what's built into Python itself, which made it the faster
path to unblock rather than debugging a broken tool install.

## Further reading

- [Python docs: venv](https://docs.python.org/3/library/venv.html)
- [pip documentation](https://pip.pypa.io/en/stable/)
