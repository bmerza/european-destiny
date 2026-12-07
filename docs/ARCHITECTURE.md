# Architecture

This document describes how **European Destiny** is built: the runtime topology,
the backend layering, the data model, the quarterly turn lifecycle, the economic
equations, the news and AI pipelines, and the frontend structure.

- Design specification: the original documents in this folder
  (`GAME_VISION.md`, `GAME_DESIGN.md`, `DATA_MODEL.md`, `EU_SYSTEM.md`,
  `AI_SYSTEM.md`, `NEWS_ENGINE.md`, `BALANCE.md`).
- REST contract: [`API.md`](API.md).

---

## 1. Goals and constraints

| Goal | Consequence |
| --- | --- |
| All economic outcomes must be deterministic and auditable | The engine is pure Python; AI never computes or mutates the economy |
| The world must feel alive | Every non-player country is advanced each turn |
| Real news must matter without breaking the game | Headlines are mapped to a bounded, typed effect vocabulary |
| The game must work offline | News ingestion has a deterministic simulated fallback |
| Easy to run and inspect | One FastAPI process over a single SQLite file, no message broker |

---

## 2. System context

```mermaid
flowchart TB
    User([Player])
    Browser[React SPA]
    API[FastAPI + Uvicorn]
    Engine[Deterministic engine]
    AI[AI narrative service]
    News[News ingestion]
    DB[(SQLite<br/>WAL)]
    RSS[(Public RSS feeds)]
    LLM[(Optional LLM API)]

    User --> Browser
    Browser -->|JSON over /api| API
    API --> Engine
    API --> News
    Engine --> DB
    Engine --> AI
    AI -->|advisor notes, events| API
    AI -.->|optional| LLM
    News -->|fetch| RSS
    News --> DB
    API --> DB
```

**Trust boundary:** only `services/ai_service.py` talks to an external language
model, and it returns plain text/structured narrative. It receives a read-only
snapshot and cannot write to the database or change economic state.

---

## 3. Runtime topologies

### Development

```
Vite dev server :5173  ──proxy /api──►  Uvicorn :8000  ──►  SQLite file
```

### Single server

```
Uvicorn :8000  ──►  FastAPI routes + StaticFiles(web/dist)
```

`server/app/main.py` mounts `web/dist` at `/` when the build exists, so the whole
product runs from one process.

---

## 4. Backend layering

```
server/app/
├── main.py            FastAPI app, CORS, static SPA mount
├── config.py          environment-driven settings
├── db.py              connection, schema init, seeding, transactions
├── schema.sql         DDL (16 tables + 1 view)
├── seed_data.py       nations, initial EU docket, initial news
├── models.py          Pydantic request bodies
├── serializers.py     DB row → API DTO
├── constants.py       effect vocabulary, durations, categories
├── routers/           HTTP endpoints (thin)
├── services/
│   ├── game_service.py   orchestration between HTTP and engine
│   ├── news_service.py   RSS → classification → effects → DB
│   └── ai_service.py     narrative only
└── engine/
    ├── economy.py        tax, spending, growth, inflation, living standard
    ├── effects.py        aggregate active news + EU effects
    ├── balance.py        bands, clamp, collapse conditions
    ├── eu.py             weighted qualified-majority voting
    └── turn.py           the quarterly pipeline
```

**Rules of the layering**

- Routers validate input and translate errors to HTTP; they contain no economics.
- Services orchestrate reads/writes and side effects.
- The engine is pure: given a country snapshot and an effects dictionary it
  returns new values plus an accounting breakdown. No I/O, no clock, no network.
- SQLite access is centralised in `db.py` behind a re-entrant lock.

---

## 5. Data model

A turn equals one quarter. Money is in **billions of EUR**, population in
**millions**, rates in **percent**, indices on **0–100** unless noted.

```mermaid
erDiagram
    countries ||--o{ player_decisions : receives
    countries ||--o{ events : experiences
    countries ||--o{ advisor_opinions : has
    countries ||--o{ country_history : records
    countries ||--o{ turn_log : accounts
    countries ||--o{ ranking_snapshots : ranked_in
    countries ||--o{ eu_votes : casts
    eu_policies ||--o{ eu_votes : tallied_by
    countries ||--o{ diplomatic_relations : country_a
    countries ||--o{ diplomatic_relations : country_b
    game_state ||--|| countries : plays_as

    countries {
        int id PK
        text iso_code UK
        text name
        text difficulty
        real population
        real gdp
        real debt_public
        real inflation
        real unemployment
        real living_standard
        real stability
        text credit_rating
        int eu_member
        int collapsed
    }
    game_state {
        int id PK
        int country_id FK
        int current_turn
        text current_date
        text status
    }
    news {
        int id PK
        text title
        text category
        text impact_type
        real impact_strength
        text impact_duration
        text effects_json
        text affected_countries_json
        int applied
        int turns_remaining
    }
    eu_policies {
        int id PK
        text title
        text type
        text status
        text effects_json
        int enacted_turn
    }
    player_decisions {
        int id PK
        int country_id FK
        text type
        text effects_json
        int turn
    }
    country_history {
        int id PK
        int country_id FK
        int turn
        real gdp
        real living_standard
    }
```

### Tables

| Table | Purpose |
| --- | --- |
| `countries` | Per-turn snapshot of identity, indicators, membership flags, tax and budget policy |
| `game_state` | Singleton row for the active game (nation, turn, date, status) |
| `news` | Real or simulated stories with typed effects and duration |
| `player_decisions` | Audit log of policy changes and decisions |
| `eu_policies` / `eu_votes` | Commission docket and council votes |
| `events` / `advisor_opinions` | AI-generated narrative (never economic) |
| `diplomatic_relations` | Bilateral relation scores, alliances, trade agreements |
| `country_history` | Quarterly time series for charts |
| `turn_log` | Per-turn accounting detail (JSON) |
| `ranking_snapshots` | Leaderboard values per category per turn |

**Design choice:** `countries` is deliberately denormalised. A simulation reads
and writes one row per nation per turn; separate policy tables would add joins
without benefit at this scale. The trade-off is that historical policy is kept in
`player_decisions` / `turn_log` rather than in a fully normalised temporal schema.

---

## 6. Turn lifecycle

```mermaid
sequenceDiagram
    actor Player
    participant API
    participant Turn as engine/turn.py
    participant FX as engine/effects.py
    participant Eco as engine/economy.py
    participant AI as ai_service
    participant DB as SQLite

    Player->>API: POST /api/game/turn
    API->>Turn: process_turn(country_id)
    Turn->>DB: BEGIN
    Turn->>DB: activate unpublished news
    Turn->>FX: aggregate active news + enacted EU policy
    FX-->>Turn: effects dict + sources
    Turn->>Eco: simulate_quarter(country, effects)
    Eco-->>Turn: new indicators + accounting
    Turn->>AI: generate_event / advisor_opinion
    AI-->>Turn: narrative text only
    Turn->>DB: update country, event, opinion
    Turn->>DB: insert history + turn_log
    Turn->>Eco: simulate every AI country
    Turn->>DB: insert ranking snapshots
    Turn->>Turn: collapse check
    Turn->>DB: advance game clock, expire news
    Turn->>DB: COMMIT
    Turn-->>API: turn report
    API-->>Player: JSON report
```

The whole turn executes inside a single transaction, so a failure leaves the
world unchanged.

---

## 7. Economic engine

All equations live in [`server/app/engine/economy.py`](../server/app/engine/economy.py).

### 7.1 Revenue

Tax bases as shares of GDP: income 45%, profit 25%, VAT 35%, customs 10%,
excise 6%.

```
effective_rate = Σ(rateᵢ × base_shareᵢ) / 100 × collection_efficiency / 100
revenue        = Σ(GDP × rateᵢ/100 × base_shareᵢ × collection_efficiency/100)
                 + EU subsidies
```

This implements the documented rule **tax revenue = GDP × tax rate × collection
efficiency**, split by tax type for the UI.

### 7.2 Spending, debt and balance

```
spending_ratio = 0.185
               + max(0, unemployment − 5) × 0.003      # automatic stabilisers
               + max(0, 60 − living_standard) × 0.0004 # social pressure
budget          = GDP × spending_ratio
interest        = debt × sovereign_rate(credit_rating)
principal       = max(0, budget × debt_payment% − interest)
expenses        = budget
balance         = revenue − expenses
new_debt        = max(0, debt − principal) + shortfall(if treasury + balance < 0)
```

Sovereign rates range from **2.0% (AAA)** to **18.0% (CCC)**.

### 7.3 GDP growth

```
growth = 0.012
       + invest_share × 0.06
       + ((living_standard − 50)/50) × 0.008
       − ((effective_rate×100 − 20)/100) × 0.015
       + ((tech_level − 50)/50) × 0.006
       − max(0, debt/GDP − 0.9) × 0.04
       − ((energy_index − 100)/100) × 0.008
       + ((stability − 70)/100) × 0.006
       + news_gdp_growth_effect / 100
growth = clamp(growth, −0.12, +0.12)
GDP    = old_GDP × (1 + growth) × (1 + news_gdp_effect/100)
```

### 7.4 Inflation

```
money_pressure  = max(0, −balance) / GDP × 100 × 0.4
energy_pressure = (energy_index − 100)/100 × 1.4
demand_pressure = (5 − unemployment) × 0.12
target          = 2 + money_pressure + energy_pressure + demand_pressure
                  + news_inflation_effect
inflation       = inflation + (target − inflation) × 0.25
```

The documented reference points are preserved: **2% ideal, 10% problematic,
20% severe crisis**.

### 7.5 Unemployment, population, stability

```
unemployment = unemployment − (growth×100 − 1.5) × 0.35
             − (education% + social%)/100 × 0.3
             + news_effect

migration    = (living_standard − 60)/100 × 0.4
             + (stability − 60)/100 × 0.2
population   = population × (1 + ((natural_growth + migration)/4 + news_effect)/100)

stability    = stability + (living_standard − stability) × 0.05
             − max(0, inflation − 10) × 0.3
             + news_effect
```

### 7.6 Living standard (primary score)

```
gdp_score    = clamp(gdp_per_capita / 70,000 × 100, 0, 100)
infl_score   = clamp(100 − max(0, inflation − 2) × 6, 0, 100)
unemp_score  = clamp(100 − unemployment × 5, 0, 100)
edu_score    = clamp(education%   × 6, 0, 100)
health_score = clamp(healthcare%  × 6, 0, 100)
infra_score  = clamp(infrastructure% × 7, 0, 100)

composite = 0.30·gdp_score + 0.15·infl_score + 0.15·unemp_score
          + 0.08·edu_score + 0.08·health_score + 0.07·infra_score
          + 0.10·stability + 0.07·(100 − corruption)
          − debt_penalty − energy_penalty − conflict_penalty

living_standard = clamp(0.85·old + 0.15·composite + news_effect, 0, 100)
```

Bands: **0–20 Failed State, 20–40 Poor, 40–60 Developing, 60–80 Advanced,
80–100 Prosperous**.

### 7.7 Collapse

A state collapses when any condition holds:

- living standard below **20**;
- inflation above **20%** for two consecutive quarters;
- public debt above **200% of GDP**;
- internal stability below **15**;
- population falls more than **5%** in a single quarter.

---

## 8. Effects vocabulary

News and EU policies share one typed vocabulary (`constants.EFFECT_KEYS`):

| Key | Meaning |
| --- | --- |
| `gdp_growth` | Percentage points added to quarterly growth |
| `gdp` | One-time percentage change to GDP level |
| `inflation` | Percentage points added to inflation pressure |
| `unemployment` | Percentage points added to unemployment |
| `living_standard` | Points added to living standard |
| `energy_cost` | Percentage change to the energy cost index |
| `treasury` | One-time billions added to the treasury |
| `population` | One-time percent change to population |
| `stability` | Points added to stability |
| `tech_level` | Points added to technology level |
| `military_strength` | Points added to military strength |
| `subsidy` | Billions of EU transfer income this turn |

`engine/effects.py` aggregates active news (unexpired, applied) and every enacted
EU policy that targets the country. General EU policies only bind member states.

Effect durations: `temporary` = 1 turn, `quarterly` = 2, `yearly` = 4,
`permanent` = until replaced.

---

## 9. News pipeline

```mermaid
flowchart LR
    RSS[Google News RSS] -->|requests| P[Parse XML]
    P --> C[Keyword classifier]
    C --> R[Impact rules]
    R --> S[Scale by strength]
    S --> DB[(news table)]
    P -.failure.-> F[Simulated stories]
    F --> DB
    DB --> E[engine/effects.py]
    E --> T[Turn engine]
```

1. Fetch up to 8 items per configured feed.
2. Strip HTML and classify into economy / energy / military / technology /
   healthcare / climate / politics / trade / migration.
3. Score impact strength from intensifier words and match against regex rules
   that emit typed effects (e.g. *“gas prices rise”* → `energy_cost +18`,
   `inflation +0.9`, `living_standard −1.5`).
4. Persist with duration; the turn engine applies and expires them.
5. If fewer than three real stories are obtained, simulated stories fill the feed
   so offline play still works.

The classifier and rules are intentionally simple and auditable; they are the
first place to extend for richer NLP.

---

## 10. AI boundary

Per `AI_SYSTEM.md`, the AI may generate **events, advisor opinions and diplomatic
messages** but must never modify the economy, the database, or compute taxes/GDP.

Implementation:

- `AIService.generate_event(country, turn)` → `{type, title, description}`
- `AIService.generate_advisor_opinion(country, topic)` → `{topic, opinion}`
- `AIService.generate_diplomatic_message(country, partner)` → `str`

The default provider is deterministic and offline. With
`ED_AI_PROVIDER=openai`, an OpenAI-compatible chat endpoint is used; failures fall
back silently to the offline generator. The turn engine is the only component
that persists the returned text.

---

## 11. European Union

- The commission may enact `regulation`, `subsidy` or `sanction` policies.
- Member states cast `for` / `against` / `abstain` votes.
- A proposal passes with a **60% population-and-GDP-weighted majority** and more
  `for` than `against` voters (`engine/eu.py`).
- Enacted policies feed the same effects system as news, but only affect member
  states unless a specific country is targeted.

---

## 12. Persistence and concurrency

- SQLite in **WAL** mode with a single shared connection and a re-entrant lock.
- Each turn is one explicit transaction (`BEGIN … COMMIT` / `ROLLBACK`).
- Reads during a transaction see uncommitted changes on the same connection,
  which the effect aggregator relies on.
- This is appropriate for a single-process game server. Multi-worker deployments
  would need PostgreSQL or a dedicated write queue.

---

## 13. Frontend architecture

```
web/src/
├── main.tsx            React root
├── App.tsx             shell, navigation, all mutations
├── api/client.ts       typed fetch wrapper + ApiError
├── types.ts            contract types
├── components/
│   ├── CountrySelect.tsx   nations grouped by difficulty
│   ├── Dashboard.tsx       KPI cards, living-standard gauge, turn report
│   ├── HistoryChart.tsx    hand-written SVG area chart with hover
│   ├── EconomyPanel.tsx    tax + budget sliders with total validation
│   ├── NewsFeed.tsx        category filters, effect badges, live refresh
│   ├── EUPanel.tsx         policy cards and voting
│   ├── RankingsPanel.tsx   leaderboards by category
│   ├── TurnControl.tsx     advance action and report
│   ├── AdvisorCorner.tsx   narrative signals and events
│   └── CollapseBanner.tsx  end-of-run state
├── utils/format.ts     formatting, bands, tones
└── styles.css          full design system
```

**State flow:** `App.tsx` owns the selected nation, dashboard payload and action
state. After any mutation (`new game`, `advance turn`, `save policies`,
`refresh news`, `vote`) it re-fetches `/api/dashboard`, which is the single source
of truth. This avoids client-side divergence from the simulation.

The charts are dependency-free SVG generated from `country_history`, keeping the
bundle small (`~60 kB` gzipped JS).

---

## 14. Security and configuration

- The API has no authentication: it is a local/single-player simulator. Do not
  expose it publicly without adding auth and rate limiting.
- CORS is permissive for development; restrict it for any hosted deployment.
- All secrets (`ED_AI_API_KEY`) come from the environment and are never stored in
  the database or committed.
- News and LLM input are treated as untrusted text; the engine only consumes
  numeric effects produced by local rules.

---

## 15. Extensibility

| Want to add… | Where |
| --- | --- |
| A new country | `server/app/seed_data.py` |
| A new economic lever | add column to `countries`, add to engine and `EconomyPanel` |
| A new effect type | `constants.EFFECT_KEYS`, `economy.py`, serializer |
| A new news rule | `server/app/services/news_service.py` regex tables |
| Diplomacy actions | add router + service; reuse `diplomatic_relations` |
| Elections / politics | new tables + a post-turn step in `engine/turn.py` |
| A real LLM | set `ED_AI_PROVIDER=openai` and key |

---

## 16. Known limitations

- AI nations use fixed tax/budget policy; only their indicators evolve.
- News effects are keyword-derived, not semantic.
- Single active save slot (one `game_state` row).
- No authentication, no multiplayer, no save export yet.
- Seed figures are approximate and rounded for gameplay.
