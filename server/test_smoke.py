"""End-to-end smoke test for the European Destiny backend.

Run:  python3 test_smoke.py
Uses a temporary SQLite database so it never disturbs a real game.
"""
from __future__ import annotations

import os
import tempfile

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["ED_DB_PATH"] = _tmp.name

from fastapi.testclient import TestClient  # noqa: E402

from app.db import db  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    db.init()
    client = TestClient(app)

    assert client.get("/health").json()["status"] == "ok"
    countries = client.get("/api/countries").json()
    assert len(countries) >= 30

    romania = next(c for c in countries if c["iso_code"] == "RO")
    assert client.post("/api/game/new", json={"country_id": romania["id"]}).status_code == 200

    first = client.post("/api/game/turn").json()
    assert first["turn"] == 1 and first["revenue"] > 0 and len(first["messages"]) >= 3

    for _ in range(3):
        assert client.post("/api/game/turn").status_code == 200

    good_budget = {"education": 15, "healthcare": 15, "infrastructure": 12, "energy": 6,
                   "research": 6, "defense": 10, "social": 18, "administration": 8,
                   "debt_payment": 10}
    res = client.put(f"/api/countries/{romania['id']}/policies", json={"budget_policy": good_budget})
    assert res.status_code == 200
    bad = client.put(f"/api/countries/{romania['id']}/policies",
                     json={"budget_policy": {"education": 30}})
    assert bad.status_code == 400

    assert client.post("/api/news/refresh").json()["inserted"] > 0
    assert len(client.get("/api/news?limit=50").json()) > 0
    assert len(client.get("/api/rankings?category=gdp&limit=5").json()) == 5
    assert len(client.get("/api/eu/policies").json()) >= 1

    dash = client.get(f"/api/dashboard?country_id={romania['id']}").json()
    for key in ("country", "history", "news", "events", "rankings", "eu_policies",
                "advisor", "collapse_status", "game"):
        assert key in dash
    assert len(dash["history"]) == 4

    print("✅ smoke test passed: schema, seed, turns, policies, news, rankings, dashboard")
    db.conn.close()
    os.unlink(_tmp.name)


if __name__ == "__main__":
    main()
