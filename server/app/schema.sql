-- European Destiny — SQLite schema
-- A turn equals one quarter. Monetary values are in billions of EUR,
-- population is in millions, rates are in percent, indices are 0-100 unless noted.

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- Core country state (a denormalised per-turn snapshot: fast for simulation)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS countries (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    iso_code              TEXT NOT NULL UNIQUE,
    name                  TEXT NOT NULL,
    flag                  TEXT NOT NULL DEFAULT '',
    difficulty            TEXT NOT NULL CHECK (difficulty IN ('easy','medium','hard','very_hard')),
    region                TEXT NOT NULL DEFAULT 'Europe',

    population            REAL NOT NULL,   -- millions
    gdp                   REAL NOT NULL,   -- billions EUR
    debt_public           REAL NOT NULL,   -- billions EUR
    debt_external         REAL NOT NULL,   -- billions EUR
    inflation             REAL NOT NULL,   -- percent
    unemployment          REAL NOT NULL,   -- percent
    living_standard       REAL NOT NULL,   -- 0-100
    treasury              REAL NOT NULL,   -- billions EUR
    foreign_reserves      REAL NOT NULL,   -- billions EUR
    stability             REAL NOT NULL,   -- 0-100
    corruption            REAL NOT NULL,   -- 0-100 (higher = worse)
    credit_rating         TEXT NOT NULL DEFAULT 'BBB',
    tech_level            REAL NOT NULL,   -- 0-100
    military_strength     REAL NOT NULL,   -- 0-100
    energy_cost_index     REAL NOT NULL DEFAULT 100,
    population_growth     REAL NOT NULL DEFAULT 0,  -- natural growth, percent/year

    eu_member             INTEGER NOT NULL DEFAULT 0,
    nato_member           INTEGER NOT NULL DEFAULT 0,
    schengen              INTEGER NOT NULL DEFAULT 0,
    eurozone              INTEGER NOT NULL DEFAULT 0,

    -- Tax policy (percent rates)
    income_tax            REAL NOT NULL DEFAULT 22,
    profit_tax            REAL NOT NULL DEFAULT 20,
    vat                   REAL NOT NULL DEFAULT 21,
    customs               REAL NOT NULL DEFAULT 5,
    excise                REAL NOT NULL DEFAULT 8,
    collection_efficiency REAL NOT NULL DEFAULT 85,

    -- Budget policy (percent shares of the spending envelope, total = 100)
    education      REAL NOT NULL DEFAULT 12,
    healthcare     REAL NOT NULL DEFAULT 14,
    infrastructure REAL NOT NULL DEFAULT 12,
    energy         REAL NOT NULL DEFAULT 6,
    research       REAL NOT NULL DEFAULT 6,
    defense        REAL NOT NULL DEFAULT 10,
    social         REAL NOT NULL DEFAULT 18,
    administration REAL NOT NULL DEFAULT 8,
    debt_payment   REAL NOT NULL DEFAULT 14,

    collapsed  INTEGER NOT NULL DEFAULT 0,
    turn       INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

-- ---------------------------------------------------------------------------
-- Single active game session
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS game_state (
    id           INTEGER PRIMARY KEY CHECK (id = 1),
    country_id   INTEGER NOT NULL REFERENCES countries(id),
    current_turn INTEGER NOT NULL DEFAULT 1,
    current_date TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','collapsed','won')),
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);

-- ---------------------------------------------------------------------------
-- News: real (RSS) or simulated, with machine-readable economic effects
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS news (
    id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    title                  TEXT NOT NULL,
    source                 TEXT NOT NULL DEFAULT '',
    url                    TEXT NOT NULL DEFAULT '',
    summary                TEXT NOT NULL DEFAULT '',
    category               TEXT NOT NULL DEFAULT 'economy',
    impact_type            TEXT NOT NULL DEFAULT 'shock',
    impact_strength        REAL NOT NULL DEFAULT 0.5,   -- 0..1
    impact_duration        TEXT NOT NULL DEFAULT 'temporary'
                             CHECK (impact_duration IN ('temporary','quarterly','yearly','permanent')),
    effects_json           TEXT NOT NULL DEFAULT '{}',  -- {effect_key: magnitude}
    affected_countries_json TEXT NOT NULL DEFAULT '["ALL"]',
    published_at           TEXT NOT NULL,
    is_real                INTEGER NOT NULL DEFAULT 0,
    applied                INTEGER NOT NULL DEFAULT 0,
    turns_remaining        INTEGER,                     -- NULL = permanent
    turn_created           INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_news_active ON news(applied, turns_remaining);

-- ---------------------------------------------------------------------------
-- Player decisions (type + effects, per DATA_MODEL.md)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS player_decisions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    country_id   INTEGER NOT NULL REFERENCES countries(id),
    type         TEXT NOT NULL,
    effects_json TEXT NOT NULL DEFAULT '{}',
    description  TEXT NOT NULL DEFAULT '',
    turn         INTEGER NOT NULL,
    applied      INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_decisions_country ON player_decisions(country_id, turn);

-- ---------------------------------------------------------------------------
-- EU commission policies, votes and their effects
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS eu_policies (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    title                 TEXT NOT NULL,
    type                  TEXT NOT NULL CHECK (type IN ('regulation','subsidy','sanction')),
    description           TEXT NOT NULL DEFAULT '',
    effects_json          TEXT NOT NULL DEFAULT '{}',
    target_countries_json TEXT NOT NULL DEFAULT '["ALL"]',
    status                TEXT NOT NULL DEFAULT 'proposed'
                            CHECK (status IN ('proposed','enacted','rejected')),
    enacted_turn          INTEGER,
    created_at            TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS eu_votes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_id  INTEGER NOT NULL REFERENCES eu_policies(id) ON DELETE CASCADE,
    country_id INTEGER NOT NULL REFERENCES countries(id),
    vote       TEXT NOT NULL CHECK (vote IN ('for','against','abstain')),
    UNIQUE(policy_id, country_id)
);

-- ---------------------------------------------------------------------------
-- AI-generated narrative content (never touches economy — see AI_SYSTEM.md)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    country_id  INTEGER NOT NULL REFERENCES countries(id),
    type        TEXT NOT NULL,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    turn        INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_country ON events(country_id, turn);

CREATE TABLE IF NOT EXISTS advisor_opinions (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    country_id INTEGER NOT NULL REFERENCES countries(id),
    topic      TEXT NOT NULL,
    opinion    TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS diplomatic_relations (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    country_a      INTEGER NOT NULL REFERENCES countries(id),
    country_b      INTEGER NOT NULL REFERENCES countries(id),
    relation_score REAL NOT NULL DEFAULT 0,   -- -100..100
    alliance       INTEGER NOT NULL DEFAULT 0,
    trade_agreement INTEGER NOT NULL DEFAULT 0,
    status         TEXT NOT NULL DEFAULT 'neutral',
    updated_at     TEXT NOT NULL,
    UNIQUE(country_a, country_b)
);

-- ---------------------------------------------------------------------------
-- Simulation history: time series + per-turn accounting + leaderboards
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS country_history (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    country_id      INTEGER NOT NULL REFERENCES countries(id),
    turn            INTEGER NOT NULL,
    date            TEXT NOT NULL,
    gdp             REAL NOT NULL,
    inflation       REAL NOT NULL,
    unemployment    REAL NOT NULL,
    living_standard REAL NOT NULL,
    population      REAL NOT NULL,
    debt_public     REAL NOT NULL,
    treasury        REAL NOT NULL,
    UNIQUE(country_id, turn)
);
CREATE INDEX IF NOT EXISTS idx_history_country ON country_history(country_id, turn);

CREATE TABLE IF NOT EXISTS turn_log (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    country_id   INTEGER NOT NULL REFERENCES countries(id),
    turn         INTEGER NOT NULL,
    revenue      REAL NOT NULL,
    expenses     REAL NOT NULL,
    balance      REAL NOT NULL,
    gdp_growth   REAL NOT NULL,
    news_applied INTEGER NOT NULL,
    detail_json  TEXT NOT NULL DEFAULT '{}',
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ranking_snapshots (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    turn       INTEGER NOT NULL,
    category   TEXT NOT NULL,
    country_id INTEGER NOT NULL REFERENCES countries(id),
    value      REAL NOT NULL,
    rank       INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_rankings_cat ON ranking_snapshots(turn, category, rank);

-- ---------------------------------------------------------------------------
-- Convenience view
-- ---------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_country_summary AS
SELECT id, iso_code, name, flag, difficulty,
       population, gdp,
       (gdp * 1000.0 / population) AS gdp_per_capita,
       inflation, unemployment, living_standard,
       eu_member, nato_member, eurozone, collapsed, turn
FROM countries;
