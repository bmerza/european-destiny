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
