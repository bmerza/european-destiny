import type { CountrySummary, Difficulty } from '../types';
import {
  DIFFICULTY_ORDER,
  difficultyLabel,
  flagEmoji,
  fmtMoney,
  fmtPercent,
  livingStandardBand,
} from '../utils/format';
import { ArrowRightIcon, ShieldIcon } from './icons';

interface CountrySelectProps {
  countries: CountrySummary[];
  selectedId: number | null;
  busy?: boolean;
  onSelect: (countryId: number) => void;
}

const DIFFICULTY_BLURB: Record<Difficulty, string> = {
  easy: 'Strong economies, high living standards, deep reserves.',
  medium: 'Real opportunities balanced by structural challenges.',
  hard: 'Limited markets, lean investment, constant pressure.',
  very_hard: 'Severe geopolitical risk and major constraints.',
};

export default function CountrySelect({
  countries,
  selectedId,
  busy = false,
  onSelect,
}: CountrySelectProps) {
  const grouped = DIFFICULTY_ORDER.map((difficulty) => ({
    difficulty,
    countries: countries.filter((country) => country.difficulty === difficulty),
  })).filter((group) => group.countries.length > 0);

  return (
    <section className="country-select" aria-labelledby="country-select-title">
      <div className="country-select__intro">
        <div className="eyebrow">
          <ShieldIcon size={14} /> Strategic command · Nation selection
        </div>
        <h1 id="country-select-title">Choose your nation</h1>
        <p>
          Every country starts from real economic and demographic data. Your briefing changes
          completely depending on the flag you raise — pick your challenge and take the helm.
        </p>
      </div>

      {grouped.length === 0 ? (
        <div className="panel empty-state">
          <p>No nations are available from the simulation server yet.</p>
        </div>
      ) : (
        grouped.map((group) => {
          const band = livingStandardBand(
            group.countries.reduce((sum, country) => sum + country.living_standard, 0) /
              group.countries.length,
          );
          return (
            <div className="difficulty-group" key={group.difficulty}>
              <div className="difficulty-group__head">
                <div className="difficulty-group__title">
                  <span className={`difficulty-dot difficulty-dot--${group.difficulty}`} />
                  <h2>{difficultyLabel(group.difficulty)}</h2>
                  <span className="difficulty-group__count">{group.countries.length} nations</span>
                </div>
                <p>{DIFFICULTY_BLURB[group.difficulty]}</p>
                <span className="difficulty-group__accent" style={{ background: band.color }} />
              </div>

              <div
                className="country-grid"
                role="group"
                aria-label={`${difficultyLabel(group.difficulty)} difficulty nations`}
              >
                {group.countries.map((country) => {
                  const selected = country.id === selectedId;
                  const countryBand = livingStandardBand(country.living_standard);
                  return (
                    <button
                      key={country.id}
                      type="button"
                      className={`country-card${selected ? ' country-card--selected' : ''}`}
                      onClick={() => onSelect(country.id)}
                      disabled={busy}
                      aria-pressed={selected}
                    >
                      <span className="country-card__flag" aria-hidden="true">
                        {flagEmoji(country.flag, country.iso_code)}
                      </span>
                      <span className="country-card__body">
                        <span className="country-card__name">{country.name}</span>
                        <span className="country-card__meta">
                          <span style={{ color: countryBand.color }}>
                            LS {country.living_standard.toFixed(0)}
                          </span>
                          <span className="dot-separator">·</span>
                          <span>{fmtMoney(country.gdp, 0)}</span>
                          <span className="dot-separator">·</span>
                          <span>{fmtPercent(country.inflation)} inflation</span>
                        </span>
                      </span>
                      <span className="country-card__go" aria-hidden="true">
                        <ArrowRightIcon size={16} />
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })
      )}
    </section>
  );
}
