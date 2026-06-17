import { useCallback, useEffect, useState } from 'react';
import { api } from '@/api';
import type { Incident, PaginatedResponse } from '@/api/types';

export function useIncidents(params?: Record<string, string | number | undefined>) {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refetch = useCallback(() => {
    setLoading(true);
    api
      .listIncidents(params)
      .then((data) => setIncidents((data as PaginatedResponse<Incident>).items))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [params]);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { incidents, loading, error, refetch };
}
