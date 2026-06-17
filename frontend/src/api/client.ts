import type {
  Alert,
  Incident,
  IncidentDetail,
  LogPageResponse,
  MetricsSnapshot,
  MetricsTrends,
  OverviewResponse,
  PaginatedResponse,
} from './types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '';

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public body?: unknown,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

interface RequestOptions extends RequestInit {
  params?: Record<string, string | number | undefined>;
}

function buildUrl(path: string, params?: Record<string, string | number | undefined>): string {
  const url = new URL(path, API_BASE_URL || window.location.origin);
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        url.searchParams.set(key, String(value));
      }
    });
  }
  return url.toString();
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { params, headers, ...init } = options;
  const url = buildUrl(path, params);

  const response = await fetch(url, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
  });

  if (!response.ok) {
    let body: unknown;
    try {
      body = await response.json();
    } catch {
      body = await response.text();
    }
    throw new ApiError(`API request failed: ${response.status}`, response.status, body);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const api = {
  health: () => apiRequest<{ status: string; version: string }>('/health'),
  ready: () => apiRequest<{ status: string; database: string }>('/ready'),

  getMetrics: (params?: { service?: string; window_minutes?: number }) =>
    apiRequest<MetricsSnapshot>('/api/v1/metrics', { params }),

  getMetricsTrends: (params?: {
    service?: string;
    hours?: number;
    interval_minutes?: number;
  }) => apiRequest<MetricsTrends>('/api/v1/metrics/trends', { params }),

  metricsOverview: () => apiRequest<OverviewResponse>('/api/v1/metrics/overview'),

  listAlerts: (params?: { status?: string; service?: string; limit?: number }) =>
    apiRequest<PaginatedResponse<Alert>>('/api/v1/alerts', { params }),

  listIncidents: (params?: Record<string, string | number | undefined>) =>
    apiRequest<PaginatedResponse<Incident>>('/api/v1/incidents', { params }),

  getIncident: (id: string) => apiRequest<IncidentDetail>(`/api/v1/incidents/${id}`),

  listLogs: (params?: Record<string, string | number | undefined>) =>
    apiRequest<LogPageResponse>('/api/v1/logs', { params }),

  listServices: () =>
    apiRequest<Array<{ id: string; name: string; environment: string }>>('/api/v1/services'),
};
