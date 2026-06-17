import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '@/api';
import type { Incident } from '@/api/types';
import SeverityBadge from '@/components/incidents/SeverityBadge';
import StatusBadge from '@/components/incidents/StatusBadge';
import LoadingSpinner from '@/components/ui/LoadingSpinner';
import EmptyState from '@/components/ui/EmptyState';
import { formatDateTime } from '@/utils/format';

export default function Incidents() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => {
    setLoading(true);
    api
      .listIncidents({ status: statusFilter || undefined, limit: 100 })
      .then((data) => setIncidents(data.items))
      .catch(() => setIncidents([]))
      .finally(() => setLoading(false));
  }, [statusFilter]);

  const openCount = incidents.filter((i) => i.status !== 'resolved').length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Incidents</h2>
          <p className="text-sm text-slate-400">
            Escalated anomalies with AI analysis · {openCount} open
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white focus:border-pulse-500 focus:outline-none"
        >
          <option value="">All statuses</option>
          <option value="open">Open</option>
          <option value="investigating">Investigating</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>

      <div className="card overflow-hidden p-0">
        {loading ? (
          <LoadingSpinner label="Loading incidents…" />
        ) : incidents.length === 0 ? (
          <EmptyState
            title="No incidents detected"
            description="Incidents are created when anomaly scores exceed the configured threshold."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="border-b border-slate-800 bg-slate-900/60">
                <tr>
                  <th className="px-6 py-3 font-medium text-slate-400">Title</th>
                  <th className="px-6 py-3 font-medium text-slate-400">Severity</th>
                  <th className="px-6 py-3 font-medium text-slate-400">Status</th>
                  <th className="px-6 py-3 font-medium text-slate-400">Type</th>
                  <th className="px-6 py-3 font-medium text-slate-400">Detected</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {incidents.map((incident) => (
                  <tr key={incident.id} className="transition hover:bg-slate-800/40">
                    <td className="px-6 py-4">
                      <Link
                        to={`/incidents/${incident.id}`}
                        className="font-medium text-pulse-500 hover:text-pulse-400"
                      >
                        {incident.title}
                      </Link>
                    </td>
                    <td className="px-6 py-4">
                      <SeverityBadge severity={incident.severity} />
                    </td>
                    <td className="px-6 py-4">
                      <StatusBadge status={incident.status} />
                    </td>
                    <td className="px-6 py-4 text-slate-400">{incident.detection_type}</td>
                    <td className="px-6 py-4 text-slate-400">
                      {formatDateTime(incident.detected_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
