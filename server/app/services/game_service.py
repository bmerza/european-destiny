"""Orchestration used by the API routers."""
from __future__ import annotations

import json
from typing import Any

from .. import config, seed_data
from ..constants import DURATION_TURNS
from ..db import db, utcnow
from ..engine.balance import check_collapse
from ..engine.turn import process_turn
from ..models import PolicyUpdate
from ..serializers import (country_detail, country_summary, eu_policy, event,
                           game_state, history_point, news_item, opinion)
from . import news_service
from .ai_service import ai_service

TAX_KEYS = ("income_tax", "profit_tax", "vat", "customs", "excise", "collection_efficiency")
BUDGET_KEYS = ("education", "healthcare", "infrastructure", "energy", "research",
               "defense", "social", "administration", "debt_payment")


def list_countries() -> list[dict[str, Any]]:
    return [country_summary(r) for r in db.fetchall("SELECT * FROM countries ORDER BY name")]


def get_country(country_id: int) -> dict[str, Any] | None:
    row = db.fetchone("SELECT * FROM countries WHERE id=?", (country_id,))
    return country_detail(row) if row else None


def get_history(country_id: int) -> list[dict[str, Any]]:
    rows = db.fetchall(
        "SELECT * FROM country_history WHERE country_id=? ORDER BY turn", (country_id,)
    )
    return [history_point(r) for r in rows]


def get_game() -> dict[str, Any]:
    return game_state(db.fetchone("SELECT * FROM game_state WHERE id=1"))


def get_news(category: str | None = None, limit: int = 40) -> list[dict[str, Any]]:
    if category:
        rows = db.fetchall(
            "SELECT * FROM news WHERE category=? ORDER BY turn_created DESC, id DESC LIMIT ?",
            (category, limit),
        )
    else:
        rows = db.fetchall("SELECT * FROM news ORDER BY turn_created DESC, id DESC LIMIT ?", (limit,))
    return [news_item(r) for r in rows]


def get_eu_policies() -> list[dict[str, Any]]:
    rows = db.fetchall("SELECT * FROM eu_policies ORDER BY id")
    out = []
    for row in rows:
        votes = db.fetchall("SELECT country_id, vote FROM eu_votes WHERE policy_id=?", (row["id"],))
        out.append(eu_policy(row, votes))
    return out


def get_decisions(country_id: int | None = None) -> list[dict[str, Any]]:
    if country_id:
        rows = db.fetchall("SELECT * FROM player_decisions WHERE country_id=? ORDER BY id DESC", (country_id,))
    else:
        rows = db.fetchall("SELECT * FROM player_decisions ORDER BY id DESC")
    return [{
        "id": r["id"], "country_id": r["country_id"], "type": r["type"],
        "effects": json.loads(r["effects_json"] or "{}"), "description": r["description"],
        "turn": r["turn"], "applied": bool(r["applied"]), "created_at": r["created_at"],
    } for r in rows]


def get_events(country_id: int | None = None) -> list[dict[str, Any]]:
    if country_id:
        rows = db.fetchall("SELECT * FROM events WHERE country_id=? ORDER BY turn DESC, id DESC", (country_id,))
    else:
        rows = db.fetchall("SELECT * FROM events ORDER BY turn DESC, id DESC LIMIT 100")
    return [event(r) for r in rows]


def get_opinions(country_id: int) -> list[dict[str, Any]]:
    rows = db.fetchall(
        "SELECT * FROM advisor_opinions WHERE country_id=? ORDER BY id DESC LIMIT 8", (country_id,)
    )
    return [opinion(r) for r in rows]


def get_rankings(category: str = "living_standard", limit: int = 10) -> list[dict[str, Any]]:
    rows = db.fetchall(
        "SELECT r.rank, r.country_id, c.name AS country_name, r.value"
        " FROM ranking_snapshots r JOIN countries c ON c.id=r.country_id"
        " WHERE r.turn=(SELECT MAX(turn) FROM ranking_snapshots WHERE category=?) AND r.category=?"
        " ORDER BY r.rank LIMIT ?",
        (category, category, limit),
    )
    return [{
        "rank": r["rank"], "country_id": r["country_id"],
        "country_name": r["country_name"], "category": category, "value": r["value"],
    } for r in rows]


def collapse_status(country_id: int) -> dict[str, Any]:
    row = db.fetchone("SELECT * FROM countries WHERE id=?", (country_id,))
    history = [dict(h) for h in db.fetchall(
        "SELECT * FROM country_history WHERE country_id=? ORDER BY turn", (country_id,)
    )]
    reasons = check_collapse(dict(row), history) if row else []
    return {"collapsed": bool(reasons), "reasons": reasons}


def latest_turn(country_id: int) -> dict[str, Any] | None:
    row = db.fetchone(
        "SELECT * FROM turn_log WHERE country_id=? ORDER BY turn DESC LIMIT 1", (country_id,)
    )
    if not row:
        return None
    detail = json.loads(row["detail_json"] or "{}")
    hist = db.fetchone(
        "SELECT * FROM country_history WHERE country_id=? AND turn=?", (country_id, row["turn"])
    )
    events = [event(e) for e in db.fetchall(
        "SELECT * FROM events WHERE country_id=? AND turn=? ORDER BY id", (country_id, row["turn"])
    )]
    return {
        "turn": row["turn"], "date": hist["date"] if hist else "", "country_id": country_id,
        "revenue": row["revenue"], "expenses": row["expenses"], "balance": row["balance"],
        "gdp_growth": row["gdp_growth"],
        "inflation": hist["inflation"] if hist else 0.0,
        "unemployment": hist["unemployment"] if hist else 0.0,
        "living_standard": hist["living_standard"] if hist else 0.0,
        "news_applied": row["news_applied"],
        "messages": [
            f"Tax revenue {row['revenue']:.1f}bn · spending {row['expenses']:.1f}bn · balance {row['balance']:+.1f}bn.",
            f"GDP {row['gdp_growth']:+.2f}% · {row['news_applied']} news item(s) applied.",
        ],
        "events": events,
        "detail": detail,
    }


def get_dashboard(country_id: int) -> dict[str, Any]:
    country = get_country(country_id)
    if not country:
        raise LookupError(f"Country {country_id} not found")
    game = get_game()
    # If the active game is for a different country, mirror the requested one for display.
    return {
        "country": country,
        "history": get_history(country_id),
        "latest_turn": latest_turn(country_id),
        "news": get_news(limit=25),
        "events": get_events(country_id)[:8],
        "rankings": get_rankings("living_standard", 10),
        "eu_policies": get_eu_policies(),
        "advisor": get_opinions(country_id),
        "collapse_status": collapse_status(country_id),
        "game": game,
    }


def new_game(country_id: int) -> dict[str, Any]:
    """Reset the simulation and start a fresh game as ``country_id``."""
    row = db.fetchone("SELECT iso_code FROM countries WHERE id=?", (country_id,))
    if not row:
        raise LookupError(f"Country {country_id} not found")
    seed = next((s for s in seed_data.country_rows() if s["iso_code"] == row["iso_code"]), None)
    if not seed:
        raise LookupError("Seed data missing for this country")

    now = utcnow()
    with db.transaction() as conn:
        numeric = ["population", "gdp", "debt_public", "debt_external", "inflation",
                   "unemployment", "living_standard", "treasury", "foreign_reserves",
                   "stability", "corruption", "tech_level", "military_strength",
                   "energy_cost_index", "population_growth", "credit_rating"]
        sets = ", ".join(f"{k}=?" for k in numeric)
        seed_by_iso = {s["iso_code"]: s for s in seed_data.country_rows()}
        for c in conn.execute("SELECT id, iso_code FROM countries").fetchall():
            s = seed_by_iso[c["iso_code"]]
            conn.execute(f"UPDATE countries SET {sets}, turn=1, collapsed=0, updated_at=? WHERE id=?",
                         (*[s[k] for k in numeric], now, c["id"]))
        for table in ("country_history", "turn_log", "events", "advisor_opinions", "player_decisions", "ranking_snapshots"):
            conn.execute(f"DELETE FROM {table}")

        # Reset news so fresh stories are applied next turn.
        conn.execute("UPDATE news SET applied=0")
        for n in conn.execute("SELECT id, impact_duration FROM news").fetchall():
            conn.execute("UPDATE news SET turns_remaining=? WHERE id=?",
                         (DURATION_TURNS[n["impact_duration"]], n["id"]))

        # Reset the EU docket to its seed state.
        conn.execute("DELETE FROM eu_votes")
        conn.execute("DELETE FROM eu_policies")
        for pol in seed_data.INITIAL_EU_POLICIES:
            conn.execute(
                "INSERT INTO eu_policies (title,type,description,effects_json,target_countries_json,status,enacted_turn,created_at)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (pol["title"], pol["type"], pol["description"], json.dumps(pol["effects"]),
                 json.dumps(pol["target_countries"]), pol["status"],
                 1 if pol["status"] == "enacted" else None, now),
            )

        conn.execute(
            "UPDATE game_state SET country_id=?, current_turn=1, current_date=?, status='active', updated_at=? WHERE id=1",
            (country_id, config.START_DATE, now),
        )

    # Seed initial advisor notes (narrative only).
    fresh = dict(db.fetchone("SELECT * FROM countries WHERE id=?", (country_id,)))
    for topic in ("economy", "social stability"):
        op = ai_service.generate_advisor_opinion(fresh, topic)
        db.execute("INSERT INTO advisor_opinions (country_id,topic,opinion,created_at) VALUES (?,?,?,?)",
                   (country_id, op["topic"], op["opinion"], now))

    return get_game()


def update_policies(country_id: int, payload: PolicyUpdate) -> dict[str, Any]:
    row = db.fetchone("SELECT * FROM countries WHERE id=?", (country_id,))
    if not row:
        raise LookupError(f"Country {country_id} not found")
    updates: dict[str, float] = {}
    if payload.tax_policy:
        for key in TAX_KEYS:
            value = getattr(payload.tax_policy, key)
            if value is not None:
                if value < 0 or value > 100:
                    raise ValueError(f"{key} must be between 0 and 100")
                updates[key] = value
    if payload.budget_policy:
        merged = {key: row[key] for key in BUDGET_KEYS}
        for key in BUDGET_KEYS:
            value = getattr(payload.budget_policy, key)
            if value is not None:
                if value < 0 or value > 100:
                    raise ValueError(f"{key} must be between 0 and 100")
                merged[key] = value
        total = sum(merged.values())
        if abs(total - 100.0) > 0.01:
            raise ValueError(f"Budget shares must total 100 (got {total:.2f})")
        updates.update(merged)

    if updates:
        sets = ", ".join(f"{k}=?" for k in updates)
        with db.transaction() as conn:
            conn.execute(f"UPDATE countries SET {sets}, updated_at=? WHERE id=?",
                         (*updates.values(), utcnow(), country_id))
            conn.execute(
                "INSERT INTO player_decisions (country_id,type,effects_json,description,turn,applied,created_at)"
                " VALUES (?,?,?,?,?,1,?)",
                (country_id, "policy", json.dumps(updates), "Tax/budget policy adjustment",
                 db.fetchone("SELECT turn FROM countries WHERE id=?", (country_id,))["turn"], utcnow()),
            )
    return get_country(country_id)


def add_decision(country_id: int, dtype: str, effects: dict[str, float], description: str) -> dict[str, Any]:
    if not db.fetchone("SELECT 1 FROM countries WHERE id=?", (country_id,)):
        raise LookupError(f"Country {country_id} not found")
    turn = db.fetchone("SELECT turn FROM countries WHERE id=?", (country_id,))["turn"]
    cur = db.execute(
        "INSERT INTO player_decisions (country_id,type,effects_json,description,turn,applied,created_at)"
        " VALUES (?,?,?,?,?,1,?)",
        (country_id, dtype, json.dumps(effects), description, turn, utcnow()),
    )
    return {"id": cur.lastrowid, "country_id": country_id, "type": dtype,
            "effects": effects, "description": description, "turn": turn,
            "applied": True, "created_at": utcnow()}


def advance_turn(country_id: int | None = None) -> dict[str, Any]:
    game = get_game()
    cid = country_id or game["country_id"]
    return process_turn(cid)


def refresh_news() -> dict[str, int]:
    return news_service.refresh_news()
