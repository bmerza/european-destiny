"""Balance bands and collapse conditions (see BALANCE.MD / GAME_VISION.md)."""
from __future__ import annotations

from typing import Any, Sequence

LIVING_BANDS = [
    (20, "Failed State"),
    (40, "Poor"),
    (60, "Developing"),
    (80, "Advanced"),
    (101, "Prosperous"),
]


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def living_standard_label(value: float) -> str:
    for upper, label in LIVING_BANDS:
        if value < upper:
            return label
    return "Prosperous"


def inflation_label(value: float) -> str:
    if value < 0:
        return "Deflation"
    if value <= 3:
        return "Ideal"
    if value < 10:
        return "Elevated"
    if value < 20:
        return "Problematic"
    return "Severe crisis"


def check_collapse(country: dict[str, Any], history: Sequence[dict[str, Any]]) -> list[str]:
    """Return the list of reasons the state has collapsed (empty = stable)."""
    reasons: list[str] = []
    if country["living_standard"] < 20:
        reasons.append("Living standard collapsed below 20")
    if country["stability"] < 15:
        reasons.append("Internal stability has disintegrated")
    if country["gdp"] > 0 and country["debt_public"] / country["gdp"] > 2.0:
        reasons.append("Public debt exceeds 200% of GDP")
    if country["inflation"] > 20 and len(history) >= 2 and all(
        h["inflation"] > 20 for h in history[-2:]
    ):
        reasons.append("Inflation above 20% for two consecutive quarters")
    if len(history) >= 1:
        prev = history[-1]["population"]
        if prev > 0 and (country["population"] - prev) / prev < -0.05:
            reasons.append("Mass emigration: population fell over 5% in one quarter")
    return reasons
