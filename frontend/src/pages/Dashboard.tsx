import { Link } from 'react-router-dom';
import AreaChartCard from '@/components/charts/AreaChartCard';
import AlertTimeline from '@/components/charts/AlertTimeline';
import StatCard from '@/components/charts/StatCard';
import RecentIncidents from '@/components/dashboard/RecentIncidents';
import LoadingSpinner from '@/components/ui/LoadingSpinner';
import { useDashboard } from '@/hooks/useDashboard';
import { formatDateTime } from '@/utils/format';

function formatHour(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
}

function buildAlertTimeline(alerts: { fired_at: string }[]) {
  const buckets = new Map<string, number>();
  alerts.forEach((alert) => {
    const hour = new Date(alert.fired_at);
    hour.setMinutes(0, 0, 0);
    const key = hour.toISOString();
    buckets.set(key, (buckets.get(key) ?? 0) + 1);
  });
  return Array.from(buckets.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .slice(-12)
    .map(([iso, count]) => ({ name: formatHour(iso), count }));
}

export default function Dashboard() {
  const { metrics, trends, alerts, incidents, loading, error, refetch } = useDashboard();

  if (loading) {
    return <LoadingSpinner label="Loading dashboard…" />;
  }

  if (error) {
    return (
      <div className="card border-amber-800/50 bg-amber-950/20">
        <p className="text-amber-400">Unable to load dashboard: {error}</p>
        <p className="mt-2 text-sm text-slate-400">
          Ensure the API is running at{' '}
          <code className="text-slate-300">{import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}</code>
        </p>
        <button type="button" onClick={refetch} className="btn-primary mt-4">
          Retry
        </button>
      </div>
    );
  }

  const platform = metrics?.platform;
  const firingAlerts = alerts.filter((a) => a.status === 'firing');
  const errorTrendData =
    trends?.points.map((point) => ({
      name: formatHour(point.timestamp),
      value: Number(point.error_percentage.toFixed(1)),
    })) ?? [];

  const alertTimelineData = buildAlertTimeline(alerts);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white">Dashboard</h2>
          <p className="text-sm text-slate-400">
            Real-time observability overview
            {metrics?.computed_at && (
              <span className="text-slate-500"> · Updated {formatDateTime(metrics.computed_at)}</span>
            )}
          </p>
        </div>
        <button type="button" onClick={refetch} className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 hover:bg-slate-800">
          Refresh
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Total Logs"
          value={platform?.total_logs ?? 0}
          subtitle={`${platform?.logs_per_minute.toFixed(1) ?? 0} / min`}
        />
        <StatCard
          title="Error Count"
          value={platform?.total_errors ?? 0}
          subtitle={`${platform?.error_percentage.toFixed(1) ?? 0}% error rate`}
          trend={(platform?.error_percentage ?? 0) > 5 ? 'up' : 'down'}
        />
        <StatCard
          title="Alert Count"
          value={firingAlerts.length}
          subtitle={`${alerts.length} total alerts`}
          trend={firingAlerts.length > 0 ? 'up' : 'neutral'}
        />
        <StatCard
          title="Service Health Score"
          value={platform ? `${platform.health_score.toFixed(0)}` : '—'}
          subtitle={platform && platform.health_score >= 80 ? 'Healthy' : 'Needs attention'}
          trend={platform && platform.health_score >= 80 ? 'down' : 'up'}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <AreaChartCard
          title="Error Trend"
          data={errorTrendData}
          color="#ef4444"
          valueLabel="Error %"
          gradientId="errorTrend"
        />
        <AlertTimeline data={alertTimelineData} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <RecentIncidents incidents={incidents} />
        </div>

        <div className="card">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-sm font-medium text-slate-300">Active Alerts</h3>
            <Link to="/alerts" className="text-xs text-pulse-500 hover:text-pulse-400">
              View all →
            </Link>
          </div>
          {firingAlerts.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-500">No firing alerts</p>
          ) : (
            <div className="space-y-3">
              {firingAlerts.slice(0, 5).map((alert) => (
                <div key={alert.id} className="rounded-lg border border-slate-800 bg-slate-900/50 p-3">
                  <p className="truncate text-sm font-medium text-white">{alert.title}</p>
                  <p className="mt-1 text-xs text-slate-500">{formatDateTime(alert.fired_at)}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {metrics && metrics.services.length > 0 && (
        <div className="card">
          <h3 className="mb-4 text-sm font-medium text-slate-300">Service Health</h3>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {metrics.services.map((service) => (
              <div
                key={service.service_id}
                className="rounded-lg border border-slate-800 bg-slate-900/40 p-4"
              >
                <div className="flex items-center justify-between">
                  <p className="font-medium text-white">{service.service_name}</p>
                  <span
                    className={`text-sm font-semibold ${
                      service.health_score >= 80
                        ? 'text-emerald-400'
                        : service.health_score >= 50
                          ? 'text-amber-400'
                          : 'text-red-400'
                    }`}
                  >
                    {service.health_score.toFixed(0)}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500 capitalize">{service.status}</p>
                <p className="mt-2 text-xs text-slate-400">
                  {service.total_errors} errors · {service.error_percentage.toFixed(1)}%
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
