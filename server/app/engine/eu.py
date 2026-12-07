"""EU decision helpers: weighted voting for commission proposals."""
from __future__ import annotations

from typing import Any, Sequence


def voting_weight(country: dict[str, Any]) -> float:
    """Rough approximation of a member state's Council voting weight."""
    return 1.0 + (country["population"] / 10.0) + (country["gdp"] / 1000.0)


def qualified_majority(votes: Sequence[dict[str, Any]], countries: dict[int, dict[str, Any]]) -> bool:
    """A proposal passes with a 60% weighted 'for' majority and no simple majority against."""
    for_weight = against_weight = 0.0
    for_count = against_count = 0
    for vote in votes:
        c = countries.get(vote["country_id"])
        if not c or not c["eu_member"]:
            continue
        w = voting_weight(c)
        if vote["vote"] == "for":
            for_weight += w
            for_count += 1
        elif vote["vote"] == "against":
            against_weight += w
            against_count += 1
    total = for_weight + against_weight
    if total == 0:
        return False
    return for_weight / total >= 0.6 and for_count > against_count
