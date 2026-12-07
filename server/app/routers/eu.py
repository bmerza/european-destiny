from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from ..db import db, utcnow
from ..engine.effects import normalise
from ..engine.eu import qualified_majority
from ..models import EUPolicyCreate, VoteRequest
from ..services import game_service

router = APIRouter(prefix="/api/eu", tags=["eu"])


@router.get("/policies")
def list_policies():
    return game_service.get_eu_policies()


@router.post("/policies")
def create_policy(payload: EUPolicyCreate):
    effects = normalise(payload.effects)
    cur = db.execute(
        "INSERT INTO eu_policies (title,type,description,effects_json,target_countries_json,status,enacted_turn,created_at)"
        " VALUES (?,?,?,?,?,'proposed',NULL,?)",
        (payload.title, payload.type, payload.description, json.dumps(effects),
         json.dumps(payload.target_countries or ["ALL"]), utcnow()),
    )
    row = db.fetchone("SELECT * FROM eu_policies WHERE id=?", (cur.lastrowid,))
    return game_service.get_eu_policies()[-1]


@router.post("/policies/{policy_id}/vote")
def vote(policy_id: int, payload: VoteRequest):
    policy = db.fetchone("SELECT * FROM eu_policies WHERE id=?", (policy_id,))
    if not policy:
        raise HTTPException(404, "EU policy not found")
    db.execute(
        "INSERT INTO eu_votes (policy_id,country_id,vote) VALUES (?,?,?)"
        " ON CONFLICT(policy_id,country_id) DO UPDATE SET vote=excluded.vote",
        (policy_id, payload.country_id, payload.vote),
    )
    # If enough member states have voted, resolve the proposal via qualified majority.
    votes = [dict(v) for v in db.fetchall("SELECT country_id,vote FROM eu_votes WHERE policy_id=?", (policy_id,))]
    countries = {r["id"]: dict(r) for r in db.fetchall("SELECT id,population,gdp,eu_member FROM countries")}
    if len(votes) >= 3 and policy["status"] == "proposed":
        turn = db.fetchone("SELECT current_turn FROM game_state WHERE id=1")["current_turn"]
        passed = qualified_majority(votes, countries)
        db.execute("UPDATE eu_policies SET status=?, enacted_turn=? WHERE id=?",
                   ("enacted" if passed else "rejected", turn if passed else None, policy_id))
    return next(p for p in game_service.get_eu_policies() if p["id"] == policy_id)
