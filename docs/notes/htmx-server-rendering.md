# HTMX and server-rendered HTML

## The problem this solves

A "normal" interactive web page either does a full page reload for every click
(old-school, clunky), or ships a JavaScript framework (React, Vue) that fetches JSON
and re-renders the DOM client-side — real power, but a real skill/tooling investment
(a build step, component state, a separate `npm` project alongside the Python one).

**HTMX** is a third option: a single `<script>` tag (no build step, no bundler), that
lets plain HTML attributes describe AJAX-style behavior. An element can say "when
clicked, send a request to this URL, and drop whatever HTML comes back into this
part of the page" — and the *server* is what generates that HTML, the same way it
already generates full pages. No JSON, no client-side templating, no separate
frontend language to learn.

## The actual mechanism

```html
<button
  hx-get="/ui/teams/6/members/12/builds"
  hx-target="#builds-12"
  hx-swap="innerHTML"
>View builds</button>
<div id="builds-12"></div>
```

- `hx-get` — on click, HTMX fires a GET to that URL (an ordinary HTTP request,
  visible in the network tab like any other).
- `hx-target="#builds-12"` — take the response and put it *there*, not wherever the
  button is.
- `hx-swap="innerHTML"` — replace the target's contents (vs `outerHTML`, which
  replaces the target element itself — used in
  [_builds.html](../../app/templates/_builds.html)'s "Apply" button so the *entire*
  member card, including its ability/nature/moves, gets replaced with the freshly
  rendered version after a build is applied).

The server side ([app/web.py](../../app/web.py)) is just an ordinary FastAPI route
that returns an HTML fragment instead of JSON — `Jinja2Templates` renders
[_member.html](../../app/templates/_member.html) or
[_builds.html](../../app/templates/_builds.html) (small, reusable template files,
the `_` prefix marking them as fragments rather than full pages) and that's the
entire response body.

## Three patterns, depending on the desired outcome

Not every form/button in this project uses `hx-*` attributes, and that's deliberate
- HTMX is for when you want to update *part* of the current page. When the actual
goal is a full page navigation, plain HTML already does that for free:

- **Plain native form, no `hx-*` at all** ([teams_list.html](../../app/templates/teams_list.html)'s
  create-team form, [team_detail.html](../../app/templates/team_detail.html)'s
  add-member form): a normal `<form method="post" action="...">`. The browser
  submits it, follows the server's 303 redirect, and loads a whole new page — all
  built-in browser behavior, no JavaScript involved, older than HTMX or even AJAX.
  Reaching for HTMX here would mean extra work just to reproduce what's already free,
  since landing on a new page *is* the desired outcome.
- **HTMX with a partial swap** (`hx-target` + `hx-swap`, e.g. "Remove" in
  [_member.html](../../app/templates/_member.html), using `hx-swap="delete"` to pull
  just that one member's card out of the current page): used when you want to update
  a *piece* of the current page without navigating away at all.
- **HTMX with `HX-Redirect`** (delete-team in [app/web.py](../../app/web.py)): HTML
  forms can only ever send GET or POST - never DELETE. `hx-delete` is what makes a
  real DELETE request possible in the first place. But the desired *outcome* there is
  still a full navigation (back to the teams list), so the response sets the
  `HX-Redirect` header, which tells HTMX "abandon your normal partial-swap behavior,
  just do a full browser navigation to this URL." Same end result as the plain-form
  cases, just reached from the other direction because the HTTP verb forced HTMX into
  the picture regardless.

Mixing these up is a real trap worth knowing about: an early draft used
`hx-target="body"` on the add-member form hoping HTMX would follow the redirect and
swap in the new page - but the redirect target is a *complete* HTML document
(`<html>`/`<head>`/`<body>` and all), and swapping that into `<body>`'s `innerHTML`
means nesting a full document one level too deep. The fix was realizing the desired
outcome was a full navigation, which meant HTMX wasn't the right tool for that form
at all - a plain form does it correctly by default.

## Why this fits here specifically

Milestone 4-5's JSON API already has all the real logic (validation, the
type-coverage engine, Smogon build application). These UI routes don't duplicate any
of that — [app/web.py](../../app/web.py) imports and calls the *exact same* endpoint
functions from `app/api/teams.py`/`app/api/pokemon.py` directly (in-process, not over
HTTP - see [cli-architecture.md](cli-architecture.md) for why the CLI, a genuinely
separate process, *does* go over HTTP while this doesn't), then hands the result to a
template instead of returning it as JSON. The template is the only new thing; the
business logic isn't touched or repeated.

## Further reading

- [htmx.org docs](https://htmx.org/docs/)
- [Jinja2 documentation](https://jinja.palletsprojects.com/)
