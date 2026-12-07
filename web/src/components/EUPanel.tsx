import { useState } from 'react';
import type { EUPolicy, EUVote } from '../types';
import { fmtSigned, titleCase } from '../utils/format';
import { GlobeIcon, ShieldIcon } from './icons';

interface EUPanelProps {
  policies: EUPolicy[];
  countryId: number;
  euMember: boolean;
  votingId: number | null;
  onVote: (policyId: number, vote: EUVote['vote']) => void;
}

type StatusFilter = 'all' | EUPolicy['status'];

type VoteOption = EUVote['vote'];

const VOTE_OPTIONS: VoteOption[] = ['for', 'against', 'abstain'];

interface Tally {
  for: number;
  against: number;
  abstain: number;
  total: number;
}

function tallyVotes(policy: EUPolicy): Tally {
  const result: Tally = { for: 0, against: 0, abstain: 0, total: 0 };
  (policy.votes ?? []).forEach((vote) => {
    if (vote.vote === 'for') result.for += 1;
    else if (vote.vote === 'against') result.against += 1;
    else if (vote.vote === 'abstain') result.abstain += 1;
    else return;
    result.total += 1;
  });
  return result;
}

export default function EUPanel({
  policies,
  countryId,
  euMember,
  votingId,
  onVote,
}: EUPanelProps) {
  const [filter, setFilter] = useState<StatusFilter>('all');

  const visible = filter === 'all' ? policies : policies.filter((policy) => policy.status === filter);
  const counts: Record<StatusFilter, number> = {
    all: policies.length,
    proposed: policies.filter((policy) => policy.status === 'proposed').length,
    enacted: policies.filter((policy) => policy.status === 'enacted').length,
    rejected: policies.filter((policy) => policy.status === 'rejected').length,
  };

  return (
    <div className="eu-view">
      <div className="section-heading">
        <div>
          <div className="eyebrow">Brussels council</div>
          <h2>European Union</h2>
        </div>
        <span className="section-heading__meta">
          {euMember ? 'Full voting member' : 'Non-member observer'}
        </span>
      </div>

      {!euMember && (
        <div className="notice" role="status">
          <GlobeIcon size={18} />
          <p>
            Your nation is not a member of the European Union. You can monitor council files, but
            only member states may cast votes.
          </p>
        </div>
      )}

      <div className="chip-row" role="group" aria-label="Filter EU policies by status">
        {(['all', 'proposed', 'enacted', 'rejected'] as StatusFilter[]).map((status) => (
          <button
            key={status}
            type="button"
            className={`chip${filter === status ? ' chip--active' : ''}`}
            onClick={() => setFilter(status)}
            aria-pressed={filter === status}
          >
            {titleCase(status)} <span className="chip__count">{counts[status]}</span>
          </button>
        ))}
      </div>

      {visible.length === 0 ? (
        <div className="panel empty-state">
          <ShieldIcon size={28} />
          <h3>No EU files on the desk</h3>
          <p>Council proposals and their voting records will appear here when they are tabled.</p>
        </div>
      ) : (
        <div className="eu-list">
          {visible.map((policy) => {
            const tally = tallyVotes(policy);
            const votes = policy.votes ?? [];
            const targets = policy.target_countries ?? [];
            const myVote = votes.find((vote) => vote.country_id === countryId)?.vote;
            const effects = Object.entries(policy.effects ?? {});
            const canVote = euMember && policy.status === 'proposed' && votingId === null;

            return (
              <article className="eu-card" key={policy.id}>
                <div className="eu-card__head">
                  <div className="eu-card__badges">
                    <span className={`status-badge status-badge--${policy.status}`}>
                      {titleCase(policy.status)}
                    </span>
                    <span className={`type-badge type-badge--${policy.type}`}>
                      {titleCase(policy.type)}
                    </span>
                  </div>
                  <span className="eu-card__id">FILE {String(policy.id).padStart(3, '0')}</span>
                </div>

                <h3>{policy.title}</h3>
                {policy.description && <p className="eu-card__description">{policy.description}</p>}

                {effects.length > 0 && (
                  <div className="effect-list">
                    {effects.map(([key, value]) => (
                      <span className="effect-chip" key={key}>
                        {titleCase(key)} <strong>{fmtSigned(value, 2)}</strong>
                      </span>
                    ))}
                  </div>
                )}

                {targets.length > 0 && (
                  <p className="eu-card__targets">
                    <span>Targets:</span> {targets.join(', ')}
                  </p>
                )}

                <div className="vote-section">
                  <div className="vote-section__head">
                    <strong>Council tally</strong>
                    <span>{tally.total} vote{tally.total === 1 ? '' : 's'} cast</span>
                  </div>
                  {tally.total > 0 && (
                    <div className="vote-bar" aria-hidden="true">
                      <span className="vote-bar__for" style={{ width: `${(tally.for / tally.total) * 100}%` }} />
                      <span className="vote-bar__abstain" style={{ width: `${(tally.abstain / tally.total) * 100}%` }} />
                      <span className="vote-bar__against" style={{ width: `${(tally.against / tally.total) * 100}%` }} />
                    </div>
                  )}
                  <div className="vote-legend">
                    <span className="text-good">For {tally.for}</span>
                    <span className="text-muted">Abstain {tally.abstain}</span>
                    <span className="text-bad">Against {tally.against}</span>
                  </div>
                </div>

                <div className="vote-actions">
                  <span className="vote-actions__label">
                    {myVote ? `Your vote: ${myVote}` : 'Cast your vote'}
                  </span>
                  <div className="vote-actions__buttons" role="group" aria-label={`Vote on ${policy.title}`}>
                    {VOTE_OPTIONS.map((option) => (
                      <button
                        key={option}
                        type="button"
                        className={`btn btn--vote btn--vote-${option}${myVote === option ? ' btn--vote-active' : ''}`}
                        onClick={() => onVote(policy.id, option)}
                        disabled={!canVote}
                        aria-pressed={myVote === option}
                      >
                        {titleCase(option)}
                      </button>
                    ))}
                  </div>
                  {policy.status !== 'proposed' && (
                    <span className="vote-actions__note">Voting is closed for this file.</span>
                  )}
                  {votingId === policy.id && (
                    <span className="vote-actions__note">Recording your vote…</span>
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
