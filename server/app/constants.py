"""Shared constants for the simulation engine and data layer."""
from __future__ import annotations

# A turn is a quarter. These are the number of turns an effect stays active.
DURATION_TURNS: dict[str, int | None] = {
    "temporary": 1,
    "quarterly": 2,
    "yearly": 4,
    "permanent": None,  # None means "does not expire"
}

# Recognised effect keys and their meaning (all magnitudes are signed):
#   gdp_growth        percentage points added to quarterly GDP growth
#   gdp               one-time percentage change to GDP level
#   inflation         percentage points added to inflation pressure
#   unemployment      percentage points added to unemployment
#   living_standard   points added to the 0-100 living standard
#   energy_cost       percentage change to the energy cost index
#   treasury          one-time billions of EUR added to the treasury
#   population        one-time percent change to population
#   stability         points added to internal stability
#   tech_level        points added to technology level
#   military_strength points added to military strength
#   subsidy           billions of EUR of EU transfer income this turn
EFFECT_KEYS = (
    "gdp_growth", "gdp", "inflation", "unemployment", "living_standard",
    "energy_cost", "treasury", "population", "stability", "tech_level",
    "military_strength", "subsidy",
)

CATEGORIES = (
    "economy", "energy", "military", "technology", "healthcare",
    "climate", "politics", "trade", "migration",
)

RANKING_CATEGORIES = (
    "living_standard", "gdp", "gdp_per_capita", "tech_level",
    "military_strength", "debt_public", "stability", "influence",
)
