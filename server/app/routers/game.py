from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..models import NewGameRequest
from ..services import game_service

router = APIRouter(prefix="/api/game", tags=["game"])


@router.post("/new")
def new_game(payload: NewGameRequest):
    try:
        return game_service.new_game(payload.country_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc))


@router.get("/state")
def get_state():
    return game_service.get_game()


@router.post("/turn")
def advance_turn():
    try:
        return game_service.advance_turn()
    except ValueError as exc:
        raise HTTPException(400, str(exc))
