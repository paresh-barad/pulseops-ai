import { useCallback, useEffect, useState } from 'react';
import { api } from '@/api';
import type { Alert } from '@/api/types';

export function useAlerts(statusFilter?: string) {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refetch = useCallback(() => {
    setLoading(true);
    api
      .listAlerts({ status: statusFilter || undefined, limit: 100 })
      .then((res) => setAlerts(res.items))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [statusFilter]);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { alerts, loading, error, refetch };
}
