import { useState } from 'react';
import type { Dashboard as DashboardData, TurnResult } from '../types';
import {
  LIVING_STANDARD_BANDS,
  clamp,
  fmt,
  fmtDate,
  fmtInt,
  fmtMoney,
  fmtPercent,
  fmtSigned,
  inflationStatus,
  livingStandardBand,
  toneForDebt,
  unemploymentTone,
} from '../utils/format';
import AdvisorCorner from './AdvisorCorner';
import HistoryChart from './HistoryChart';
import type { ChartMetric } from './HistoryChart';
import TurnControl from './TurnControl';

interface DashboardProps {
  dashboard: DashboardData;
  report: TurnResult | null;
  advancing: boolean;
  onAdvance: () => void;
}

type Tone = 'good' | 'warning' | 'bad' | 'neutral' | 'accent';

interface KpiCardProps {
  label: string;
  value: string;
  detail: string;
  tone?: Tone;
}

function KpiCard({ label, value, detail, tone = 'neutral' }: KpiCardProps) {
  return (
    <div className={`kpi-card kpi-card--${tone}`}>
      <span className="kpi-card__label">{label}</span>
      <strong className="kpi-card__value">{value}</strong>
      <span className="kpi-card__detail">{detail}</span>
    </div>
  );
}

const METRICS: Array<{ key: ChartMetric; label: string; color: string }> = [
  { key: 'living_standard', label: 'Living standard', color: '#2dd4bf' },
  { key: 'gdp', label: 'GDP', color: '#38bdf8' },
  { key: 'inflation', label: 'Inflation', color: '#f5b73d' },
  { key: 'unemployment', label: 'Unemployment', color: '#f472b6' },
];

export default function DashboardView({ dashboard, report, advancing, onAdvance }: DashboardProps) {
  const [metric, setMetric] = useState<ChartMetric>('living_standard');
  const {
    country,
    history = [],
    latest_turn,
    events = [],
    advisor = [],
    game,
  } = dashboard;
  const latestReport = report ?? latest_turn;

  const band = livingStandardBand(country.living_standard);
  const inflation = inflationStatus(country.inflation);
  const activeMetric = METRICS.find((item) => item.key === metric) ?? METRICS[0];

  const previous = history.length > 1 ? history[history.length - 2] : null;
  const delta = previous ? country.living_standard - previous.living_standard : null;

  return (
    <div className="dashboard-view">
      <div className="section-heading">
        <div>
          <div className="eyebrow">Situation overview</div>
          <h2>National dashboard</h2>
        </div>
        <span className="section-heading__meta">
          Latest data · {fmtDate(game.current_date)}
        </span>
      </div>

      <div className="kpi-grid">
        <KpiCard
          label="Living standard"
          value={fmt(country.living_standard)}
          detail={band.label}
          tone="accent"
        />
        <KpiCard
          label="GDP"
          value={fmtMoney(country.gdp, 0)}
          detail={`€${fmtInt(country.gdp_per_capita)} per capita`}
        />
        <KpiCard
          label="Inflation"
          value={fmtPercent(country.inflation)}
          detail={inflation.label}
          tone={inflation.tone === 'good' ? 'good' : inflation.tone === 'bad' ? 'bad' : inflation.tone === 'warning' ? 'warning' : 'neutral'}
        />
        <KpiCard
          label="Unemployment"
          value={fmtPercent(country.unemployment)}
          detail={country.unemployment < 5 ? 'Labour market tight' : country.unemployment < 10 ? 'Near natural rate' : 'Slack in labour market'}
          tone={unemploymentTone(country.unemployment)}
        />
        <KpiCard
          label="Population"
          value={`${fmt(country.population)}M`}
          detail={`${fmtSigned(country.population_growth, 2)}% growth`}
        />
        <KpiCard
          label="Stability"
          value={`${fmt(country.stability, 0)} / 100`}
          detail={`Credit rating ${country.credit_rating}`}
          tone={country.stability >= 70 ? 'good' : country.stability >= 40 ? 'warning' : 'bad'}
        />
        <KpiCard
          label="Public debt"
          value={fmtMoney(country.debt_public, 0)}
          detail={`External ${fmtMoney(country.debt_external, 0)}`}
          tone={toneForDebt((country.debt_public / Math.max(country.gdp, 1)) * 100)}
        />
        <KpiCard
          label="Treasury"
          value={fmtMoney(country.treasury)}
          detail={`Reserves ${fmtMoney(country.foreign_reserves, 0)}`}
        />
      </div>

      <div className="dashboard-primary">
        <section className="panel gauge-panel" aria-labelledby="gauge-title">
          <div className="panel__header">
            <div>
              <div className="eyebrow">Primary indicator</div>
              <h2 id="gauge-title">Living standard</h2>
            </div>
            {delta !== null && (
              <span className={`delta-pill ${delta >= 0 ? 'delta-pill--up' : 'delta-pill--down'}`}>
                {fmtSigned(delta)} QoQ
              </span>
            )}
          </div>

          <div className="gauge-value" style={{ color: band.color }}>
            {fmt(country.living_standard)}
            <small>/100</small>
          </div>
          <div className="gauge-band" style={{ color: band.color }}>
            {band.label}
          </div>
          <p className="gauge-description">{band.description}</p>

          <div
            className="gauge-track"
            role="meter"
            aria-label="Living standard out of 100"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={country.living_standard}
          >
            {LIVING_STANDARD_BANDS.map((segment) => (
              <span
                key={segment.key}
                className="gauge-track__segment"
                style={{
                  flexGrow: segment.max - segment.min,
                  background: `linear-gradient(180deg, ${segment.color}38, ${segment.color}0f)`,
                  borderRight: `1px solid ${segment.color}55`,
                }}
              />
            ))}
            <span
              className="gauge-track__marker"
              style={{ left: `${clamp(country.living_standard, 0, 100)}%` }}
            >
              <span className="gauge-track__marker-dot" style={{ background: band.color }} />
            </span>
          </div>
          <div className="gauge-scale" aria-hidden="true">
            {[0, 20, 40, 60, 80, 100].map((tick) => (
              <span key={tick}>{tick}</span>
            ))}
          </div>

          <div className="intel-list">
            <div className="intel-row">
              <span>EU member</span>
              <strong>{country.eu_member ? 'Yes' : 'No'}</strong>
            </div>
            <div className="intel-row">
              <span>NATO member</span>
              <strong>{country.nato_member ? 'Yes' : 'No'}</strong>
            </div>
            <div className="intel-row">
              <span>Eurozone</span>
              <strong>{country.eurozone ? 'Yes' : 'No'}</strong>
            </div>
            <div className="intel-row">
              <span>Corruption index</span>
              <strong>{fmt(country.corruption)} / 100</strong>
            </div>
            <div className="intel-row">
              <span>Technology level</span>
              <strong>{fmt(country.tech_level, 0)} / 100</strong>
            </div>
            <div className="intel-row">
              <span>Military strength</span>
              <strong>{fmt(country.military_strength, 0)} / 100</strong>
            </div>
            <div className="intel-row">
              <span>Energy cost index</span>
              <strong>{fmt(country.energy_cost_index)}</strong>
            </div>
          </div>
        </section>

        <section className="panel chart-panel" aria-labelledby="chart-title">
          <div className="panel__header panel__header--stack">
            <div>
              <div className="eyebrow">Historical record</div>
              <h2 id="chart-title">Quarterly trajectory</h2>
            </div>
            <div className="metric-tabs" role="tablist" aria-label="Chart metric">
              {METRICS.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  role="tab"
                  aria-selected={metric === item.key}
                  className={`metric-tab${metric === item.key ? ' metric-tab--active' : ''}`}
                  onClick={() => setMetric(item.key)}
                >
                  <span className="metric-tab__dot" style={{ background: item.color }} />
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          <div className="chart-legend">
            <span className="chart-legend__swatch" style={{ background: activeMetric.color }} />
            <span>{activeMetric.label}</span>
            <span className="chart-legend__count">
              {history.length} {history.length === 1 ? 'data point' : 'data points'}
            </span>
          </div>

          <HistoryChart data={history} metric={metric} color={activeMetric.color} height={252} />
        </section>
      </div>

      <div className="dashboard-secondary">
        <TurnControl
          game={game}
          result={latestReport}
          advancing={advancing}
          disabled={dashboard.collapse_status?.collapsed ?? false}
          onAdvance={onAdvance}
        />
        <AdvisorCorner advisor={advisor} events={events} />
      </div>
    </div>
  );
}
