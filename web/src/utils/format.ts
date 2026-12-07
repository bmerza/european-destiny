import type { Difficulty, NewsCategory } from '../types';

export function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

export function fmt(value: number | undefined | null, digits = 1): string {
  if (!isFiniteNumber(value)) return '—';
  return value.toLocaleString('en-US', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function fmtInt(value: number | undefined | null): string {
  if (!isFiniteNumber(value)) return '—';
  return Math.round(value).toLocaleString('en-US');
}

export function fmtSigned(value: number | undefined | null, digits = 1): string {
  if (!isFiniteNumber(value)) return '—';
  const sign = value > 0 ? '+' : '';
  return `${sign}${fmt(value, digits)}`;
}

/** Money is denominated in billions of EUR throughout the API. */
export function fmtMoney(value: number | undefined | null, digits = 1): string {
  if (!isFiniteNumber(value)) return '—';
  return `€${fmt(value, digits)}B`;
}

export function fmtPercent(value: number | undefined | null, digits = 1): string {
  if (!isFiniteNumber(value)) return '—';
  return `${fmt(value, digits)}%`;
}

export function fmtDate(value: string | undefined | null): string {
  if (!value) return '—';
  if (/^\d{4}-Q[1-4]$/i.test(value)) return value.replace('-', ' ');
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function titleCase(value: string): string {
  return value
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

const DIFFICULTY_LABELS: Record<Difficulty, string> = {
  easy: 'Easy',
  medium: 'Medium',
  hard: 'Hard',
  very_hard: 'Very Hard',
};

export function difficultyLabel(value: Difficulty): string {
  return DIFFICULTY_LABELS[value] ?? titleCase(String(value));
}

export const DIFFICULTY_ORDER: Difficulty[] = ['easy', 'medium', 'hard', 'very_hard'];

/** Accept either an emoji flag or a two-letter ISO code from the API. */
export function flagEmoji(flag: string | undefined, isoCode?: string): string {
  const toRegional = (code: string): string =>
    code
      .toUpperCase()
      .split('')
      .filter((char) => char >= 'A' && char <= 'Z')
      .map((char) => String.fromCodePoint(127397 + char.charCodeAt(0)))
      .join('');

  if (flag && /^[A-Za-z]{2}$/.test(flag.trim())) return toRegional(flag.trim());
  if (flag && flag.trim().length > 0) return flag.trim();
  if (isoCode && /^[A-Za-z]{2}$/.test(isoCode)) return toRegional(isoCode);
  return '🇪🇺';
}

export interface Band {
  key: 'failed' | 'poor' | 'developing' | 'advanced' | 'prosperous';
  label: string;
  description: string;
  color: string;
  min: number;
  max: number;
}

export const LIVING_STANDARD_BANDS: Band[] = [
  {
    key: 'failed',
    label: 'Failed State',
    description: 'Basic services and public order are breaking down.',
    color: '#ef4444',
    min: 0,
    max: 20,
  },
  {
    key: 'poor',
    label: 'Poor',
    description: 'Living conditions are difficult for most citizens.',
    color: '#f97316',
    min: 20,
    max: 40,
  },
  {
    key: 'developing',
    label: 'Developing',
    description: 'Real progress, but services and infrastructure still lag.',
    color: '#f5b73d',
    min: 40,
    max: 60,
  },
  {
    key: 'advanced',
    label: 'Advanced',
    description: 'Strong institutions and broadly high quality of life.',
    color: '#2dd4bf',
    min: 60,
    max: 80,
  },
  {
    key: 'prosperous',
    label: 'Prosperous',
    description: 'Exceptional wellbeing and resilient public institutions.',
    color: '#5eead4',
    min: 80,
    max: 100,
  },
];

export function livingStandardBand(value: number): Band {
  const safe = Math.max(0, Math.min(100, isFiniteNumber(value) ? value : 0));
  return (
    LIVING_STANDARD_BANDS.find((band) => safe >= band.min && safe < band.max) ??
    LIVING_STANDARD_BANDS[LIVING_STANDARD_BANDS.length - 1]
  );
}

export type Tone = 'good' | 'warning' | 'bad' | 'neutral';

export interface InflationStatus {
  label: string;
  tone: Tone;
}

/** 2% ideal, 10% problematic, 20% severe crisis (per the balance model). */
export function inflationStatus(value: number): InflationStatus {
  if (!isFiniteNumber(value)) return { label: 'Unknown', tone: 'neutral' };
  if (value < 0) return { label: 'Deflation risk', tone: 'warning' };
  if (value < 3) return { label: 'Ideal', tone: 'good' };
  if (value < 10) return { label: 'Moderate', tone: 'neutral' };
  if (value < 20) return { label: 'Problematic', tone: 'warning' };
  return { label: 'Severe crisis', tone: 'bad' };
}

export function unemploymentTone(value: number): Tone {
  if (value < 5) return 'good';
  if (value < 10) return 'neutral';
  if (value < 18) return 'warning';
  return 'bad';
}

export function toneForDebt(value: number): Tone {
  if (value < 40) return 'good';
  if (value < 80) return 'neutral';
  if (value < 130) return 'warning';
  return 'bad';
}

export const CATEGORY_COLORS: Record<NewsCategory, string> = {
  economy: '#38bdf8',
  energy: '#fbbf24',
  military: '#f87171',
  technology: '#a78bfa',
  healthcare: '#34d399',
  climate: '#4ade80',
  politics: '#f472b6',
  trade: '#22d3ee',
  migration: '#fb923c',
};

export const ALL_NEWS_CATEGORIES: NewsCategory[] = [
  'economy',
  'energy',
  'military',
  'technology',
  'healthcare',
  'climate',
  'politics',
  'trade',
  'migration',
];

export const RANKING_CATEGORIES = [
  { value: 'living_standard', label: 'Living Standard', unit: 'pts' },
  { value: 'gdp', label: 'GDP', unit: '€B' },
  { value: 'gdp_per_capita', label: 'GDP / Capita', unit: '€' },
  { value: 'stability', label: 'Stability', unit: 'pts' },
  { value: 'tech_level', label: 'Technology', unit: 'pts' },
  { value: 'military_strength', label: 'Military', unit: 'pts' },
  { value: 'population', label: 'Population', unit: 'M' },
  { value: 'debt_public', label: 'Public Debt', unit: '€B' },
];

export function rankingUnit(category: string): string {
  return RANKING_CATEGORIES.find((item) => item.value === category)?.unit ?? '';
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

/** Round to one decimal to avoid floating point slider drift. */
export function tidy(value: number): number {
  return Math.round(value * 10) / 10;
}
