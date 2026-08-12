from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.abilities import router as abilities_router
from app.api.moves import router as moves_router
from app.api.pokemon import router as pokemon_router
from app.api.teams import router as teams_router
from app.web import router as web_router

app = FastAPI(title="teambuilder-api")
app.include_router(teams_router)
app.include_router(pokemon_router)
app.include_router(moves_router)
app.include_router(abilities_router)
app.include_router(web_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse("/ui/teams")
