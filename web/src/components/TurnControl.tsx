import type { GameState, TurnResult } from '../types';
import {
  fmt,
  fmtDate,
  fmtMoney,
  fmtPercent,
  fmtSigned,
  toneForDebt,
} from '../utils/format';
import { BoltIcon, ChevronRightIcon } from './icons';

interface TurnControlProps {
  game: GameState;
  result: TurnResult | null;
  advancing: boolean;
  disabled?: boolean;
  onAdvance: () => void;
}

export default function TurnControl({
  game,
  result,
  advancing,
  disabled = false,
  onAdvance,
}: TurnControlProps) {
  const locked = disabled || game.status !== 'active';
  const balanceTone = toneForDebt(Math.abs(result?.balance ?? 0));
  const messages = result?.messages ?? [];
  const quarterEvents = result?.events ?? [];

  return (
    <section className="panel turn-control" aria-labelledby="turn-control-title">
      <div className="panel__header">
        <div>
          <div className="eyebrow">Simulation control</div>
          <h2 id="turn-control-title">Advance the clock</h2>
        </div>
        <div className="turn-control__quarter">
          <span>TURN {game.current_turn}</span>
          <strong>{fmtDate(game.current_date)}</strong>
        </div>
      </div>

      <button
        type="button"
        className="btn btn--primary btn--advance"
        onClick={onAdvance}
        disabled={advancing || locked}
      >
        <BoltIcon size={20} />
        {advancing ? 'Processing quarter…' : locked ? 'Session closed' : 'Advance Turn'}
        {!advancing && !locked && <ChevronRightIcon size={18} />}
      </button>

      <p className="turn-control__hint">
        One turn equals one quarter. Taxes are collected, the budget is spent, the economy, news and
        EU decisions are processed, and advisors report back.
      </p>

      {result ? (
        <div className="turn-report">
          <div className="turn-report__head">
            <h3>Turn {result.turn} report</h3>
            <span>{fmtDate(result.date)}</span>
          </div>

          <div className="turn-report__grid">
            <div className="report-cell">
              <span>Revenue</span>
              <strong className="text-good">{fmtMoney(result.revenue)}</strong>
            </div>
            <div className="report-cell">
              <span>Expenses</span>
              <strong className="text-bad">{fmtMoney(result.expenses)}</strong>
            </div>
            <div className="report-cell">
              <span>Balance</span>
              <strong className={`text-${balanceTone}`}>{fmtMoney(result.balance)}</strong>
            </div>
            <div className="report-cell">
              <span>GDP growth</span>
              <strong className={result.gdp_growth >= 0 ? 'text-good' : 'text-bad'}>
                {fmtSigned(result.gdp_growth, 2)}%
              </strong>
            </div>
            <div className="report-cell">
              <span>Inflation</span>
              <strong>{fmtPercent(result.inflation)}</strong>
            </div>
            <div className="report-cell">
              <span>Unemployment</span>
              <strong>{fmtPercent(result.unemployment)}</strong>
            </div>
            <div className="report-cell">
              <span>Living standard</span>
              <strong className="text-accent">{fmt(result.living_standard)} / 100</strong>
            </div>
            <div className="report-cell">
              <span>News applied</span>
              <strong>{result.news_applied}</strong>
            </div>
          </div>

          {messages.length > 0 && (
            <div className="turn-report__messages">
              <h4>Executive summary</h4>
              <ul>
                {messages.map((message, index) => (
                  <li key={`${message}-${index}`}>{message}</li>
                ))}
              </ul>
            </div>
          )}

          {quarterEvents.length > 0 && (
            <div className="turn-report__events">
              <h4>Events this quarter</h4>
              <ul>
                {quarterEvents.map((event) => (
                  <li key={event.id}>
                    <span className="event-type">{event.type}</span>
                    <div>
                      <strong>{event.title}</strong>
                      {event.description && <p>{event.description}</p>}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <div className="turn-report turn-report--empty">
          No quarterly report yet. Advance the turn to see the full outcome of your decisions.
        </div>
      )}
    </section>
  );
}
