"""News integration: real RSS ingestion + transparent impact mapping.

The classifier and impact rules are deliberately simple and auditable. When the
network is unavailable, simulated stories are generated so the simulation
remains fully playable offline. Every story is persisted with machine-readable
effects for the economic engine.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

from .. import config
from ..constants import CATEGORIES, DURATION_TURNS
from ..db import db, utcnow
from ..engine.effects import scale

_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "energy": ("energy", "gas", "oil", "electricity", "power grid", "nuclear", "renewable", "lng"),
    "economy": ("economy", "gdp", "inflation", "interest rate", "central bank", "recession", "tax", "budget", "euro"),
    "military": ("military", "army", "defence", "defense", "war", "troops", "nato", "weapons"),
    "technology": ("technology", "tech", "ai", "chip", "semiconductor", "startup", "innovation", "battery"),
    "healthcare": ("health", "hospital", "pandemic", "vaccine", "medicine", "doctor"),
    "climate": ("climate", "carbon", "emissions", "flood", "drought", "heatwave", "green deal"),
    "politics": ("election", "government", "parliament", "commission", "sanction", "policy", "vote", "president"),
    "trade": ("trade", "export", "import", "tariff", "customs", "supply chain", "agreement"),
    "migration": ("migration", "migrants", "refugee", "border", "asylum"),
}

# (regex, impact_type, base effects, duration)
_IMPACT_RULES: list[tuple[str, str, dict[str, float], str]] = [
    (r"gas (price|prices)|gas prices|natural gas", "price_shock", {"energy_cost": 18, "inflation": 0.9, "living_standard": -1.5}, "yearly"),
    (r"oil (price|prices)|crude", "price_shock", {"energy_cost": 12, "inflation": 0.6, "living_standard": -1.0}, "yearly"),
    (r"recession|downturn|economic slowdown", "recession", {"gdp_growth": -0.7, "unemployment": 0.6, "living_standard": -1.2}, "yearly"),
    (r"interest rate|rate hike|rates rise", "monetary", {"inflation": -0.4, "gdp_growth": -0.2}, "quarterly"),
    (r"inflation|consumer prices", "monetary", {"inflation": 0.8, "living_standard": -0.6}, "quarterly"),
    (r"breakthrough|innovation|new chip|ai |artificial intelligence", "productivity", {"tech_level": 2.5, "gdp_growth": 0.25}, "yearly"),
    (r"subsid|funding|eu funds|grant", "subsidy", {"subsidy": 5.0, "gdp_growth": 0.2}, "yearly"),
    (r"sanction|embargo", "sanction", {"gdp_growth": -0.3, "stability": -1.0}, "quarterly"),
    (r"war|invasion|conflict|attack|missile", "geopolitical", {"stability": -3.0, "military_strength": 2.0, "energy_cost": 5.0}, "yearly"),
    (r"flood|earthquake|wildfire|disaster|heatwave|drought", "disaster", {"gdp": -0.6, "living_standard": -1.2, "energy_cost": 3.0}, "temporary"),
    (r"migrant|refugee|asylum|border crossing", "migration", {"population": 0.3, "stability": -0.8}, "yearly"),
    (r"unemployment|job losses|layoffs", "labour", {"unemployment": 0.6, "living_standard": -0.8}, "quarterly"),
    (r"trade deal|tariff|export boom|supply chain", "trade", {"gdp_growth": 0.3}, "quarterly"),
    (r"pandemic|virus|outbreak|hospital", "health", {"living_standard": -1.2, "population": -0.1}, "quarterly"),
]

_SIMULATED = [
    {"title": "Global energy benchmarks climb on supply concerns",
     "summary": "Traders price in tighter supply as storage drawdowns accelerate across the continent.",
     "category": "energy", "effects": {"energy_cost": 14, "inflation": 0.7, "living_standard": -1.2}, "type": "price_shock", "duration": "yearly"},
    {"title": "EU ministers agree on a new cohesion investment package",
     "summary": "The package targets infrastructure and digital capacity in less-developed regions.",
     "category": "economy", "effects": {"subsidy": 9.0, "gdp_growth": 0.35, "living_standard": 0.8}, "type": "subsidy", "duration": "yearly"},
    {"title": "Central bank holds rates, flags upside inflation risks",
     "summary": "Policymakers emphasise data dependence and vigilance on energy pass-through.",
     "category": "economy", "effects": {"inflation": 0.4}, "type": "monetary", "duration": "quarterly"},
    {"title": "Semiconductor plant announces major capacity expansion",
     "summary": "The investment is expected to strengthen the continent's strategic autonomy.",
     "category": "technology", "effects": {"tech_level": 3.0, "gdp_growth": 0.3}, "type": "productivity", "duration": "yearly"},
    {"title": "Drought stresses agricultural output across southern Europe",
     "summary": "Harvest forecasts are revised lower, raising food price concerns.",
     "category": "climate", "effects": {"gdp": -0.4, "inflation": 0.5, "living_standard": -0.8}, "type": "disaster", "duration": "temporary"},
    {"title": "Regional security talks stall over new sanctions",
     "summary": "Diplomatic efforts continue while trade exposure is reassessed by investors.",
     "category": "politics", "effects": {"stability": -1.5, "gdp_growth": -0.2}, "type": "sanction", "duration": "quarterly"},
]


def _strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def classify(text: str) -> str:
    low = text.lower()
    best, best_hits = "economy", 0
    for category, keywords in _CATEGORY_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in low)
        if hits > best_hits:
            best, best_hits = category, hits
    return best if best in CATEGORIES else "economy"


def derive_effects(text: str, strength: float) -> tuple[str, dict[str, float], str]:
    """Return (impact_type, scaled effects, duration) inferred from the text."""
    low = text.lower()
    effects: dict[str, float] = {}
    impact_type = "general"
    duration = "temporary"
    for pattern, itype, base, dur in _IMPACT_RULES:
        if re.search(pattern, low):
            impact_type = itype
            duration = dur
            for k, v in base.items():
                effects[k] = effects.get(k, 0.0) + v
    if re.search(r"long[- ]term|structural|multiyear|multi-year", low):
        duration = "yearly"
    return impact_type, scale(effects, strength), duration


def _impact_strength(text: str) -> float:
    low = text.lower()
    strength = 0.5
    for word, bump in (("surge", 0.25), ("soar", 0.25), ("record", 0.2),
                       ("sharp", 0.2), ("major", 0.15), ("crisis", 0.25)):
        if word in low:
            strength += bump
    for word in ("slight", "modest", "marginal"):
        if word in low:
            strength -= 0.15
    return min(1.0, max(0.2, strength))


def _published_at(raw: str | None) -> str:
    if raw:
        try:
            return parsedate_to_datetime(raw).astimezone(timezone.utc).isoformat(timespec="seconds")
        except (TypeError, ValueError):
            pass
    return utcnow()


def fetch_real_news() -> list[dict[str, Any]]:
    """Fetch and normalise stories from configured RSS feeds. Never raises."""
    items: list[dict[str, Any]] = []
    try:
        import requests
    except ImportError:
        return items

    for url in config.NEWS_FEEDS:
        try:
            resp = requests.get(url, timeout=config.NEWS_FETCH_TIMEOUT,
                                headers={"User-Agent": "EuropeanDestiny/1.0 (+simulator)"})
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            for item in root.findall(".//item")[:8]:
                title = _strip_html(item.findtext("title") or "")
                if not title:
                    continue
                summary = _strip_html(item.findtext("description") or "")[:400]
                text = f"{title}. {summary}"
                strength = _impact_strength(text)
                itype, effects, duration = derive_effects(text, strength)
                items.append({
                    "title": title[:240], "source": "Live RSS",
                    "url": (item.findtext("link") or "").strip(),
                    "summary": summary, "category": classify(text),
                    "impact_type": itype, "impact_strength": strength,
                    "impact_duration": duration, "effects": effects,
                    "affected_countries": ["ALL"],
                    "published_at": _published_at(item.findtext("pubDate")),
                    "is_real": 1,
                })
        except Exception:
            continue
    return items


def simulated_news(count: int = 3) -> list[dict[str, Any]]:
    """Generate a few deterministic simulated stories for offline play."""
    import random
    picks = random.sample(_SIMULATED, min(count, len(_SIMULATED)))
    now = utcnow()
    out = []
    for story in picks:
        strength = _impact_strength(story["title"] + " " + story["summary"])
        out.append({
            "title": story["title"], "source": "Simulated Wire", "url": "",
            "summary": story["summary"], "category": story["category"],
            "impact_type": story["type"], "impact_strength": strength,
            "impact_duration": story["duration"],
            "effects": scale(story["effects"], strength),
            "affected_countries": ["ALL"], "published_at": now, "is_real": 0,
        })
    return out


def refresh_news() -> dict[str, int]:
    """Fetch real news, top up with simulated stories, persist, and report counts."""
    real = fetch_real_news()
    stories = real if len(real) >= 3 else real + simulated_news(4 - len(real))
    turn = db.fetchone("SELECT current_turn FROM game_state WHERE id=1")["current_turn"]
    inserted = 0
    with db.transaction() as conn:
        for s in stories:
            conn.execute(
                "INSERT INTO news (title, source, url, summary, category, impact_type, impact_strength,"
                " impact_duration, effects_json, affected_countries_json, published_at, is_real, applied, turns_remaining, turn_created)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)",
                (s["title"], s["source"], s["url"], s["summary"], s["category"],
                 s["impact_type"], s["impact_strength"], s["impact_duration"],
                 json.dumps(s["effects"]), json.dumps(s["affected_countries"]),
                 s["published_at"], s["is_real"], DURATION_TURNS[s["impact_duration"]], turn),
            )
            inserted += 1
    return {"fetched": len(stories), "inserted": inserted, "real": len(real)}
