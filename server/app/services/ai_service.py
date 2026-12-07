"""AI narrative service.

BOUNDARY (see AI_SYSTEM.md): this service may generate events, advisor opinions
and diplomatic messages. It must NEVER modify the economy, the database, or
perform tax/GDP calculations. It receives a read-only country snapshot and
returns plain text/structured narrative only; the turn engine decides what to
persist. The default provider is a deterministic offline generator, with an
optional OpenAI-compatible backend via configuration.
"""
from __future__ import annotations

import hashlib
import json
import random
from typing import Any

from .. import config

_TOPICS = ("economy", "energy", "social stability", "EU relations", "public finances")

_EVENT_TEMPLATES = [
    {"type": "political", "title": "Coalition tensions surface over the budget",
     "description": "Opposition parties demand a revision of the spending plan, citing regional dissatisfaction."},
    {"type": "social", "title": "Public sector unions announce a week of strikes",
     "description": "Wage negotiations have stalled; transport and public services face disruption."},
    {"type": "diplomatic", "title": "Neighbouring states open talks on a new transit corridor",
     "description": "Officials signal that a cross-border agreement could reduce logistics costs."},
    {"type": "crisis", "title": "Regional bank reports mounting losses",
     "description": "Regulators monitor exposure as investors watch for contagion risks."},
    {"type": "election", "title": "Polling indicates a tight race ahead of local elections",
     "description": "Economic performance has become the dominant theme of the campaign."},
    {"type": "technology", "title": "Domestic startup cluster attracts foreign venture capital",
     "description": "A new innovation fund is expected to create skilled jobs over the next year."},
]


def _seeded(country: dict[str, Any], turn: int, salt: str) -> random.Random:
    seed = f"{country['iso_code']}:{turn}:{salt}".encode()
    return random.Random(int(hashlib.md5(seed).hexdigest()[:8], 16))


class AIService:
    def __init__(self) -> None:
        self.provider = config.AI_PROVIDER

    # -- public narrative API ------------------------------------------------
    def generate_event(self, country: dict[str, Any], turn: int) -> dict[str, str]:
        if self.provider == "openai":
            result = self._llm_event(country, turn)
            if result:
                return result
        rng = _seeded(country, turn, "event")
        template = dict(rng.choice(_EVENT_TEMPLATES))
        if country["inflation"] > 10:
            template = {
                "type": "crisis", "title": "Cost-of-living protests spread to major cities",
                "description": "Rising prices have triggered demonstrations and calls for emergency relief.",
            }
        elif country["living_standard"] < 30:
            template = {
                "type": "crisis", "title": "Emigration wave raises alarms",
                "description": "Record numbers of young citizens are leaving in search of opportunity abroad.",
            }
        return template

    def generate_advisor_opinion(self, country: dict[str, Any], topic: str | None = None) -> dict[str, str]:
        rng = _seeded(country, country["turn"], topic or "advisor")
        topic = topic or rng.choice(_TOPICS)
        if self.provider == "openai":
            text = self._llm_opinion(country, topic)
            if text:
                return {"topic": topic, "opinion": text}

        name = country["name"]
        if topic == "economy" or topic == "public finances":
            if country["debt_public"] / max(country["gdp"], 1) > 1.0:
                opinion = f"{name}'s debt burden is the central constraint. Prioritise primary balances before markets demand a premium."
            else:
                opinion = f"Growth is within reach for {name}; channel the budget toward infrastructure and research to compound gains."
        elif topic == "energy":
            opinion = ("Energy prices dominate the near-term outlook. Diversify supply and consider the EU common procurement mechanism."
                       if country["energy_cost_index"] > 105 else
                       "Energy costs are contained — a good moment to invest in resilience before the next shock.")
        elif topic == "social stability":
            opinion = (f"Living standards at {country['living_standard']:.0f} leave little room for error. Protect healthcare and social spending."
                       if country["living_standard"] < 55 else
                       "Social indicators are healthy. Sustained investment in education will keep mobility high.")
        else:
            opinion = (f"{name} should deepen EU cooperation to amplify its influence and access shared investment instruments.")
        return {"topic": topic, "opinion": opinion}

    def generate_diplomatic_message(self, country: dict[str, Any], partner: str) -> str:
        rng = _seeded(country, country["turn"], f"diplo:{partner}")
        return rng.choice([
            f"{country['name']} proposes a strengthened partnership with {partner} on trade and energy.",
            f"Diplomats from {country['name']} and {partner} will meet to discuss regional security.",
            f"{country['name']} expresses interest in a joint research initiative with {partner}.",
        ])

    # -- optional OpenAI-compatible backend ----------------------------------
    def _state_summary(self, country: dict[str, Any]) -> str:
        return (
            f"{country['name']}: GDP {country['gdp']:.0f}bn EUR, inflation {country['inflation']:.1f}%, "
            f"unemployment {country['unemployment']:.1f}%, living standard {country['living_standard']:.0f}/100, "
            f"debt/GDP {country['debt_public'] / max(country['gdp'], 1):.2f}, stability {country['stability']:.0f}/100."
        )

    def _call_llm(self, system: str, user: str) -> str | None:
        if not config.AI_API_KEY:
            return None
        try:
            import requests
            resp = requests.post(
                f"{config.AI_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {config.AI_API_KEY}", "Content-Type": "application/json"},
                json={"model": config.AI_MODEL,
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                      "temperature": 0.8, "max_tokens": 220},
                timeout=12,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            return None

    def _llm_event(self, country: dict[str, Any], turn: int) -> dict[str, str] | None:
        raw = self._call_llm(
            "You write short, plausible political news for a Europe simulation. "
            "Return ONLY JSON with keys type, title, description. Nothing else.",
            self._state_summary(country),
        )
        if not raw:
            return None
        try:
            data = json.loads(raw)
            return {"type": str(data["type"]), "title": str(data["title"]), "description": str(data["description"])}
        except (ValueError, KeyError):
            return None

    def _llm_opinion(self, country: dict[str, Any], topic: str) -> str | None:
        return self._call_llm(
            f"You are a concise economic adviser. Give one sentence of advice about {topic}. No markdown.",
            self._state_summary(country),
        )


ai_service = AIService()
