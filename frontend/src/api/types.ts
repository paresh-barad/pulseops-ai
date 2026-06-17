export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  next_cursor: string | null;
  has_more: boolean;
  total?: number;
}

export interface MetricsRates {
  logs_per_minute: number;
  errors_per_minute: number;
  warnings_per_minute: number;
  error_percentage: number;
  health_score: number;
  anomaly_score: number;
  total_logs: number;
  total_errors: number;
  total_warnings: number;
}

export interface PlatformMetrics extends MetricsRates {
  total_services: number;
}

export interface ServiceMetrics extends MetricsRates {
  service_id: string;
  service_name: string;
  status: string;
}

export interface MetricsSnapshot {
  computed_at: string;
  window_minutes: number;
  cached: boolean;
  platform: PlatformMetrics;
  services: ServiceMetrics[];
}

export interface MetricsTrendPoint extends MetricsRates {
  timestamp: string;
}

export interface MetricsTrends {
  service: string | null;
  service_id: string | null;
  interval_minutes: number;
  hours: number;
  cached: boolean;
  points: MetricsTrendPoint[];
}

export interface Alert {
  id: string;
  service_id: string;
  incident_id: string | null;
  alert_type: string;
  severity: string;
  status: string;
  title: string;
  description: string | null;
  context: Record<string, unknown>;
  fired_at: string;
  resolved_at: string | null;
  created_at: string;
}

export interface Incident {
  id: string;
  service_id: string;
  title: string;
  severity: string;
  status: string;
  detection_type: string;
  detection_context: Record<string, unknown>;
  detected_at: string;
  resolved_at: string | null;
  created_at: string;
}

export interface IncidentDetail extends Incident {
  analysis?: {
    id: string;
    incident_id: string;
    summary: string;
    root_cause_hypothesis: string;
    recommended_actions: string[];
    model_used: string;
    tokens_used: number | null;
    generated_at: string;
  };
  related_logs?: Array<{
    id: string;
    level: string;
    message: string;
    timestamp: string;
    service?: string;
  }>;
}

export interface LogEvent {
  id: string;
  service: string;
  service_id: string;
  timestamp: string;
  level: string;
  message: string;
  trace_id: string | null;
  attributes: Record<string, unknown>;
  source: string | null;
  ingested_at: string;
}

export interface LogPageResponse {
  items: LogEvent[];
  page: number;
  size: number;
  total: number;
  pages: number;
  sort: 'asc' | 'desc';
}

export interface OverviewResponse {
  total_services: number;
  open_incidents: number;
  total_logs_24h: number;
  avg_error_rate: number;
  services: Array<{
    service_id: string;
    service_name: string;
    health_score: number;
    error_rate: number;
    open_incidents: number;
    status: string;
  }>;
}
