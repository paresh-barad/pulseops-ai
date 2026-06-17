import { useCallback, useEffect, useState } from 'react';
import { api } from '@/api';
import type { Alert, Incident, MetricsSnapshot, MetricsTrends } from '@/api/types';

export interface DashboardData {
  metrics: MetricsSnapshot | null;
  trends: MetricsTrends | null;
  alerts: Alert[];
  incidents: Incident[];
}

export function useDashboard() {
  const [data, setData] = useState<DashboardData>({
    metrics: null,
    trends: null,
    alerts: [],
    incidents: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refetch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [metrics, trends, alertsRes, incidentsRes] = await Promise.all([
        api.getMetrics({ window_minutes: 60 }),
        api.getMetricsTrends({ hours: 24, interval_minutes: 60 }),
        api.listAlerts({ limit: 50 }),
        api.listIncidents({ limit: 8 }),
      ]);
      setData({
        metrics,
        trends,
        alerts: alertsRes.items,
        incidents: incidentsRes.items,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refetch();
    const interval = setInterval(refetch, 30_000);
    return () => clearInterval(interval);
  }, [refetch]);

  return { ...data, loading, error, refetch };
}
