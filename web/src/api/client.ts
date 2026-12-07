import type {
  BudgetPolicy,
  Country,
  CountrySummary,
  Dashboard,
  EUPolicy,
  EUVote,
  EventItem,
  GameState,
  HistoryPoint,
  NewsItem,
  RankingRow,
  TaxPolicy,
  TurnResult,
} from '../types';

const BASE_URL = '/api';

/** Error thrown for any non-2xx response or unreachable API. */
export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (init?.body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError('Cannot reach the simulation server. Check that the API is running.', 0);
  }

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}.`;
    try {
      const body: unknown = await response.json();
      if (isRecord(body)) {
        if (typeof body.detail === 'string') detail = body.detail;
        else if (typeof body.message === 'string') detail = body.message;
        else if (typeof body.error === 'string') detail = body.error;
      }
    } catch {
      // Keep the generic status-based message when the body isn't JSON.
    }
    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError('The server returned an invalid response.', response.status);
  }
}

function query(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') {
      search.set(key, String(value));
    }
  });
  const encoded = search.toString();
  return encoded ? `?${encoded}` : '';
}

/* -------------------------------------------------------------------------- */
/* Countries                                                                  */
/* -------------------------------------------------------------------------- */

export function getCountries(): Promise<CountrySummary[]> {
  return request<CountrySummary[]>('/countries');
}

export function getCountry(countryId: number): Promise<Country> {
  return request<Country>(`/countries/${countryId}`);
}

export function getHistory(countryId: number): Promise<HistoryPoint[]> {
  return request<HistoryPoint[]>(`/countries/${countryId}/history`);
}

export interface PolicyUpdate {
  tax_policy?: TaxPolicy;
  budget_policy?: BudgetPolicy;
}

export function updatePolicies(countryId: number, body: PolicyUpdate): Promise<Country> {
  return request<Country>(`/countries/${countryId}/policies`, {
    method: 'PUT',
    body: JSON.stringify(body),
  });
}

/* -------------------------------------------------------------------------- */
/* Game                                                                       */
/* -------------------------------------------------------------------------- */

export function startGame(countryId: number): Promise<GameState> {
  return request<GameState>('/game/new', {
    method: 'POST',
    body: JSON.stringify({ country_id: countryId }),
  });
}

export function getGameState(): Promise<GameState> {
  return request<GameState>('/game/state');
}

export function advanceTurn(): Promise<TurnResult> {
  return request<TurnResult>('/game/turn', { method: 'POST' });
}

/* -------------------------------------------------------------------------- */
/* News                                                                       */
/* -------------------------------------------------------------------------- */

export interface NewsQuery {
  category?: string;
  limit?: number;
}

export function getNews(params: NewsQuery = {}): Promise<NewsItem[]> {
  return request<NewsItem[]>(`/news${query({ category: params.category, limit: params.limit })}`);
}

export interface NewsRefreshResult {
  fetched: number;
  inserted: number;
}

export function refreshNews(): Promise<NewsRefreshResult> {
  return request<NewsRefreshResult>('/news/refresh', { method: 'POST' });
}

/* -------------------------------------------------------------------------- */
/* European Union                                                             */
/* -------------------------------------------------------------------------- */

export function getEUPolicies(): Promise<EUPolicy[]> {
  return request<EUPolicy[]>('/eu/policies');
}

export interface EUPolicyDraft {
  title: string;
  type: EUPolicy['type'];
  description: string;
  effects: Record<string, number>;
  target_countries: string[];
}

export function createEUPolicy(draft: EUPolicyDraft): Promise<EUPolicy> {
  return request<EUPolicy>('/eu/policies', {
    method: 'POST',
    body: JSON.stringify(draft),
  });
}

export function voteEUPolicy(policyId: number, vote: EUVote): Promise<EUPolicy> {
  return request<EUPolicy>(`/eu/policies/${policyId}/vote`, {
    method: 'POST',
    body: JSON.stringify(vote),
  });
}

/* -------------------------------------------------------------------------- */
/* Rankings, events, aggregate dashboard                                      */
/* -------------------------------------------------------------------------- */

export function getRankings(category = 'living_standard', limit = 10): Promise<RankingRow[]> {
  return request<RankingRow[]>(`/rankings${query({ category, limit })}`);
}

export function getEvents(countryId?: number): Promise<EventItem[]> {
  return request<EventItem[]>(`/events${query({ country_id: countryId })}`);
}

/** Primary helper used by the app shell: the whole screen in one request. */
export function getDashboard(countryId: number): Promise<Dashboard> {
  return request<Dashboard>(`/dashboard${query({ country_id: countryId })}`);
}

/* -------------------------------------------------------------------------- */
/* Errors                                                                     */
/* -------------------------------------------------------------------------- */

export function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return 'An unexpected error occurred.';
}
