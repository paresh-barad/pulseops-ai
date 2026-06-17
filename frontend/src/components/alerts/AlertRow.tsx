import { Link } from 'react-router-dom';
import SeverityBadge from '@/components/incidents/SeverityBadge';
import { formatDateTime } from '@/utils/format';

interface AlertStatusBadgeProps {
  status: string;
}

export function AlertStatusBadge({ status }: AlertStatusBadgeProps) {
  const styles: Record<string, string> = {
    firing: 'bg-red-900/40 text-red-300',
    acknowledged: 'bg-amber-900/40 text-amber-300',
    resolved: 'bg-emerald-900/40 text-emerald-300',
    suppressed: 'bg-slate-700 text-slate-300',
  };
  return (
    <span className={`badge capitalize ${styles[status] ?? styles.firing}`}>{status}</span>
  );
}

interface AlertRowProps {
  title: string;
  severity: string;
  status: string;
  firedAt: string;
  incidentId: string | null;
  score?: number;
}

export default function AlertRow({
  title,
  severity,
  status,
  firedAt,
  incidentId,
  score,
}: AlertRowProps) {
  return (
    <div className="flex items-start justify-between gap-4 rounded-lg border border-slate-800 bg-slate-900/40 p-4 transition hover:border-slate-700">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <SeverityBadge severity={severity} />
          <AlertStatusBadge status={status} />
          {score !== undefined && (
            <span className="text-xs text-slate-500">Score {score.toFixed(0)}</span>
          )}
        </div>
        <p className="mt-2 font-medium text-white">{title}</p>
        <p className="mt-1 text-xs text-slate-500">Fired {formatDateTime(firedAt)}</p>
      </div>
      {incidentId && (
        <Link
          to={`/incidents/${incidentId}`}
          className="shrink-0 text-sm text-pulse-500 hover:text-pulse-400"
        >
          View incident →
        </Link>
      )}
    </div>
  );
}
