import { useEffect, useState } from 'react';
import type { ComponentType } from 'react';
import type { CountrySummary, Dashboard, EUVote, RankingRow, TurnResult } from './types';
import {
  advanceTurn,
  getCountries,
  getDashboard,
  getErrorMessage,
  getRankings,
  refreshNews,
  startGame,
  updatePolicies,
  voteEUPolicy,
} from './api/client';
import type { PolicyUpdate } from './api/client';
import CollapseBanner from './components/CollapseBanner';
import CountrySelect from './components/CountrySelect';
import DashboardView from './components/Dashboard';
import EconomyPanel from './components/EconomyPanel';
import EUPanel from './components/EUPanel';
import NewsFeed from './components/NewsFeed';
import RankingsPanel from './components/RankingsPanel';
import {
  GlobeIcon,
  GridIcon,
  NewsIcon,
  SlidersIcon,
  TrophyIcon,
} from './components/icons';
import { flagEmoji, fmtDate, livingStandardBand } from './utils/format';

type TabKey = 'dashboard' | 'economy' | 'news' | 'eu' | 'rankings';
type ActionKey = 'turn' | 'policies' | 'news' | 'vote' | 'rankings';

type IconComponent = ComponentType<{ size?: number; className?: string }>;

interface TabDefinition {
  key: TabKey;
  label: string;
  icon: IconComponent;
}

const TABS: TabDefinition[] = [
  { key: 'dashboard', label: 'Dashboard', icon: GridIcon },
  { key: 'economy', label: 'Economy', icon: SlidersIcon },
  { key: 'news', label: 'News', icon: NewsIcon },
  { key: 'eu', label: 'European Union', icon: GlobeIcon },
  { key: 'rankings', label: 'Rankings', icon: TrophyIcon },
];

export default function App() {
  const [countries, setCountries] = useState<CountrySummary[]>([]);
  const [countriesLoading, setCountriesLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [rankings, setRankings] = useState<RankingRow[]>([]);
  const [rankingCategory, setRankingCategory] = useState('living_standard');
  const [loading, setLoading] = useState(false);
  const [action, setAction] = useState<ActionKey | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>('dashboard');
  const [turnReport, setTurnReport] = useState<TurnResult | null>(null);
  const [votingPolicyId, setVotingPolicyId] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    setCountriesLoading(true);

    getCountries()
      .then((list) => {
        if (!cancelled) setCountries(Array.isArray(list) ? list : []);
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(getErrorMessage(reason));
      })
      .finally(() => {
        if (!cancelled) setCountriesLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  async function loadDashboard(countryId: number): Promise<Dashboard> {
    const data = await getDashboard(countryId);
    setDashboard(data);
    setRankings(rankingCategory === 'living_standard' ? data.rankings ?? [] : rankings);
    setTurnReport((previous) => previous ?? data.latest_turn ?? null);
    return data;
  }

  async function handleSelect(countryId: number): Promise<void> {
    setError(null);
    setNotice(null);
    setTurnReport(null);
    setSelectedId(countryId);
    setDashboard(null);
    setLoading(true);
    try {
      await startGame(countryId);
      await loadDashboard(countryId);
      setActiveTab('dashboard');
    } catch (reason: unknown) {
      setError(getErrorMessage(reason));
    } finally {
      setLoading(false);
    }
  }

  async function handleAdvance(): Promise<void> {
    if (selectedId === null || action) return;
    setAction('turn');
    setError(null);
    setNotice(null);
    try {
      const result = await advanceTurn();
      setTurnReport(result);
      await loadDashboard(selectedId);
      setActiveTab('dashboard');
      setNotice(`Turn ${result.turn} processed · ${fmtDate(result.date)}.`);
    } catch (reason: unknown) {
      setError(getErrorMessage(reason));
    } finally {
      setAction(null);
    }
  }

  async function handleSavePolicies(payload: PolicyUpdate): Promise<void> {
    if (selectedId === null) return;
    setAction('policies');
    setError(null);
    setNotice(null);
    try {
      await updatePolicies(selectedId, payload);
      await loadDashboard(selectedId);
      setNotice('Policies saved. New rates take effect from the next turn.');
    } catch (reason: unknown) {
      setError(getErrorMessage(reason));
    } finally {
      setAction(null);
    }
  }

  async function handleRefreshNews(): Promise<void> {
    if (selectedId === null) return;
    setAction('news');
    setError(null);
    setNotice(null);
    try {
      const result = await refreshNews();
      await loadDashboard(selectedId);
      setNotice(`News refresh complete · ${result.inserted ?? 0} new item(s) inserted.`);
    } catch (reason: unknown) {
      setError(getErrorMessage(reason));
    } finally {
      setAction(null);
    }
  }

  async function handleVote(policyId: number, vote: EUVote['vote']): Promise<void> {
    if (selectedId === null || action) return;
    setAction('vote');
    setVotingPolicyId(policyId);
    setError(null);
    setNotice(null);
    try {
      await voteEUPolicy(policyId, { country_id: selectedId, vote });
      await loadDashboard(selectedId);
      setNotice('Your vote has been recorded in Brussels.');
    } catch (reason: unknown) {
      setError(getErrorMessage(reason));
    } finally {
      setVotingPolicyId(null);
      setAction(null);
    }
  }

  async function handleRankingCategory(category: string): Promise<void> {
    setRankingCategory(category);
    setAction('rankings');
    setError(null);
    try {
      const rows = await getRankings(category, 20);
      setRankings(Array.isArray(rows) ? rows : []);
    } catch (reason: unknown) {
      setError(getErrorMessage(reason));
    } finally {
      setAction(null);
    }
  }

  function handleRestart(): void {
    setSelectedId(null);
    setDashboard(null);
    setRankings([]);
    setTurnReport(null);
    setVotingPolicyId(null);
    setError(null);
    setNotice(null);
    setActiveTab('dashboard');
  }

  const country = dashboard?.country ?? null;
  const band = country ? livingStandardBand(country.living_standard) : null;
  const busy = loading || action !== null;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" aria-label="European Destiny">
          <span className="brand__mark" aria-hidden="true">
            ED
          </span>
          <span className="brand__text">
            <strong>EUROPEAN DESTINY</strong>
            <small>STRATEGIC COMMAND</small>
          </span>
        </div>

        {country && dashboard ? (
          <div className="topbar__nation">
            <span className="topbar__flag" aria-hidden="true">
              {flagEmoji(country.flag, country.iso_code)}
            </span>
            <div className="topbar__nation-info">
              <strong>{country.name}</strong>
              <span>
                TURN {dashboard.game.current_turn} · {fmtDate(dashboard.game.current_date)}
              </span>
            </div>
            <span className="topbar__ls" style={{ color: band?.color }} title="Living standard">
              LS {country.living_standard.toFixed(1)}
            </span>
          </div>
        ) : (
          <div className="topbar__nation topbar__nation--empty">
            <span>No nation selected</span>
          </div>
        )}

        <div className="topbar__actions">
          {country && (
            <button type="button" className="btn btn--ghost btn--small" onClick={handleRestart}>
              Switch nation
            </button>
          )}
          <button
            type="button"
            className="btn btn--primary btn--small"
            onClick={handleAdvance}
            disabled={
              !dashboard ||
              busy ||
              dashboard.game.status !== 'active' ||
              dashboard.collapse_status?.collapsed === true
            }
          >
            {action === 'turn' ? 'Processing…' : 'Advance Turn'}
          </button>
        </div>
      </header>

      {notice && (
        <div className="notice-banner" role="status">
          <span>{notice}</span>
          <button type="button" onClick={() => setNotice(null)} aria-label="Dismiss notification">
            ×
          </button>
        </div>
      )}

      {error && (
        <div className="error-banner" role="alert">
          <span>
            <strong>Simulation error:</strong> {error}
          </span>
          <button type="button" onClick={() => setError(null)} aria-label="Dismiss error">
            ×
          </button>
        </div>
      )}

      {selectedId === null || (!dashboard && !loading) ? (
        <CountrySelectView
          countries={countries}
          loading={countriesLoading}
          selectedId={selectedId}
          busy={busy}
          onSelect={handleSelect}
          onRetry={() => window.location.reload()}
        />
      ) : (
        <div className="workspace">
          <nav className="sidenav" aria-label="Main navigation">
            <div className="sidenav__label">OPERATIONS</div>
            <ul>
              {TABS.map((tab) => {
                const Icon = tab.icon;
                const active = activeTab === tab.key;
                return (
                  <li key={tab.key}>
                    <button
                      type="button"
                      className={`nav-item${active ? ' nav-item--active' : ''}`}
                      onClick={() => setActiveTab(tab.key)}
                      aria-current={active ? 'page' : undefined}
                    >
                      <Icon size={18} />
                      <span>{tab.label}</span>
                    </button>
                  </li>
                );
              })}
            </ul>
            <div className="sidenav__footer">
              <span className="status-dot" /> SIMULATION ONLINE
              <small>Quarterly tick engine v1</small>
            </div>
          </nav>

          <main className="main-content">
            {loading || !dashboard ? (
              <div className="loading-screen">
                <div className="loading-screen__pulse" />
                <h2>Establishing secure link…</h2>
                <p>Loading the national briefing and historical record.</p>
              </div>
            ) : (
              <>
                <CollapseBanner
                  collapse={dashboard.collapse_status}
                  onRestart={handleRestart}
                />
                {activeTab === 'dashboard' && (
                  <DashboardView
                    dashboard={dashboard}
                    report={turnReport}
                    advancing={action === 'turn'}
                    onAdvance={handleAdvance}
                  />
                )}
                {activeTab === 'economy' && (
                  <EconomyPanel
                    country={dashboard.country}
                    saving={action === 'policies'}
                    onSave={handleSavePolicies}
                  />
                )}
                {activeTab === 'news' && (
                  <NewsFeed
                    news={dashboard.news ?? []}
                    refreshing={action === 'news'}
                    onRefresh={handleRefreshNews}
                  />
                )}
                {activeTab === 'eu' && (
                  <EUPanel
                    policies={dashboard.eu_policies ?? []}
                    countryId={dashboard.country.id}
                    euMember={dashboard.country.eu_member}
                    votingId={votingPolicyId}
                    onVote={handleVote}
                  />
                )}
                {activeTab === 'rankings' && (
                  <RankingsPanel
                    rows={rankings}
                    category={rankingCategory}
                    countryId={dashboard.country.id}
                    loading={action === 'rankings'}
                    onCategoryChange={handleRankingCategory}
                  />
                )}
              </>
            )}
          </main>
        </div>
      )}

      <footer className="app-footer">
        <span>EUROPEAN DESTINY · A living simulation of European affairs</span>
        <span>Data shown is modelled for strategic play</span>
      </footer>
    </div>
  );
}

interface CountrySelectViewProps {
  countries: CountrySummary[];
  loading: boolean;
  selectedId: number | null;
  busy: boolean;
  onSelect: (countryId: number) => void;
  onRetry: () => void;
}

function CountrySelectView({
  countries,
  loading,
  selectedId,
  busy,
  onSelect,
  onRetry,
}: CountrySelectViewProps) {
  if (loading) {
    return (
      <main className="loading-screen loading-screen--page">
        <div className="loading-screen__pulse" />
        <h2>Contacting the registry…</h2>
        <p>Retrieving the European nations file.</p>
      </main>
    );
  }

  if (countries.length === 0) {
    return (
      <main className="loading-screen loading-screen--page">
        <h2>No nations available</h2>
        <p>The simulation registry returned an empty list. Check the API and try again.</p>
        <button type="button" className="btn btn--primary" onClick={onRetry}>
          Retry connection
        </button>
      </main>
    );
  }

  return (
    <main className="selection-page">
      <CountrySelect
        countries={countries}
        selectedId={selectedId}
        busy={busy}
        onSelect={onSelect}
      />
    </main>
  );
}
