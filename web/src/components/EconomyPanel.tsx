import { useEffect, useRef, useState } from 'react';
import type { BudgetPolicy, Country, TaxPolicy } from '../types';
import type { PolicyUpdate } from '../api/client';
import { fmt, fmtMoney, tidy } from '../utils/format';
import { AlertIcon, CheckIcon, RefreshIcon } from './icons';

interface EconomyPanelProps {
  country: Country;
  saving: boolean;
  onSave: (payload: PolicyUpdate) => void;
}

interface TaxField {
  key: keyof TaxPolicy;
  label: string;
  hint: string;
  max: number;
}

interface BudgetField {
  key: keyof BudgetPolicy;
  label: string;
  hint: string;
}

const TAX_FIELDS: TaxField[] = [
  { key: 'income_tax', label: 'Income tax', hint: 'Consumption and personal investment', max: 70 },
  { key: 'profit_tax', label: 'Corporate profit tax', hint: 'Private investment and industry', max: 60 },
  { key: 'vat', label: 'Value added tax', hint: 'Fast, broad-based revenue', max: 40 },
  { key: 'customs', label: 'Customs duties', hint: 'Trade flows and competitiveness', max: 30 },
  { key: 'excise', label: 'Excise duties', hint: 'Fuel, alcohol, tobacco, energy', max: 60 },
  {
    key: 'collection_efficiency',
    label: 'Collection efficiency',
    hint: 'Administrative capacity — not a rate',
    max: 100,
  },
];

const BUDGET_FIELDS: BudgetField[] = [
  { key: 'education', label: 'Education', hint: 'Schools, universities, skills' },
  { key: 'healthcare', label: 'Healthcare', hint: 'Hospitals, prevention, capacity' },
  { key: 'infrastructure', label: 'Infrastructure', hint: 'Roads, rail, grids, housing' },
  { key: 'energy', label: 'Energy', hint: 'Generation, security, transition' },
  { key: 'research', label: 'Research', hint: 'R&D and innovation grants' },
  { key: 'defense', label: 'Defense', hint: 'Armed forces and procurement' },
  { key: 'social', label: 'Social protection', hint: 'Pensions, benefits, support' },
  { key: 'administration', label: 'Administration', hint: 'Public sector and institutions' },
  { key: 'debt_payment', label: 'Debt payment', hint: 'Interest and principal' },
];

function sumBudget(budget: BudgetPolicy): number {
  return (Object.keys(budget) as Array<keyof BudgetPolicy>).reduce(
    (total, key) => total + (Number.isFinite(budget[key]) ? budget[key] : 0),
    0,
  );
}

export default function EconomyPanel({ country, saving, onSave }: EconomyPanelProps) {
  const [tax, setTax] = useState<TaxPolicy>({ ...country.tax_policy });
  const [budget, setBudget] = useState<BudgetPolicy>({ ...country.budget_policy });
  const [dirty, setDirty] = useState(false);
  const loadedCountryId = useRef<number | null>(null);

  useEffect(() => {
    if (loadedCountryId.current !== country.id) {
      loadedCountryId.current = country.id;
      setTax({ ...country.tax_policy });
      setBudget({ ...country.budget_policy });
      setDirty(false);
      return;
    }
    if (!dirty) {
      setTax({ ...country.tax_policy });
      setBudget({ ...country.budget_policy });
    }
  }, [country, dirty]);

  const total = sumBudget(budget);
  const balanced = Math.abs(total - 100) < 0.05;
  const difference = tidy(100 - total);

  function updateTax(key: keyof TaxPolicy, value: number): void {
    setTax((previous) => ({ ...previous, [key]: value }));
    setDirty(true);
  }

  function updateBudget(key: keyof BudgetPolicy, value: number): void {
    setBudget((previous) => ({ ...previous, [key]: value }));
    setDirty(true);
  }

  function reset(): void {
    setTax({ ...country.tax_policy });
    setBudget({ ...country.budget_policy });
    setDirty(false);
  }

  function normalize(): void {
    if (total <= 0) return;
    const scale = 100 / total;
    const next = { ...budget };
    (Object.keys(next) as Array<keyof BudgetPolicy>).forEach((key) => {
      next[key] = tidy(next[key] * scale);
    });

    // Absorb one-decimal rounding drift into the largest category.
    const largest = (Object.keys(next) as Array<keyof BudgetPolicy>).reduce((best, key) =>
      next[key] > next[best] ? key : best,
    );
    next[largest] = tidy(next[largest] + tidy(100 - sumBudget(next)));

    setBudget(next);
    setDirty(true);
  }

  function save(): void {
    if (!balanced || !dirty || saving) return;
    onSave({ tax_policy: { ...tax }, budget_policy: { ...budget } });
  }

  return (
    <div className="economy-view">
      <div className="section-heading">
        <div>
          <div className="eyebrow">Fiscal command</div>
          <h2>Economy &amp; budget</h2>
        </div>
        <span className="section-heading__meta">
          Baseline GDP {fmtMoney(country.gdp, 0)} · Credit {country.credit_rating}
        </span>
      </div>

      <div className="economy-layout">
        <section className="panel" aria-labelledby="tax-policy-title">
          <div className="panel__header">
            <div>
              <div className="eyebrow">Revenue</div>
              <h2 id="tax-policy-title">Tax policy</h2>
            </div>
            <span className="panel__badge">6 levers</span>
          </div>
          <p className="panel__intro">
            GDP does not fill the treasury — taxation does. Higher rates raise revenue but can
            suppress consumption, investment and public satisfaction.
          </p>

          <div className="field-list">
            {TAX_FIELDS.map((field) => {
              const value = tax[field.key];
              return (
                <div className="slider-field" key={field.key}>
                  <div className="slider-field__head">
                    <label htmlFor={`tax-${field.key}`}>{field.label}</label>
                    <output htmlFor={`tax-${field.key}`}>{fmt(value)}%</output>
                  </div>
                  <input
                    id={`tax-${field.key}`}
                    type="range"
                    min={0}
                    max={field.max}
                    step={0.5}
                    value={value}
                    onChange={(event) => updateTax(field.key, Number(event.target.value))}
                    aria-describedby={`tax-${field.key}-hint`}
                  />
                  <p id={`tax-${field.key}-hint`} className="slider-field__hint">
                    {field.hint}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        <section className="panel" aria-labelledby="budget-policy-title">
          <div className="panel__header">
            <div>
              <div className="eyebrow">Allocation</div>
              <h2 id="budget-policy-title">Budget shares</h2>
            </div>
            <button type="button" className="btn btn--ghost btn--small" onClick={normalize}>
              <RefreshIcon size={14} /> Balance to 100
            </button>
          </div>
          <p className="panel__intro">
            Distribute 100% of the budget across national priorities. Every choice has a cost — and
            every percentage point must be accounted for.
          </p>

          <div className={`budget-total${balanced ? ' budget-total--valid' : ' budget-total--invalid'}`}>
            <div className="budget-total__head">
              <span>Total allocation</span>
              <strong>{fmt(total)}% / 100%</strong>
            </div>
            <div className="budget-total__bar" aria-hidden="true">
              <span style={{ width: `${Math.min(100, Math.max(0, total))}%` }} />
            </div>
            <div className="budget-total__message">
              {balanced ? (
                <span className="text-good">
                  <CheckIcon size={14} /> Budget is balanced — ready to save.
                </span>
              ) : (
                <span className="text-bad">
                  <AlertIcon size={14} />
                  {difference > 0
                    ? ` ${fmt(difference)}% still unallocated.`
                    : ` ${fmt(Math.abs(difference))}% over budget.`}
                </span>
              )}
            </div>
          </div>

          <div className="field-list field-list--budget">
            {BUDGET_FIELDS.map((field) => {
              const value = budget[field.key];
              return (
                <div className="slider-field slider-field--compact" key={field.key}>
                  <div className="slider-field__head">
                    <label htmlFor={`budget-${field.key}`}>{field.label}</label>
                    <output htmlFor={`budget-${field.key}`}>{fmt(value)}%</output>
                  </div>
                  <input
                    id={`budget-${field.key}`}
                    type="range"
                    min={0}
                    max={100}
                    step={0.5}
                    value={value}
                    onChange={(event) => updateBudget(field.key, Number(event.target.value))}
                    aria-describedby={`budget-${field.key}-hint`}
                  />
                  <p id={`budget-${field.key}-hint`} className="slider-field__hint">
                    {field.hint}
                  </p>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      <div className="save-bar">
        <div className="save-bar__status">
          <strong>{dirty ? 'Unsaved changes' : 'All changes saved'}</strong>
          <span>
            {balanced
              ? 'Policy changes take effect from the next quarterly turn.'
              : 'Fix the budget total before applying these policies.'}
          </span>
        </div>
        <div className="save-bar__actions">
          <button
            type="button"
            className="btn btn--ghost"
            onClick={reset}
            disabled={!dirty || saving}
          >
            Reset
          </button>
          <button
            type="button"
            className="btn btn--primary"
            onClick={save}
            disabled={!dirty || !balanced || saving}
          >
            {saving ? 'Saving…' : 'Save policies'}
          </button>
        </div>
      </div>
    </div>
  );
}
