from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query

from ..services import game_service

router = APIRouter(prefix="/api/news", tags=["news"])


@router.get("")
def list_news(category: Optional[str] = None, limit: int = Query(40, ge=1, le=200)):
    return game_service.get_news(category=category, limit=limit)


@router.post("/refresh")
def refresh_news():
    return game_service.refresh_news()
