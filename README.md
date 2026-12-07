# European Destiny

**A living geopolitical and economic simulator of modern Europe.**

Take command of one of 31 real European states, set taxes and budgets, react to a
24/7 news cycle, negotiate in Brussels and steer your nation's living standard
through a quarterly simulation of growth, inflation, debt and migration.

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](server)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)](server)
[![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](web)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](web)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](server/app/schema.sql)

---

## Screenshots

### Situation dashboard

![National dashboard](screenshots/02-dashboard.png)

### Nation selection

![Nation selection](screenshots/01-nation-selection.png)

### Fiscal command

![Economy and budget](screenshots/03-economy.png)

### Live intelligence feed

![News feed](screenshots/04-news.png)

### Brussels council

![European Union](screenshots/05-european-union.png)

### European standings

![Rankings](screenshots/06-rankings.png)

---

## Features

- **31 playable nations** across four difficulty tiers, seeded with realistic
  demographic and macroeconomic figures (population, GDP, debt, inflation,
  unemployment, living standard, credit rating, military and tech levels).
- **Deterministic economic engine** — tax revenue, spending envelopes, sovereign
  debt service, GDP growth, inflation, unemployment (Okun's law), population and
  migration, all recalculated every quarter.
- **Living standard as the primary score**, a weighted composite of income,
  inflation, unemployment, education, healthcare, infrastructure, stability and
  corruption, with the documented balance bands (Failed State → Prosperous).
- **News-driven world** — pulls live RSS headlines, classifies them into game
  categories and maps them to auditable economic effects, with a simulated
  fallback so the game works offline.
- **European Union politics** — commission regulations, subsidies and sanctions,
  weighted council voting and economy-wide effects.
- **AI narrative layer** — advisor opinions, political events and diplomatic
  messages, strictly separated from all economic calculations.
- **Collapse conditions** — runaway inflation, unsustainable debt, mass emigration
  and institutional breakdown can end a run.
- **Live leaderboards** — AI nations are simulated every turn, so rankings move.
- **Polished React dashboard** — dark "strategic command" theme, hand-written SVG
  charts, policy sliders, news intelligence feed and turn reports.

---

## Architecture

```mermaid
flowchart LR
    subgraph Client
        R[React 18 + Vite]
    end
    subgraph Server
        API[FastAPI routers]
        SVC[Game services]
        ENG[Deterministic engine]
        AI[AI narrative service]
        NEWS[News integration]
    end
    DB[(SQLite)]
    RSS[(Live RSS feeds)]
    LLM[(Optional LLM)]

    R -->|REST /api| API
    API --> SVC
    SVC --> ENG
    SVC --> AI
    SVC --> NEWS
    ENG --> DB
    SVC --> DB
    NEWS -->|fetch| RSS
    NEWS --> DB
    AI -.optional.-> LLM
    AI -->|text only| DB
```

The backend is a **single FastAPI process over SQLite**; the engine is pure and
deterministic, and the only outsourced intelligence is narrative text. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full design, data model,
turn lifecycle, equations and design trade-offs.

### Turn pipeline (one quarter)

1. Collect taxes
2. Pay expenses and service debt
3. Process EU effects
4. Process active news
5. Update indicators (GDP, inflation, unemployment, population, stability, living standard)
6. Generate AI events and advisor opinions
7. Apply player decisions
8. Record history, rankings and collapse checks
9. Advance the clock

---

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.9+, FastAPI, Uvicorn |
| Database | SQLite (WAL mode), plain SQL schema |
| News | RSS ingestion via `requests` + stdlib XML parsing |
| AI | Deterministic offline generator, optional OpenAI-compatible API |
| Frontend | React 18, TypeScript, Vite |
| Styling | Hand-written CSS (no UI framework) |

---

## Quick start

### Backend

```bash
cd server
python3 -m pip install -r requirements.txt
python3 -m uvicorn app.main:app --reload --port 8000
```

The database is created and seeded automatically at
`server/data/european_destiny.db`. Interactive API docs are served at
<http://localhost:8000/docs>.

### Frontend

```bash
cd web
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to the backend on port 8000.

### Single-server mode

```bash
cd web && npm run build        # emits web/dist
cd ../server && python3 -m uvicorn app.main:app --port 8000
```

FastAPI serves the built SPA at <http://localhost:8000> when `web/dist` exists.

### Using the Makefile

```bash
make install   # install backend + frontend dependencies
make server    # run API with reload
make web       # run Vite dev server
make test      # run the backend smoke test
make build     # type-check and build the frontend
```

---

## API

The full contract (TypeScript types and every endpoint) is in [`docs/API.md`](docs/API.md).
Highlights:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/countries` | List playable nations |
| `GET` | `/api/countries/{id}` | Full country detail |
| `GET` | `/api/countries/{id}/history` | Quarterly time series |
| `PUT` | `/api/countries/{id}/policies` | Set tax and budget policy |
| `POST` | `/api/game/new` | Start a game as a nation |
| `POST` | `/api/game/turn` | Advance one quarter |
| `GET` | `/api/news` | News feed |
| `POST` | `/api/news/refresh` | Fetch live RSS news |
| `GET` | `/api/eu/policies` | EU docket |
| `POST` | `/api/eu/policies/{id}/vote` | Cast a council vote |
| `GET` | `/api/rankings` | European leaderboards |
| `GET` | `/api/dashboard` | Aggregated main-screen payload |

---

## Simulation model (summary)

| System | Model |
| --- | --- |
| **Tax revenue** | `GDP × Σ(rateᵢ × tax-base shareᵢ) × collection efficiency` |
| **Spending** | Envelope as a share of GDP with automatic stabilisers; nine budget categories |
| **Debt** | Sovereign rate derived from credit rating; deficits add to debt, surpluses repay |
| **GDP growth** | Investment, consumption, tax drag, technology, debt, energy and stability, clamped to ±12%/quarter |
| **Inflation** | Mean-reverts to 2% plus deficit, energy and demand pressure |
| **Unemployment** | Okun's law plus active labour-policy spending |
| **Population** | Natural growth plus living-standard-driven migration |
| **Living standard** | Weighted 0–100 composite with debt, energy and conflict penalties |
| **Collapse** | Living standard < 20, inflation > 20% for two quarters, debt > 200% of GDP, stability < 15, or > 5% population loss |

All formulas live in [`server/app/engine/economy.py`](server/app/engine/economy.py)
and are documented inline.

---

## Project structure

```
.
├── docs/                  # design documents + implementation docs
│   ├── ARCHITECTURE.md    # system design, data model, turn lifecycle
│   ├── API.md             # REST contract and TypeScript types
│   └── *.md               # original game design specification
├── screenshots/           # captured UI screenshots
├── server/
│   ├── app/
│   │   ├── schema.sql     # SQLite schema
│   │   ├── seed_data.py   # 31 nations with realistic starting data
│   │   ├── engine/        # economy, effects, EU rules, turn pipeline
│   │   ├── services/      # AI narrative, news ingestion, orchestration
│   │   ├── routers/       # REST endpoints
│   │   └── main.py        # FastAPI app
│   ├── requirements.txt
│   └── test_smoke.py
├── web/
│   └── src/               # React app, components, API client, styles
├── CONTRIBUTING.md
├── CHANGELOG.md
├── Makefile
└── LICENSE                # GNU GPL v3
```

---

## Testing

```bash
cd server && python3 test_smoke.py
```

The smoke test exercises seeding, game creation, four turns, policy validation,
news ingestion, rankings and the aggregate dashboard payload against a temporary
database. The frontend is type-checked and bundled with `npm run build`.

---

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `ED_DB_PATH` | `server/data/european_destiny.db` | SQLite database path |
| `ED_NEWS_TIMEOUT` | `8` | RSS request timeout (seconds) |
| `ED_START_DATE` | `2025-01-01` | In-game start date |
| `ED_AI_PROVIDER` | `offline` | `offline` or `openai` |
| `ED_AI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible endpoint |
| `ED_AI_API_KEY` | — | Provider API key |
| `ED_AI_MODEL` | `gpt-4o-mini` | Narrative model |

Copy [`server/.env.example`](server/.env.example) to configure locally.

---

## Roadmap

- [ ] Diplomacy actions between player and AI states
- [ ] Elections and coalition politics
- [ ] More granular energy market and climate modelling
- [ ] Multiplayer / shared-world servers
- [ ] Save-game import and export
- [ ] Localisation (English / Romanian)

---

## Disclaimer

European Destiny is an educational simulation. Country statistics are rounded,
approximate 2024–2025 figures used as a plausible starting point and are **not**
an authoritative statistical source. The project is not affiliated with the
European Union or any government. News headlines come from public RSS feeds;
their mapping to in-game effects is heuristic.

---

## License

Copyright (C) 2026 Bogdan Merza.

Released under the [GNU General Public License v3.0](LICENSE). You may copy,
modify and redistribute the project under the terms of that license; any
distributed derivative must remain free and open source under the same terms.
