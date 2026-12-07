"""Core economic model.

All calculations are deterministic and live here — never in the AI layer
(see AI_SYSTEM.md). Money is in billions of EUR, population in millions,
rates in percent.
"""
from __future__ import annotations

from typing import Any

from .balance import clamp

# Credit rating -> annual sovereign borrowing rate.
_RATING_RATE = {
    "AAA": 0.020, "AA+": 0.022, "AA": 0.025, "AA-": 0.028,
    "A+": 0.032, "A": 0.036, "A-": 0.042,
    "BBB+": 0.049, "BBB": 0.057, "BBB-": 0.066,
    "BB+": 0.078, "BB": 0.092, "B+": 0.110, "B": 0.135, "CCC": 0.180,
}

# Share of GDP represented by each tax base.
_TAX_BASES = {
    "income_tax": 0.45, "profit_tax": 0.25, "vat": 0.35,
    "customs": 0.10, "excise": 0.06,
}


def gdp_per_capita(gdp: float, population: float) -> float:
    if population <= 0:
        return 0.0
    return gdp * 1000.0 / population  # EUR per inhabitant


def effective_tax_rate(c: dict[str, Any]) -> float:
    """Weighted statutory rate as a fraction of GDP (before collection loss)."""
    rate = sum(c[k] * share for k, share in _TAX_BASES.items()) / 100.0
    return rate * (c["collection_efficiency"] / 100.0)


def tax_breakdown(c: dict[str, Any]) -> dict[str, float]:
    """Revenue by tax category, in billions of EUR."""
    eff = c["collection_efficiency"] / 100.0
    return {
        key: round(c["gdp"] * (c[key] / 100.0) * share * eff, 3)
        for key, share in _TAX_BASES.items()
    }


def tax_revenue(c: dict[str, Any]) -> float:
    return round(sum(tax_breakdown(c).values()), 3)


def interest_rate(credit_rating: str) -> float:
    return _RATING_RATE.get(credit_rating, 0.09)


def derive_credit_rating(debt: float, gdp: float, stability: float, inflation: float) -> str:
    ratio = debt / gdp if gdp > 0 else 3.0
    score = 100 - ratio * 70 - max(0, inflation - 5) * 2 - (100 - stability) * 0.3
    bands = [
        (85, "AAA"), (80, "AA+"), (75, "AA"), (70, "A+"), (64, "A"),
        (58, "A-"), (52, "BBB+"), (46, "BBB"), (41, "BBB-"),
        (35, "BB+"), (30, "BB"), (24, "B+"), (18, "B"),
    ]
    for threshold, rating in bands:
        if score >= threshold:
            return rating
    return "CCC"


def simulate_quarter(c: dict[str, Any], effects: dict[str, float]) -> dict[str, Any]:
    """Advance one country by one quarter.

    Returns a dict containing every updated country field plus an ``accounting``
    sub-dict used for the turn report and database log.
    """
    gdp = float(c["gdp"])
    debt = float(c["debt_public"])
    ls = float(c["living_standard"])
    unemp = float(c["unemployment"])
    infl = float(c["inflation"])
    stability = float(c["stability"])
    energy = float(c["energy_cost_index"])
    population = float(c["population"])

    revenue = tax_revenue(c) + float(effects.get("subsidy", 0.0))

    # --- Budget: spending envelope as a share of GDP -----------------------
    spending_ratio = (
        0.185
        + max(0.0, unemp - 5.0) * 0.003
        + max(0.0, 60.0 - ls) * 0.0004
    )
    budget = gdp * spending_ratio
    debt_budget = budget * c["debt_payment"] / 100.0
    interest = debt * interest_rate(c["credit_rating"])
    principal = max(0.0, debt_budget - interest)
    expenses = budget
    balance = revenue - expenses

    new_debt = max(0.0, debt - principal)
    new_treasury = float(c["treasury"]) + balance
    if new_treasury < 0:
        new_debt += -new_treasury
        new_treasury = 0.0

    # --- Energy cost index (mean reverts, shocks from news) ----------------
    new_energy = energy + (100.0 - energy) * 0.08 + float(effects.get("energy_cost", 0.0))
    new_energy = clamp(new_energy, 50.0, 250.0)

    # --- GDP growth ---------------------------------------------------------
    invest_share = (c["education"] + c["infrastructure"] + c["research"]) / 100.0
    growth = 0.012
    growth += invest_share * 0.06
    growth += ((ls - 50.0) / 50.0) * 0.008
    growth -= ((effective_tax_rate(c) * 100.0) - 20.0) / 100.0 * 0.015
    growth += (c["tech_level"] - 50.0) / 50.0 * 0.006
    growth -= max(0.0, debt / gdp - 0.9) * 0.04
    growth -= (new_energy - 100.0) / 100.0 * 0.008
    growth += (stability - 70.0) / 100.0 * 0.006
    growth += float(effects.get("gdp_growth", 0.0)) / 100.0
    growth = clamp(growth, -0.12, 0.12)
    new_gdp = gdp * (1.0 + growth) * (1.0 + float(effects.get("gdp", 0.0)) / 100.0)
    new_gdp = max(1.0, new_gdp)

    # --- Inflation (mean reverting around a pressure-adjusted target) ------
    money_pressure = max(0.0, -balance) / gdp * 100.0 * 0.4
    energy_pressure = (new_energy - 100.0) / 100.0 * 1.4
    demand_pressure = (5.0 - unemp) * 0.12
    inflation_target = 2.0 + money_pressure + energy_pressure + demand_pressure + float(effects.get("inflation", 0.0))
    new_infl = infl + (inflation_target - infl) * 0.25
    new_infl = clamp(new_infl, -2.0, 60.0)

    # --- Unemployment (Okun's law + active labour policy) -------------------
    labour_policy = (c["education"] + c["social"]) / 100.0
    new_unemp = unemp - (growth * 100.0 - 1.5) * 0.35 - labour_policy * 0.3
    new_unemp += float(effects.get("unemployment", 0.0))
    new_unemp = clamp(new_unemp, 0.5, 45.0)

    # --- Population (natural growth + migration driven by attractiveness) ---
    migration = (ls - 60.0) / 100.0 * 0.4 + (stability - 60.0) / 100.0 * 0.2
    pop_change_q = (float(c["population_growth"]) + migration) / 4.0 + float(effects.get("population", 0.0))
    pop_change_q = clamp(pop_change_q, -3.0, 3.0)
    new_pop = max(0.05, population * (1.0 + pop_change_q / 100.0))

    # --- Stability, technology, military ------------------------------------
    new_stability = stability + (ls - stability) * 0.05 + float(effects.get("stability", 0.0))
    new_stability -= max(0.0, new_infl - 10.0) * 0.3
    new_stability = clamp(new_stability, 0.0, 100.0)
    new_tech = clamp(c["tech_level"] + (c["research"] / 100.0) * 0.8 + float(effects.get("tech_level", 0.0)), 0.0, 100.0)
    new_military = clamp(c["military_strength"] + (c["defense"] / 100.0) * 0.6 + float(effects.get("military_strength", 0.0)), 0.0, 100.0)

    # --- Living standard: weighted composite (the game's main indicator) ---
    gdp_pc = gdp_per_capita(new_gdp, new_pop)
    s_gdp = clamp(gdp_pc / 70000.0 * 100.0, 0.0, 100.0)
    s_infl = clamp(100.0 - max(0.0, new_infl - 2.0) * 6.0, 0.0, 100.0)
    s_unemp = clamp(100.0 - new_unemp * 5.0, 0.0, 100.0)
    s_edu = clamp(c["education"] * 6.0, 0.0, 100.0)
    s_health = clamp(c["healthcare"] * 6.0, 0.0, 100.0)
    s_infra = clamp(c["infrastructure"] * 7.0, 0.0, 100.0)
    s_corruption = 100.0 - c["corruption"]
    debt_penalty = max(0.0, new_debt / new_gdp - 0.9) * 40.0
    energy_penalty = max(0.0, new_energy - 100.0) * 0.12
    conflict_penalty = max(0.0, 40.0 - new_stability) * 0.3
    composite = (
        0.30 * s_gdp + 0.15 * s_infl + 0.15 * s_unemp
        + 0.08 * s_edu + 0.08 * s_health + 0.07 * s_infra
        + 0.10 * new_stability + 0.07 * s_corruption
        - debt_penalty - energy_penalty - conflict_penalty
    )
    new_ls = clamp(ls * 0.85 + clamp(composite, 0.0, 100.0) * 0.15 + float(effects.get("living_standard", 0.0)), 0.0, 100.0)

    new_credit = derive_credit_rating(new_debt, new_gdp, new_stability, new_infl)

    updated = {
        "population": round(new_pop, 4),
        "gdp": round(new_gdp, 3),
        "debt_public": round(new_debt, 3),
        "inflation": round(new_infl, 3),
        "unemployment": round(new_unemp, 3),
        "living_standard": round(new_ls, 3),
        "treasury": round(new_treasury, 3),
        "stability": round(new_stability, 3),
        "tech_level": round(new_tech, 3),
        "military_strength": round(new_military, 3),
        "energy_cost_index": round(new_energy, 3),
        "credit_rating": new_credit,
    }
    accounting = {
        "revenue": round(revenue, 3),
        "expenses": round(expenses, 3),
        "balance": round(balance, 3),
        "gdp_growth": round(growth * 100.0, 3),  # percent points for the UI
        "tax_breakdown": tax_breakdown(c),
        "interest": round(interest, 3),
        "principal": round(principal, 3),
        "spending_by_category": {
            key: round(budget * c[key] / 100.0, 3)
            for key in ("education", "healthcare", "infrastructure", "energy",
                        "research", "defense", "social", "administration", "debt_payment")
        },
        "effects_applied": effects,
    }
    return {**updated, "accounting": accounting}
