import type { CollapseStatus } from '../types';
import { AlertIcon, ArrowRightIcon } from './icons';

interface CollapseBannerProps {
  collapse: CollapseStatus;
  onRestart: () => void;
}

export default function CollapseBanner({ collapse, onRestart }: CollapseBannerProps) {
  if (!collapse.collapsed) return null;

  return (
    <section className="collapse-banner" role="alert" aria-labelledby="collapse-title">
      <div className="collapse-banner__icon" aria-hidden="true">
        <AlertIcon size={26} />
      </div>
      <div className="collapse-banner__content">
        <div className="eyebrow eyebrow--danger">Critical situation · Session ended</div>
        <h2 id="collapse-title">Your nation has collapsed</h2>
        <p>
          The institutions no longer hold. Review the failure report below, then take command of a
          different nation.
        </p>
        {collapse.reasons.length > 0 && (
          <ul className="collapse-banner__reasons">
            {collapse.reasons.map((reason, index) => (
              <li key={`${reason}-${index}`}>{reason}</li>
            ))}
          </ul>
        )}
      </div>
      <button type="button" className="btn btn--danger-ghost" onClick={onRestart}>
        Start a new nation <ArrowRightIcon size={16} />
      </button>
    </section>
  );
}
