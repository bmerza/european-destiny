"""The standard turn pipeline (see GAME_DESIGN.md / GAME_VISION.md).

1. Collect taxes          5. Update indicators
2. Pay expenses           6. Generate AI events (narrative only)
3. Process EU effects     7. Player decisions (applied before next turn)
4. Process news           8. Record history, rankings, collapse check
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

from .. import config
from ..constants import DURATION_TURNS, RANKING_CATEGORIES
from ..db import db, utcnow
from ..services.ai_service import ai_service
from .balance import check_collapse, living_standard_label
from .economy import gdp_per_capita, simulate_quarter
from .effects import active_effects, applies_to


def _add_months(d: date, months: int) -> date:
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    # clamp day to end of target month
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    day = min(d.day, (next_month - timedelta(days=1)).day)
    return date(year, month, day)


def _apply_new_news(conn, iso: str, turn: int) -> int:
    """Mark unpublished stories as active and return how many affect this country."""
    rows = conn.execute(
        "SELECT id, affected_countries_json FROM news WHERE applied = 0"
    ).fetchall()
    affecting = 0
    for row in rows:
        try:
            targets = json.loads(row["affected_countries_json"] or "[]")
        except ValueError:
            targets = ["ALL"]
        if applies_to([str(t).upper() for t in targets], iso):
            affecting += 1
        conn.execute("UPDATE news SET applied = 1 WHERE id = ?", (row["id"],))
    return affecting


def _expire_news(conn) -> None:
    conn.execute(
        "UPDATE news SET turns_remaining = turns_remaining - 1"
        " WHERE applied = 1 AND turns_remaining IS NOT NULL AND turns_remaining > 0"
    )


def _simulate_ai_countries(conn, player_id: int, turn: int, game_date: str, now: str) -> None:
    """Advance every non-player state one quarter so the world stays alive.

    AI countries receive the same deterministic economic treatment (news/EU
    shocks, tax and budget policy) but no narrative events are generated for
    them — only the player gets AI storytelling, per AI_SYSTEM.md.
    """
    rows = conn.execute("SELECT * FROM countries WHERE id != ?", (player_id,)).fetchall()
    cols = ["population", "gdp", "debt_public", "inflation", "unemployment",
            "living_standard", "treasury", "stability", "tech_level",
            "military_strength", "energy_cost_index", "credit_rating"]
    for row in rows:
        c = dict(row)
        if c["collapsed"]:
            continue
        effects, _ = active_effects(c["iso_code"], bool(c["eu_member"]))
        result = simulate_quarter(c, effects)
        conn.execute(
            f"UPDATE countries SET {', '.join(f'{k}=?' for k in cols)}, turn=?, updated_at=? WHERE id=?",
            (*[result[k] for k in cols], turn + 1, now, c["id"]),
        )
        conn.execute(
            "INSERT OR REPLACE INTO country_history (country_id, turn, date, gdp, inflation, unemployment,"
            " living_standard, population, debt_public, treasury) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (c["id"], turn, game_date, result["gdp"], result["inflation"], result["unemployment"],
             result["living_standard"], result["population"], result["debt_public"], result["treasury"]),
        )


def _record_rankings(conn, turn: int, now: str) -> None:
    countries = [dict(r) for r in conn.execute("SELECT * FROM countries")]
    by_id = {c["id"]: c for c in countries}
    lower_is_better = {"debt_public"}
    for category in RANKING_CATEGORIES:
        def value_of(c: dict[str, Any]) -> float:
            if category == "gdp_per_capita":
                return gdp_per_capita(c["gdp"], c["population"])
            if category == "influence":
                return c["military_strength"] * 0.4 + c["tech_level"] * 0.3 + (25 if c["eu_member"] else 0)
            return float(c[category])

        ordered = sorted(countries, key=value_of, reverse=category not in lower_is_better)
        for rank, c in enumerate(ordered, start=1):
            conn.execute(
                "INSERT INTO ranking_snapshots (turn, category, country_id, value, rank, created_at)"
                " VALUES (?,?,?,?,?,?)",
                (turn, category, c["id"], round(value_of(c), 3), rank, now),
            )


def process_turn(country_id: int) -> dict[str, Any]:
    """Advance the active game by one quarter and return a turn report."""
    game = db.fetchone("SELECT * FROM game_state WHERE id = 1")
    if not game:
        raise ValueError("No active game. Start a game first.")
    country_row = db.fetchone("SELECT * FROM countries WHERE id = ?", (country_id,))
    if not country_row:
        raise ValueError(f"Country {country_id} not found.")
    country = dict(country_row)
    turn = game["current_turn"]
    now = utcnow()

    with db.transaction() as conn:
        # 3 + 4. Activate news and gather all active effects (EU + news).
        news_applied = _apply_new_news(conn, country["iso_code"], turn)
        effects, sources = active_effects(country["iso_code"], bool(country["eu_member"]))

        # 1 + 2 + 5. Economic simulation.
        result = simulate_quarter(country, effects)
        accounting = result["accounting"]

        # 6. AI-generated narrative events and advisor note (text only).
        event_payload = ai_service.generate_event(country, turn)
        conn.execute(
            "INSERT INTO events (country_id, type, title, description, turn, created_at) VALUES (?,?,?,?,?,?)",
            (country_id, event_payload["type"], event_payload["title"], event_payload["description"], turn, now),
        )
        opinion = ai_service.generate_advisor_opinion(country)
        conn.execute(
            "INSERT INTO advisor_opinions (country_id, topic, opinion, created_at) VALUES (?,?,?,?)",
            (country_id, opinion["topic"], opinion["opinion"], now),
        )

        # Persist updated country state.
        columns = ["population", "gdp", "debt_public", "inflation", "unemployment",
                   "living_standard", "treasury", "stability", "tech_level",
                   "military_strength", "energy_cost_index", "credit_rating"]
        values = [result[k] for k in columns]
        conn.execute(
            f"UPDATE countries SET {', '.join(f'{k}=?' for k in columns)}, turn=?, updated_at=? WHERE id=?",
            (*values, turn + 1, now, country_id),
        )

        # 8. History + accounting log.
        conn.execute(
            "INSERT OR REPLACE INTO country_history (country_id, turn, date, gdp, inflation, unemployment,"
            " living_standard, population, debt_public, treasury) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (country_id, turn, game["current_date"], result["gdp"], result["inflation"],
             result["unemployment"], result["living_standard"], result["population"],
             result["debt_public"], result["treasury"]),
        )
        conn.execute(
            "INSERT INTO turn_log (country_id, turn, revenue, expenses, balance, gdp_growth, news_applied, detail_json, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (country_id, turn, accounting["revenue"], accounting["expenses"], accounting["balance"],
             accounting["gdp_growth"], news_applied, json.dumps(accounting), now),
        )
        _simulate_ai_countries(conn, country_id, turn, game["current_date"], now)
        _record_rankings(conn, turn, now)

        # Collapse check against prior history.
        prior = [dict(r) for r in conn.execute(
            "SELECT * FROM country_history WHERE country_id=? AND turn < ? ORDER BY turn", (country_id, turn)
        )]
        reasons = check_collapse(result, prior)
        collapsed = bool(reasons)
        if collapsed:
            conn.execute("UPDATE countries SET collapsed=1 WHERE id=?", (country_id,))

        # Advance clock.
        next_date = _add_months(date.fromisoformat(game["current_date"]), 3).isoformat()
        status = "collapsed" if collapsed else "active"
        conn.execute(
            "UPDATE game_state SET current_turn=?, current_date=?, status=?, updated_at=? WHERE id=1",
            (turn + 1, next_date, status, now),
        )
        _expire_news(conn)

    messages = [
        f"Tax revenue: {accounting['revenue']:.1f}bn EUR · spending: {accounting['expenses']:.1f}bn EUR · balance: {accounting['balance']:+.1f}bn EUR.",
        f"GDP {accounting['gdp_growth']:+.2f}% · inflation {result['inflation']:.1f}% · unemployment {result['unemployment']:.1f}% · living standard {result['living_standard']:.1f} ({living_standard_label(result['living_standard'])}).",
        f"{news_applied} news item(s) and {len(sources)} active effect source(s) applied this quarter.",
    ]
    if reasons:
        messages.append("⚠ STATE COLLAPSE: " + "; ".join(reasons))

    return {
        "turn": turn,
        "date": game["current_date"],
        "country_id": country_id,
        "revenue": accounting["revenue"],
        "expenses": accounting["expenses"],
        "balance": accounting["balance"],
        "gdp_growth": accounting["gdp_growth"],
        "inflation": result["inflation"],
        "unemployment": result["unemployment"],
        "living_standard": result["living_standard"],
        "news_applied": news_applied,
        "messages": messages,
        "events": [{
            "id": 0, "country_id": country_id, "type": event_payload["type"],
            "title": event_payload["title"], "description": event_payload["description"],
            "turn": turn, "created_at": now,
        }],
        "collapse_reasons": reasons,
    }
