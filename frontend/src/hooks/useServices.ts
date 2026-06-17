import { useCallback, useEffect, useState } from 'react';
import { api } from '@/api';

interface Service {
  id: string;
  name: string;
  environment: string;
}

export function useServices() {
  const [services, setServices] = useState<Service[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refetch = useCallback(() => {
    setLoading(true);
    api
      .listServices()
      .then((data) => setServices(data as Service[]))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { services, loading, error, refetch };
}
