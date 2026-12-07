import { useMemo, useState } from 'react';
import type { NewsCategory, NewsItem } from '../types';
import {
  ALL_NEWS_CATEGORIES,
  CATEGORY_COLORS,
  fmtDate,
  fmtSigned,
  titleCase,
} from '../utils/format';
import { ExternalLinkIcon, NewsIcon, RefreshIcon } from './icons';

interface NewsFeedProps {
  news: NewsItem[];
  refreshing: boolean;
  onRefresh: () => void;
}

type CategoryFilter = NewsCategory | 'all';

function safeTimestamp(value: string): number {
  const parsed = new Date(value).getTime();
  return Number.isNaN(parsed) ? 0 : parsed;
}

function validHttpUrl(value: string): boolean {
  try {
    const url = new URL(value);
    return url.protocol === 'http:' || url.protocol === 'https:';
  } catch {
    return false;
  }
}

export default function NewsFeed({ news, refreshing, onRefresh }: NewsFeedProps) {
  const [category, setCategory] = useState<CategoryFilter>('all');

  const sorted = useMemo(
    () => [...news].sort((a, b) => safeTimestamp(b.published_at) - safeTimestamp(a.published_at)),
    [news],
  );

  const visible = useMemo(
    () => (category === 'all' ? sorted : sorted.filter((item) => item.category === category)),
    [sorted, category],
  );

  const realCount = news.filter((item) => item.is_real).length;

  return (
    <div className="news-view">
      <div className="section-heading">
        <div>
          <div className="eyebrow">Global intelligence feed</div>
          <h2>News &amp; market signals</h2>
        </div>
        <button
          type="button"
          className="btn btn--primary"
          onClick={onRefresh}
          disabled={refreshing}
        >
          <RefreshIcon size={16} className={refreshing ? 'spin' : undefined} />
          {refreshing ? 'Fetching…' : 'Fetch live news'}
        </button>
      </div>

      <div className="news-toolbar">
        <div className="chip-row" role="group" aria-label="Filter news by category">
          <button
            type="button"
            className={`chip${category === 'all' ? ' chip--active' : ''}`}
            onClick={() => setCategory('all')}
            aria-pressed={category === 'all'}
          >
            All <span className="chip__count">{news.length}</span>
          </button>
          {ALL_NEWS_CATEGORIES.map((item) => {
            const count = news.filter((article) => article.category === item).length;
            if (count === 0 && category !== item) return null;
            return (
              <button
                key={item}
                type="button"
                className={`chip${category === item ? ' chip--active' : ''}`}
                onClick={() => setCategory(item)}
                aria-pressed={category === item}
              >
                {titleCase(item)} <span className="chip__count">{count}</span>
              </button>
            );
          })}
        </div>
        <div className="news-toolbar__stats">
          <span className="tag tag--real">Verified {realCount}</span>
          <span className="tag tag--sim">{news.length - realCount} simulated</span>
        </div>
      </div>

      {visible.length === 0 ? (
        <div className="panel empty-state">
          <NewsIcon size={28} />
          <h3>{news.length === 0 ? 'No signals in the feed' : 'Nothing in this category'}</h3>
          <p>
            {news.length === 0
              ? 'Fetch live news to populate the feed. If the wire is offline, the simulator generates a realistic fallback briefing.'
              : 'Choose another category to see the rest of the feed.'}
          </p>
        </div>
      ) : (
        <div className="news-list">
          {visible.map((item: NewsItem) => {
            const effectEntries = Object.entries(item.effects ?? {});
            const strength = Number.isFinite(item.impact_strength) ? item.impact_strength : 0;
            const impactTone = strength < 0 ? 'bad' : strength > 0 ? 'good' : 'neutral';
            return (
              <article className="news-card" key={item.id}>
                <div className="news-card__top">
                  <span
                    className="news-category"
                    style={{ color: CATEGORY_COLORS[item.category] ?? '#94a3b8' }}
                  >
                    {titleCase(item.category)}
                  </span>
                  <span className={`tag ${item.is_real ? 'tag--real' : 'tag--sim'}`}>
                    {item.is_real ? 'Live wire' : 'Simulated'}
                  </span>
                  {item.applied && <span className="tag tag--applied">Applied</span>}
                  <span className="news-card__date">{fmtDate(item.published_at)}</span>
                </div>

                <h3 className="news-card__title">{item.title}</h3>
                {item.summary && <p className="news-card__summary">{item.summary}</p>}

                <div className="news-card__impact">
                  <span className={`impact-badge impact-badge--${impactTone}`}>
                    {titleCase(item.impact_type || 'impact')}
                    <strong>{fmtSigned(strength, 1)}</strong>
                  </span>
                  <span className="impact-duration">{titleCase(item.impact_duration)}</span>
                  {item.turns_remaining !== null && (
                    <span className="impact-duration">{item.turns_remaining} turns left</span>
                  )}
                </div>

                {effectEntries.length > 0 && (
                  <div className="effect-list">
                    {effectEntries.map(([key, value]) => (
                      <span className="effect-chip" key={key}>
                        {titleCase(key)} <strong>{fmtSigned(value, 2)}</strong>
                      </span>
                    ))}
                  </div>
                )}

                <div className="news-card__footer">
                  <span>{item.source || 'Unattributed wire'}</span>
                  {(item.affected_countries ?? []).length > 0 && (
                    <span>Affects: {(item.affected_countries ?? []).join(', ')}</span>
                  )}
                  {validHttpUrl(item.url) && (
                    <a href={item.url} target="_blank" rel="noopener noreferrer">
                      Source <ExternalLinkIcon size={13} />
                    </a>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
