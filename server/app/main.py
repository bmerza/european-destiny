"""FastAPI application entry point."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .db import db
from .routers import countries, eu, game, misc, news

app = FastAPI(title=config.APP_NAME, version=config.APP_VERSION,
              description="A geopolitical and economic simulator of modern Europe.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(countries.router)
app.include_router(game.router)
app.include_router(news.router)
app.include_router(eu.router)
app.include_router(misc.router)


@app.on_event("startup")
def on_startup() -> None:
    db.init()


@app.get("/health", tags=["health"])
@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok", "name": config.APP_NAME, "version": config.APP_VERSION}


# Optionally serve a production build of the React app from web/dist.
_dist = config.BASE_DIR.parent.parent / "web" / "dist"
if _dist.is_dir():
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="spa")
else:
    @app.get("/", tags=["health"])
    def root():
        return health()
