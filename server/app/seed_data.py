"""Seed data: approximate real 2024/2025 figures for European states.

Figures are intentionally rounded and are meant as a plausible starting point,
not an authoritative statistical source. Populations are in millions, money in
billions of EUR, rates in percent.
"""
from __future__ import annotations

DEFAULT_TAX = {
    "income_tax": 22.0, "profit_tax": 20.0, "vat": 21.0,
    "customs": 5.0, "excise": 8.0, "collection_efficiency": 85.0,
}

# Shares of the spending envelope; must total 100.
DEFAULT_BUDGET = {
    "education": 12.0, "healthcare": 14.0, "infrastructure": 12.0,
    "energy": 6.0, "research": 6.0, "defense": 10.0,
    "social": 18.0, "administration": 8.0, "debt_payment": 14.0,
}

# iso, name, flag, difficulty, population, gdp, debt_public, debt_external,
# inflation, unemployment, living_standard, stability, corruption, credit,
# tech, military, energy_index, pop_growth, eu, nato, schengen, eurozone
_COUNTRY_ROWS = [
    # ---- Easy ----
    ("DE", "Germany", "🇩🇪", "easy", 84.0, 4220, 2600, 1900, 2.5, 3.4, 82, 88, 10, "AAA", 92, 78, 100, 0.1, 1, 1, 1, 1),
    ("FR", "France", "🇫🇷", "easy", 68.0, 2820, 3160, 2400, 2.0, 7.4, 78, 78, 20, "AA", 85, 85, 98, 0.2, 1, 1, 1, 1),
    ("NL", "Netherlands", "🇳🇱", "easy", 18.0, 1090, 480, 430, 2.6, 3.6, 84, 90, 8, "AAA", 88, 60, 99, 0.3, 1, 1, 1, 1),
    ("SE", "Sweden", "🇸🇪", "easy", 10.6, 620, 210, 180, 2.2, 6.5, 85, 88, 9, "AAA", 90, 65, 97, 0.4, 1, 1, 1, 0),
    ("DK", "Denmark", "🇩🇰", "easy", 6.0, 410, 130, 120, 1.9, 5.0, 86, 91, 7, "AAA", 88, 55, 96, 0.3, 1, 1, 1, 0),
    ("BE", "Belgium", "🇧🇪", "easy", 11.7, 630, 570, 500, 2.0, 5.6, 79, 82, 14, "AA", 80, 50, 100, 0.3, 1, 1, 1, 1),
    ("AT", "Austria", "🇦🇹", "easy", 9.1, 520, 220, 190, 2.4, 5.3, 80, 86, 11, "AA+", 80, 50, 99, 0.3, 1, 1, 1, 1),
    ("CH", "Switzerland", "🇨🇭", "easy", 8.8, 780, 180, 160, 1.1, 4.6, 88, 93, 6, "AAA", 92, 60, 95, 0.3, 0, 0, 1, 0),
    ("FI", "Finland", "🇫🇮", "easy", 5.6, 310, 130, 110, 1.8, 6.7, 83, 89, 7, "AA+", 85, 60, 97, 0.2, 1, 1, 1, 1),
    ("IE", "Ireland", "🇮🇪", "easy", 5.1, 510, 100, 90, 2.0, 4.3, 84, 87, 10, "AA+", 88, 40, 98, 0.6, 1, 1, 1, 1),
    ("NO", "Norway", "🇳🇴", "easy", 5.5, 480, 90, 80, 2.8, 4.0, 87, 92, 5, "AAA", 82, 60, 94, 0.4, 0, 1, 1, 0),

    # ---- Medium ----
    ("PL", "Poland", "🇵🇱", "medium", 36.6, 860, 580, 420, 3.7, 5.1, 68, 76, 25, "A-", 70, 75, 102, -0.1, 1, 1, 1, 0),
    ("IT", "Italy", "🇮🇹", "medium", 58.8, 2190, 2900, 2300, 1.1, 7.2, 72, 70, 32, "BBB", 72, 70, 103, -0.2, 1, 1, 1, 1),
    ("ES", "Spain", "🇪🇸", "medium", 48.4, 1590, 1620, 1300, 2.4, 11.5, 72, 72, 28, "A", 68, 60, 101, 0.1, 1, 1, 1, 1),
    ("RO", "Romania", "🇷🇴", "medium", 19.0, 350, 190, 150, 5.4, 5.5, 55, 62, 46, "BBB-", 55, 55, 104, -0.4, 1, 1, 1, 0),
    ("PT", "Portugal", "🇵🇹", "medium", 10.5, 280, 270, 220, 2.2, 6.5, 67, 74, 24, "A-", 65, 50, 101, 0.0, 1, 1, 1, 1),
    ("GR", "Greece", "🇬🇷", "medium", 10.4, 230, 360, 290, 2.9, 10.5, 60, 64, 40, "BB+", 55, 60, 103, -0.3, 1, 1, 1, 1),
    ("CZ", "Czechia", "🇨🇿", "medium", 10.9, 330, 130, 110, 2.4, 2.8, 72, 80, 21, "AA-", 72, 55, 100, 0.1, 1, 1, 1, 0),
    ("HU", "Hungary", "🇭🇺", "medium", 9.6, 220, 180, 140, 3.7, 4.2, 60, 65, 42, "BBB", 62, 55, 102, -0.2, 1, 1, 1, 0),
    ("SK", "Slovakia", "🇸🇰", "medium", 5.4, 140, 95, 80, 2.1, 5.2, 65, 74, 30, "A+", 65, 45, 101, 0.0, 1, 1, 1, 1),
    ("HR", "Croatia", "🇭🇷", "medium", 3.9, 90, 55, 45, 2.5, 5.0, 66, 73, 32, "A-", 55, 45, 100, -0.2, 1, 1, 1, 1),

    # ---- Hard ----
    ("BG", "Bulgaria", "🇧🇬", "hard", 6.4, 110, 30, 25, 3.2, 5.6, 58, 60, 45, "BBB", 50, 50, 103, -0.6, 1, 1, 1, 0),
    ("RS", "Serbia", "🇷🇸", "hard", 6.6, 90, 55, 48, 3.5, 9.0, 55, 58, 48, "BB+", 50, 55, 102, -0.3, 0, 0, 0, 0),
    ("MD", "Moldova", "🇲🇩", "hard", 2.5, 17, 12, 9, 4.0, 5.5, 42, 50, 58, "B-", 35, 30, 105, -0.8, 0, 0, 0, 0),
    ("AL", "Albania", "🇦🇱", "hard", 2.7, 25, 17, 14, 2.2, 11.0, 48, 54, 55, "B+", 35, 30, 100, -0.3, 0, 1, 0, 0),
    ("BA", "Bosnia and Herzegovina", "🇧🇦", "hard", 3.2, 28, 18, 15, 2.0, 13.0, 44, 45, 62, "B", 30, 28, 101, -0.7, 0, 0, 0, 0),
    ("MK", "North Macedonia", "🇲🇰", "hard", 1.8, 16, 11, 9, 3.5, 12.0, 45, 48, 57, "B+", 32, 28, 102, -0.4, 0, 1, 0, 0),
    ("ME", "Montenegro", "🇲🇪", "hard", 0.62, 8, 6, 5, 2.5, 12.0, 50, 52, 54, "B+", 33, 25, 101, -0.1, 0, 1, 0, 1),

    # ---- Very hard ----
    ("UA", "Ukraine", "🇺🇦", "very_hard", 34.0, 190, 230, 180, 5.0, 14.0, 30, 30, 65, "CCC", 45, 95, 112, -1.5, 0, 0, 0, 0),
    ("BY", "Belarus", "🇧🇾", "very_hard", 9.2, 75, 55, 48, 6.0, 4.8, 35, 28, 70, "B", 40, 65, 108, -0.3, 0, 0, 0, 0),
    ("XK", "Kosovo", "🇽🇰", "very_hard", 1.6, 11, 3, 2, 3.0, 12.0, 43, 42, 60, "B-", 30, 30, 103, -0.5, 0, 0, 0, 0),
]


def country_rows() -> list[dict]:
    """Return seed country rows ready for insertion."""
    rows = []
    for r in _COUNTRY_ROWS:
        (iso, name, flag, difficulty, pop, gdp, debt, ext_debt, infl, unemp, ls,
         stability, corruption, credit, tech, military, energy, growth,
         eu, nato, schengen, eurozone) = r
        rows.append({
            "iso_code": iso, "name": name, "flag": flag, "difficulty": difficulty,
            "region": "Europe", "population": pop, "gdp": gdp,
            "debt_public": debt, "debt_external": ext_debt,
            "inflation": infl, "unemployment": unemp, "living_standard": ls,
            "treasury": round(gdp * 0.03, 2),
            "foreign_reserves": round(gdp * 0.05, 2),
            "stability": stability, "corruption": corruption,
            "credit_rating": credit, "tech_level": tech,
            "military_strength": military, "energy_cost_index": energy,
            "population_growth": growth,
            "eu_member": eu, "nato_member": nato, "schengen": schengen, "eurozone": eurozone,
            **DEFAULT_TAX, **DEFAULT_BUDGET,
        })
    return rows


# Initial EU docket. Effects use the engine's effect vocabulary.
INITIAL_EU_POLICIES = [
    {
        "title": "NextGenerationEU Infrastructure Facility",
        "type": "subsidy",
        "description": "EU-wide infrastructure grants aimed at green and digital transition.",
        "effects": {"gdp_growth": 0.4, "treasury": 8.0, "living_standard": 0.6},
        "target_countries": ["ALL"], "status": "enacted",
    },
    {
        "title": "Common Energy Market Regulation",
        "type": "regulation",
        "description": "Harmonised energy procurement to dampen price volatility.",
        "effects": {"energy_cost": -6.0, "inflation": -0.2},
        "target_countries": ["ALL"], "status": "enacted",
    },
    {
        "title": "Stability and Growth Pact Review",
        "type": "regulation",
        "description": "Fiscal discipline framework with debt-reduction guidance.",
        "effects": {"stability": 1.5, "gdp_growth": -0.1},
        "target_countries": ["ALL"], "status": "proposed",
    },
]

# A few stories so the feed is populated on first launch (simulated, not real).
INITIAL_NEWS = [
    {
        "title": "European gas prices rise 20% amid supply uncertainty",
        "source": "Simulated Wire", "summary": "Wholesale gas benchmarks climb sharply as storage levels fall below seasonal averages.",
        "category": "energy", "impact_type": "price_shock", "impact_strength": 0.8,
        "impact_duration": "yearly",
        "effects": {"energy_cost": 20.0, "inflation": 1.0, "living_standard": -2.0},
        "affected_countries": ["ALL"],
    },
    {
        "title": "ECB signals cautious rate path as inflation eases",
        "source": "Simulated Wire", "summary": "The central bank highlights data-dependent decisions for the coming quarters.",
        "category": "economy", "impact_type": "monetary", "impact_strength": 0.5,
        "impact_duration": "quarterly",
        "effects": {"inflation": -0.5, "gdp_growth": 0.1},
        "affected_countries": ["DE", "FR", "IT", "ES", "NL", "BE", "AT", "FI", "IE", "PT", "GR", "SK", "HR", "ME", "PT"],
    },
    {
        "title": "Breakthrough in solid-state batteries boosts EU industry",
        "source": "Simulated Wire", "summary": "A research consortium announces a major efficiency gain in battery prototypes.",
        "category": "technology", "impact_type": "productivity", "impact_strength": 0.7,
        "impact_duration": "yearly",
        "effects": {"tech_level": 3.0, "gdp_growth": 0.3},
        "affected_countries": ["ALL"],
    },
]
