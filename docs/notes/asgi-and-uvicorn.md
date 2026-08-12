# ASGI and uvicorn

**From:** milestone 4/CLI work — "what is uvicorn?"

## The concept

FastAPI is not a server. It's a Python object that implements **ASGI** (Asynchronous
Server Gateway Interface) — a small, standardized contract for "here's how you hand me
a request and get a response back." Something still has to do the actual network work:
bind a port, accept TCP connections, parse raw HTTP bytes, and write the response back
to the socket. That's **uvicorn**'s entire job.

This is the same division of labor as Flask/Django + gunicorn — framework defines
routes and logic, a separate process handles network I/O — except ASGI (vs. the older
WSGI standard those use) is async-native: it supports `await`, WebSockets, and
long-lived connections. That's the only reason `async def` endpoints work at all in
FastAPI.

## Why it matters here

When you run:
```bash
uvicorn app.main:app --reload
```
- `app.main:app` — import the module `app.main`, find the variable named `app`. That's
  the `FastAPI()` instance in [app/main.py](../../app/main.py), the actual ASGI-callable.
- `--reload` — uvicorn watches your source files and restarts the worker on change.
  This is why the running dev server kept picking up every edit (new routers, model
  relationships, schema changes) without ever being manually restarted.

## Further reading

- [ASGI spec](https://asgi.readthedocs.io/en/latest/)
- [uvicorn docs](https://www.uvicorn.org/)
