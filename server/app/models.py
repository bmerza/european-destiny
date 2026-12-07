"""Pydantic request models."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class NewGameRequest(BaseModel):
    country_id: int


class TaxPolicyIn(BaseModel):
    income_tax: Optional[float] = None
    profit_tax: Optional[float] = None
    vat: Optional[float] = None
    customs: Optional[float] = None
    excise: Optional[float] = None
    collection_efficiency: Optional[float] = None


class BudgetPolicyIn(BaseModel):
    education: Optional[float] = None
    healthcare: Optional[float] = None
    infrastructure: Optional[float] = None
    energy: Optional[float] = None
    research: Optional[float] = None
    defense: Optional[float] = None
    social: Optional[float] = None
    administration: Optional[float] = None
    debt_payment: Optional[float] = None


class PolicyUpdate(BaseModel):
    tax_policy: Optional[TaxPolicyIn] = None
    budget_policy: Optional[BudgetPolicyIn] = None


class DecisionCreate(BaseModel):
    country_id: int
    type: str
    effects: Optional[dict[str, float]] = Field(default_factory=dict)
    description: str = ""


class EUPolicyCreate(BaseModel):
    title: str
    type: Literal["regulation", "subsidy", "sanction"]
    description: str = ""
    effects: Optional[dict[str, float]] = Field(default_factory=dict)
    target_countries: Optional[list[str]] = Field(default_factory=lambda: ["ALL"])


class VoteRequest(BaseModel):
    country_id: int
    vote: Literal["for", "against", "abstain"]
