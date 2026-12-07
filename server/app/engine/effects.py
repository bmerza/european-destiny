"""Normalisation and aggregation of news / EU effects.

Effects are signed numbers keyed by the vocabulary in ``constants.EFFECT_KEYS``.
This module is the single place where active effects are gathered for a country.
"""
from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from ..constants import DURATION_TURNS, EFFECT_KEYS
from ..db import db


def normalise(raw: dict[str, Any] | None) -> dict[str, float]:
    """Keep only known numeric effect keys."""
    out: dict[str, float] = {}
    for key, value in (raw or {}).items():
        if key in EFFECT_KEYS:
            try:
                out[key] = float(value)
            except (TypeError, ValueError):
                continue
    return out


def scale(raw: dict[str, Any] | None, strength: float) -> dict[str, float]:
    """Scale effects by an impact strength factor (0..1+)."""
    return {k: round(v * strength, 4) for k, v in normalise(raw).items()}


def _targets(raw: str | None) -> list[str]:
    try:
        value = json.loads(raw or "[]")
        return [str(x).upper() for x in value]
    except (ValueError, TypeError):
        return ["ALL"]


def applies_to(targets: list[str], iso: str) -> bool:
    return "ALL" in targets or iso.upper() in targets


def active_effects(country_iso: str, eu_member: bool = True) -> tuple[dict[str, float], list[dict[str, Any]]]:
    """Return (aggregated effects, list of contributing sources) for a country.

    Active news: applied stories whose duration has not expired.
    Active EU policy: every enacted policy targeting the country (general EU
    policies only bind member states).
    """
    totals: dict[str, float] = defaultdict(float)
    sources: list[dict[str, Any]] = []

    news_rows = db.fetchall(
        "SELECT id, title, source, category, effects_json, affected_countries_json,"
        " impact_strength, impact_duration FROM news"
        " WHERE applied = 1 AND (turns_remaining IS NULL OR turns_remaining > 0)"
    )
    for row in news_rows:
        if not applies_to(_targets(row["affected_countries_json"]), country_iso):
            continue
        eff = normalise(json.loads(row["effects_json"] or "{}"))
        for k, v in eff.items():
            totals[k] += v
        sources.append({
            "kind": "news", "id": row["id"], "title": row["title"],
            "category": row["category"], "effects": eff,
        })

    eu_rows = db.fetchall(
        "SELECT id, title, type, effects_json, target_countries_json FROM eu_policies"
        " WHERE status = 'enacted'"
    )
    for row in eu_rows:
        targets = _targets(row["target_countries_json"])
        if not applies_to(targets, country_iso):
            continue
        if "ALL" in targets and not eu_member:
            continue
        eff = normalise(json.loads(row["effects_json"] or "{}"))
        for k, v in eff.items():
            totals[k] += v
        sources.append({
            "kind": "eu", "id": row["id"], "title": row["title"],
            "category": row["type"], "effects": eff,
        })

    return dict(totals), sources
