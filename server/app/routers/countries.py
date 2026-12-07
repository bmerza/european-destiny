from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..models import PolicyUpdate
from ..services import game_service

router = APIRouter(prefix="/api/countries", tags=["countries"])


@router.get("")
def list_countries():
    return game_service.list_countries()


@router.get("/{country_id}")
def get_country(country_id: int):
    country = game_service.get_country(country_id)
    if not country:
        raise HTTPException(404, "Country not found")
    return country


@router.get("/{country_id}/history")
def get_history(country_id: int):
    return game_service.get_history(country_id)


@router.put("/{country_id}/policies")
def update_policies(country_id: int, payload: PolicyUpdate):
    try:
        return game_service.update_policies(country_id, payload)
    except LookupError as exc:
        raise HTTPException(404, str(exc))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
