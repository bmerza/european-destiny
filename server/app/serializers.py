"""Convert database rows into the JSON shapes defined in docs/API.md."""
from __future__ import annotations

import json
from typing import Any, Mapping

from .engine.economy import gdp_per_capita

TAX_KEYS = ("income_tax", "profit_tax", "vat", "customs", "excise", "collection_efficiency")
BUDGET_KEYS = ("education", "healthcare", "infrastructure", "energy", "research",
               "defense", "social", "administration", "debt_payment")


def _load(raw: str | None, default: Any) -> Any:
    try:
        return json.loads(raw) if raw else default
    except ValueError:
        return default


def country_summary(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "iso_code": row["iso_code"], "name": row["name"],
        "flag": row["flag"], "difficulty": row["difficulty"],
        "living_standard": round(row["living_standard"], 2),
        "gdp": round(row["gdp"], 2),
        "gdp_per_capita": round(gdp_per_capita(row["gdp"], row["population"]), 2),
        "inflation": round(row["inflation"], 2),
        "unemployment": round(row["unemployment"], 2),
        "population": round(row["population"], 3),
        "eu_member": bool(row["eu_member"]), "nato_member": bool(row["nato_member"]),
        "eurozone": bool(row["eurozone"]),
        "collapsed": bool(row["collapsed"]),
    }


def country_detail(row: Mapping[str, Any]) -> dict[str, Any]:
    result = country_summary(row)
    result.update({
        "debt_public": round(row["debt_public"], 2),
        "debt_external": round(row["debt_external"], 2),
        "treasury": round(row["treasury"], 2),
        "foreign_reserves": round(row["foreign_reserves"], 2),
        "stability": round(row["stability"], 2),
        "corruption": round(row["corruption"], 2),
        "credit_rating": row["credit_rating"],
        "tech_level": round(row["tech_level"], 2),
        "military_strength": round(row["military_strength"], 2),
        "energy_cost_index": round(row["energy_cost_index"], 2),
        "population_growth": row["population_growth"],
        "schengen": bool(row["schengen"]),
        "tax_policy": {k: row[k] for k in TAX_KEYS},
        "budget_policy": {k: row[k] for k in BUDGET_KEYS},
        "turn": row["turn"],
    })
    return result


def news_item(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "title": row["title"], "source": row["source"],
        "url": row["url"], "summary": row["summary"], "category": row["category"],
        "impact_type": row["impact_type"], "impact_strength": row["impact_strength"],
        "impact_duration": row["impact_duration"],
        "effects": _load(row["effects_json"], {}),
        "affected_countries": _load(row["affected_countries_json"], ["ALL"]),
        "published_at": row["published_at"], "is_real": bool(row["is_real"]),
        "turns_remaining": row["turns_remaining"], "applied": bool(row["applied"]),
    }


def eu_policy(row: Mapping[str, Any], votes: list[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    return {
        "id": row["id"], "title": row["title"], "type": row["type"],
        "description": row["description"],
        "effects": _load(row["effects_json"], {}),
        "target_countries": _load(row["target_countries_json"], ["ALL"]),
        "status": row["status"], "enacted_turn": row["enacted_turn"],
        "votes": [{"country_id": v["country_id"], "vote": v["vote"]} for v in (votes or [])],
    }


def event(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "country_id": row["country_id"], "type": row["type"],
        "title": row["title"], "description": row["description"],
        "turn": row["turn"], "created_at": row["created_at"],
    }


def opinion(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "country_id": row["country_id"], "topic": row["topic"],
        "opinion": row["opinion"], "created_at": row["created_at"],
    }


def history_point(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "turn": row["turn"], "date": row["date"],
        "gdp": round(row["gdp"], 2), "inflation": round(row["inflation"], 2),
        "unemployment": round(row["unemployment"], 2),
        "living_standard": round(row["living_standard"], 2),
        "population": round(row["population"], 3),
        "debt_public": round(row["debt_public"], 2),
        "treasury": round(row["treasury"], 2),
    }


def game_state(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"], "country_id": row["country_id"],
        "current_turn": row["current_turn"], "current_date": row["current_date"],
        "status": row["status"], "created_at": row["created_at"], "updated_at": row["updated_at"],
    }
