# European Destiny — API Contract (v1)

Shared contract between the FastAPI backend (`server/`) and the React frontend (`web/`).
All endpoints are prefixed with `/api`. All request/response bodies are JSON.

## Conventions

- Money values (`gdp`, `debt_public`, `treasury`, ...) are in **billions of EUR**.
- Rates (`inflation`, `unemployment`, `tax rates`, `budget shares`) are in **percent** (e.g. `19.5` means 19.5%).
- `living_standard`, `stability` are on a **0–100** scale.
- A **turn = one quarter**. `current_date` advances by 3 months per turn.
- `id` values are integers.

## TypeScript types (copy into `web/src/types.ts`)

```ts
export type Difficulty = 'easy' | 'medium' | 'hard' | 'very_hard';
export type NewsCategory = 'economy' | 'energy' | 'military' | 'technology' | 'healthcare' | 'climate' | 'politics' | 'trade' | 'migration';
export type ImpactDuration = 'temporary' | 'quarterly' | 'yearly' | 'permanent';

export interface TaxPolicy {
  income_tax: number; profit_tax: number; vat: number;
  customs: number; excise: number; collection_efficiency: number;
}
export interface BudgetPolicy {
  education: number; healthcare: number; infrastructure: number;
  energy: number; research: number; defense: number;
  social: number; administration: number; debt_payment: number;
}
export interface CountrySummary {
  id: number; iso_code: string; name: string; difficulty: Difficulty;
  living_standard: number; gdp: number; gdp_per_capita: number;
  inflation: number; unemployment: number; population: number; // population in millions
  eu_member: boolean; nato_member: boolean; eurozone: boolean; flag: string;
}
export interface Country extends CountrySummary {
  debt_public: number; debt_external: number; treasury: number;
  foreign_reserves: number; stability: number; corruption: number;
  credit_rating: string; tech_level: number; military_strength: number;
  energy_cost_index: number; population_growth: number;
  tax_policy: TaxPolicy; budget_policy: BudgetPolicy;
  turn: number; collapsed: boolean;
}
export interface HistoryPoint {
  turn: number; date: string; gdp: number; inflation: number;
  unemployment: number; living_standard: number; population: number;
  debt_public: number; treasury: number;
}
export interface NewsItem {
  id: number; title: string; source: string; url: string; summary: string;
  category: NewsCategory; impact_type: string; impact_strength: number;
  impact_duration: ImpactDuration; effects: Record<string, number>;
  affected_countries: string[]; published_at: string;
  is_real: boolean; turns_remaining: number | null; applied: boolean;
}
export interface EUVote { country_id: number; vote: 'for' | 'against' | 'abstain'; }
export interface EUPolicy {
  id: number; title: string; type: 'regulation' | 'subsidy' | 'sanction';
  description: string; effects: Record<string, number>;
  target_countries: string[]; status: 'proposed' | 'enacted' | 'rejected';
  enacted_turn: number | null; votes: EUVote[];
}
export interface EventItem {
  id: number; country_id: number; type: string; title: string;
  description: string; turn: number; created_at: string;
}
export interface AdvisorOpinion {
  id: number; country_id: number; topic: string; opinion: string; created_at: string;
}
export interface RankingRow {
  rank: number; country_id: number; country_name: string;
  category: string; value: number;
}
export interface TurnResult {
  turn: number; date: string; country_id: number;
  revenue: number; expenses: number; balance: number;
  gdp_growth: number; inflation: number; unemployment: number;
  living_standard: number; news_applied: number;
  messages: string[]; events: EventItem[];
}
export interface GameState {
  id: number; country_id: number; current_turn: number;
  current_date: string; status: 'active' | 'collapsed' | 'won';
  created_at: string; updated_at: string;
}
export interface CollapseStatus { collapsed: boolean; reasons: string[]; }
export interface Dashboard {
  country: Country; history: HistoryPoint[]; latest_turn: TurnResult | null;
  news: NewsItem[]; events: EventItem[]; rankings: RankingRow[];
  eu_policies: EUPolicy[]; advisor: AdvisorOpinion[];
  collapse_status: CollapseStatus; game: GameState;
}
```

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health` | Health check `{status, name, version}` (also at `/api/health`; `/` serves the built SPA when present) |
| GET | `/api/countries` | List all countries (`CountrySummary[]`) |
| GET | `/api/countries/{country_id}` | Full country detail (`Country`) |
| GET | `/api/countries/{country_id}/history` | Time series (`HistoryPoint[]`) |
| PUT | `/api/countries/{country_id}/policies` | Set tax/budget policy. Body `{tax_policy?, budget_policy?}` → `Country` |
| POST | `/api/game/new` | Body `{country_id}` → `GameState`. Resets sim for that country. |
| GET | `/api/game/state` | Current game (`GameState`) |
| POST | `/api/game/turn` | Advance one quarter → `TurnResult` |
| GET | `/api/decisions?country_id=` | List player decisions |
| POST | `/api/decisions` | Body `{country_id, type, effects?, description?}` → decision |
| GET | `/api/news?category=&limit=` | News feed |
| POST | `/api/news/refresh` | Fetch real news (offline fallback generates simulated news) → `{fetched, inserted}` |
| GET | `/api/eu/policies` | EU policies with votes |
| POST | `/api/eu/policies` | Commission enacts policy `{title, type, description, effects, target_countries}` → `EUPolicy` |
| POST | `/api/eu/policies/{id}/vote` | Body `{country_id, vote}` → `EUPolicy` |
| GET | `/api/rankings?category=living_standard&limit=10` | Leaderboard |
| GET | `/api/events?country_id=` | AI-generated events |
| GET | `/api/dashboard?country_id=` | Aggregated view for the main screen → `Dashboard` |

## Error format

`{ "detail": "human readable message" }` with appropriate HTTP status (400/404/...).

## Frontend behaviour

- On load: `GET /api/countries`, let user pick a country, then `POST /api/game/new` and `GET /api/dashboard`.
- "Advance turn" calls `POST /api/game/turn`, then refreshes `/api/dashboard`.
- Policy sliders call `PUT /api/countries/{id}/policies` (budget shares must total 100).
- Poll `POST /api/news/refresh` manually from the news panel.
