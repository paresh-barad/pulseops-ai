import { Link } from 'react-router-dom';
import type { Incident } from '@/api/types';
import SeverityBadge from '@/components/incidents/SeverityBadge';
import StatusBadge from '@/components/incidents/StatusBadge';
import EmptyState from '@/components/ui/EmptyState';
import { formatDateTime } from '@/utils/format';

interface RecentIncidentsProps {
  incidents: Incident[];
}

export default function RecentIncidents({ incidents }: RecentIncidentsProps) {
  return (
    <div className="card">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-sm font-medium text-slate-300">Recent Incidents</h3>
        <Link to="/incidents" className="text-xs text-pulse-500 hover:text-pulse-400">
          View all →
        </Link>
      </div>
      {incidents.length === 0 ? (
        <EmptyState
          title="No incidents yet"
          description="Incidents appear when anomaly detection triggers the alert workflow."
        />
      ) : (
        <div className="divide-y divide-slate-800">
          {incidents.map((incident) => (
            <Link
              key={incident.id}
              to={`/incidents/${incident.id}`}
              className="flex items-center justify-between gap-4 py-3 transition hover:bg-slate-800/30 -mx-2 px-2 rounded-lg"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium text-white">{incident.title}</p>
                <p className="mt-0.5 text-xs text-slate-500">
                  {formatDateTime(incident.detected_at)} · {incident.detection_type}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <SeverityBadge severity={incident.severity} />
                <StatusBadge status={incident.status} />
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
