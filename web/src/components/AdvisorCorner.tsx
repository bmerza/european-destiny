import type { AdvisorOpinion, EventItem } from '../types';
import { fmtDate, titleCase } from '../utils/format';
import { BoltIcon, ClockIcon } from './icons';

interface AdvisorCornerProps {
  advisor: AdvisorOpinion[];
  events: EventItem[];
}

export default function AdvisorCorner({ advisor, events }: AdvisorCornerProps) {
  const opinions = [...advisor]
    .sort((a, b) => b.id - a.id)
    .slice(0, 5);
  const recentEvents = [...events]
    .sort((a, b) => b.turn - a.turn || b.id - a.id)
    .slice(0, 5);

  return (
    <section className="panel advisor" aria-labelledby="advisor-title">
      <div className="panel__header">
        <div>
          <div className="eyebrow">Intelligence desk</div>
          <h2 id="advisor-title">Advisor corner</h2>
        </div>
        <span className="panel__badge">{advisor.length + events.length} signals</span>
      </div>

      <div className="advisor__block">
        <h3>
          <BoltIcon size={15} /> Advisor opinions
        </h3>
        {opinions.length === 0 ? (
          <p className="muted small">Your advisors have not issued a briefing yet.</p>
        ) : (
          <ul className="opinion-list">
            {opinions.map((opinion) => (
              <li key={opinion.id} className="opinion-item">
                <div className="opinion-item__head">
                  <span className="opinion-topic">{titleCase(opinion.topic)}</span>
                  <span className="opinion-date">{fmtDate(opinion.created_at)}</span>
                </div>
                <p>{opinion.opinion}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="advisor__block">
        <h3>
          <ClockIcon size={15} /> Event log
        </h3>
        {recentEvents.length === 0 ? (
          <p className="muted small">No events have been recorded for this nation.</p>
        ) : (
          <ul className="event-log">
            {recentEvents.map((event: EventItem) => (
              <li key={event.id} className="event-log__item">
                <span className="event-log__turn">T{event.turn}</span>
                <div>
                  <div className="event-log__head">
                    <strong>{event.title}</strong>
                    <span className="event-type">{titleCase(event.type)}</span>
                  </div>
                  {event.description && <p>{event.description}</p>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
