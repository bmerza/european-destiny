import type { RankingRow } from '../types';
import { RANKING_CATEGORIES, fmt, fmtInt, fmtMoney, rankingUnit, titleCase } from '../utils/format';
import { TrophyIcon } from './icons';

interface RankingsPanelProps {
  rows: RankingRow[];
  category: string;
  countryId: number;
  loading: boolean;
  onCategoryChange: (category: string) => void;
}

function formatValue(value: number, category: string): string {
  if (!Number.isFinite(value)) return '—';
  if (category === 'gdp' || category === 'debt_public') return fmtMoney(value, 0);
  if (category === 'gdp_per_capita') return `€${fmtInt(value)}`;
  if (category === 'population') return `${fmt(value)}M`;
  return fmt(value, 1);
}

export default function RankingsPanel({
  rows,
  category,
  countryId,
  loading,
  onCategoryChange,
}: RankingsPanelProps) {
  const label = RANKING_CATEGORIES.find((item) => item.value === category)?.label ?? titleCase(category);
  const unit = rankingUnit(category);

  return (
    <div className="rankings-view">
      <div className="section-heading">
        <div>
          <div className="eyebrow">European standings</div>
          <h2>Rankings</h2>
        </div>
        <span className="section-heading__meta">{label}{unit ? ` · ${unit}` : ''}</span>
      </div>

      <div className="chip-row" role="group" aria-label="Select ranking category">
        {RANKING_CATEGORIES.map((item) => (
          <button
            key={item.value}
            type="button"
            className={`chip${category === item.value ? ' chip--active' : ''}`}
            onClick={() => onCategoryChange(item.value)}
            aria-pressed={category === item.value}
          >
            {item.label}
          </button>
        ))}
      </div>

      <section className="panel table-panel" aria-labelledby="rankings-table-title">
        <div className="panel__header">
          <div>
            <div className="eyebrow">Leaderboard</div>
            <h2 id="rankings-table-title">{label}</h2>
          </div>
          {category === 'debt_public' && (
            <span className="panel__badge">Lower is better</span>
          )}
        </div>

        {loading ? (
          <div className="empty-state">
            <p>Loading standings…</p>
          </div>
        ) : rows.length === 0 ? (
          <div className="empty-state">
            <TrophyIcon size={28} />
            <h3>No standings available</h3>
            <p>Rankings will appear once the simulator has data for this category.</p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="ranking-table">
              <thead>
                <tr>
                  <th scope="col">Rank</th>
                  <th scope="col">Nation</th>
                  <th scope="col" className="ranking-table__numeric">
                    {label}
                  </th>
                  <th scope="col">Relative</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row: RankingRow) => {
                  const isPlayer = row.country_id === countryId;
                  const topValue = Math.max(...rows.map((item) => Math.abs(item.value)), 0);
                  const width = topValue > 0 ? (Math.abs(row.value) / topValue) * 100 : 0;
                  return (
                    <tr key={`${row.category}-${row.country_id}`} className={isPlayer ? 'ranking-table__row--player' : ''}>
                      <td>
                        <span className={`rank-medal rank-medal--${row.rank <= 3 ? row.rank : 'other'}`}>
                          {row.rank}
                        </span>
                      </td>
                      <td>
                        <span className="ranking-table__nation">
                          {row.country_name}
                          {isPlayer && <span className="player-tag">YOU</span>}
                        </span>
                      </td>
                      <td className="ranking-table__numeric">
                        <strong>{formatValue(row.value, category)}</strong>
                      </td>
                      <td>
                        <span className="ranking-bar" aria-hidden="true">
                          <span style={{ width: `${Math.max(2, width)}%` }} />
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
