import { useState } from 'react';
import AlertRow from '@/components/alerts/AlertRow';
import LoadingSpinner from '@/components/ui/LoadingSpinner';
import EmptyState from '@/components/ui/EmptyState';
import { useAlerts } from '@/hooks/useAlerts';

export default function Alerts() {
  const [statusFilter, setStatusFilter] = useState('');
  const { alerts, loading, error } = useAlerts(statusFilter || undefined);

  const firingCount = alerts.filter((a) => a.status === 'firing').length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Alerts</h2>
          <p className="text-sm text-slate-400">
            Detection alerts and escalation status · {firingCount} firing
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white focus:border-pulse-500 focus:outline-none"
        >
          <option value="">All statuses</option>
          <option value="firing">Firing</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="resolved">Resolved</option>
          <option value="suppressed">Suppressed</option>
        </select>
      </div>

      {error && (
        <div className="card border-red-900/50 bg-red-950/20 text-sm text-red-400">{error}</div>
      )}

      <div className="card">
        {loading ? (
          <LoadingSpinner label="Loading alerts…" />
        ) : alerts.length === 0 ? (
          <EmptyState
            title="No alerts found"
            description="Trigger the pipeline via POST /api/v1/alerts/test or ingest error logs."
          />
        ) : (
          <div className="space-y-3">
            {alerts.map((alert) => (
              <AlertRow
                key={alert.id}
                title={alert.title}
                severity={alert.severity}
                status={alert.status}
                firedAt={alert.fired_at}
                incidentId={alert.incident_id}
                score={
                  typeof alert.context?.score === 'number'
                    ? alert.context.score
                    : undefined
                }
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
