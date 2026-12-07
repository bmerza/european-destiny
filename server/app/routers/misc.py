from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from ..constants import RANKING_CATEGORIES
from ..models import DecisionCreate
from ..services import game_service

router = APIRouter(tags=["misc"])


@router.get("/api/decisions")
def list_decisions(country_id: Optional[int] = None):
    return game_service.get_decisions(country_id)


@router.post("/api/decisions")
def add_decision(payload: DecisionCreate):
    try:
        return game_service.add_decision(payload.country_id, payload.type, payload.effects or {}, payload.description)
    except LookupError as exc:
        raise HTTPException(404, str(exc))


@router.get("/api/events")
def list_events(country_id: Optional[int] = None):
    return game_service.get_events(country_id)


@router.get("/api/rankings")
def rankings(category: str = "living_standard", limit: int = Query(10, ge=1, le=50)):
    if category not in RANKING_CATEGORIES:
        raise HTTPException(400, f"Unknown ranking category. Choose from: {', '.join(RANKING_CATEGORIES)}")
    return game_service.get_rankings(category, limit)


@router.get("/api/dashboard")
def dashboard(country_id: Optional[int] = None):
    game = game_service.get_game()
    cid = country_id or game["country_id"]
    try:
        return game_service.get_dashboard(cid)
    except LookupError as exc:
        raise HTTPException(404, str(exc))
