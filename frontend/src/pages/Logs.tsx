import { useCallback, useEffect, useState } from 'react';
import { api } from '@/api';
import type { LogEvent } from '@/api/types';
import LogLevelBadge from '@/components/logs/LogLevelBadge';
import LoadingSpinner from '@/components/ui/LoadingSpinner';
import EmptyState from '@/components/ui/EmptyState';
import { formatDateTime } from '@/utils/format';

export default function Logs() {
  const [logs, setLogs] = useState<LogEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(0);
  const [serviceFilter, setServiceFilter] = useState('');
  const [levelFilter, setLevelFilter] = useState('');
  const [appliedService, setAppliedService] = useState('');
  const [appliedLevel, setAppliedLevel] = useState('');

  const fetchLogs = useCallback(() => {
    setLoading(true);
    api
      .listLogs({
        service: appliedService || undefined,
        level: appliedLevel || undefined,
        page,
        size: 50,
        sort: 'desc',
      })
      .then((data) => {
        setLogs(data.items);
        setTotal(data.total);
        setPages(data.pages);
      })
      .catch(() => {
        setLogs([]);
        setTotal(0);
        setPages(0);
      })
      .finally(() => setLoading(false));
  }, [appliedService, appliedLevel, page]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const applyFilters = () => {
    setAppliedService(serviceFilter);
    setAppliedLevel(levelFilter);
    setPage(1);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold tracking-tight text-white">Logs</h2>
        <p className="text-sm text-slate-400">
          Ingested log events · {total.toLocaleString()} total
        </p>
      </div>

      <div className="card">
        <div className="mb-4 flex flex-wrap gap-3">
          <input
            type="text"
            placeholder="Filter by service…"
            value={serviceFilter}
            onChange={(e) => setServiceFilter(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && applyFilters()}
            className="min-w-[200px] flex-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-pulse-500 focus:outline-none"
          />
          <select
            value={levelFilter}
            onChange={(e) => setLevelFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white focus:border-pulse-500 focus:outline-none"
          >
            <option value="">All levels</option>
            <option value="DEBUG">DEBUG</option>
            <option value="INFO">INFO</option>
            <option value="WARN">WARN</option>
            <option value="ERROR">ERROR</option>
            <option value="FATAL">FATAL</option>
          </select>
          <button type="button" onClick={applyFilters} className="btn-primary">
            Apply
          </button>
        </div>

        {loading ? (
          <LoadingSpinner label="Loading logs…" />
        ) : logs.length === 0 ? (
          <EmptyState
            title="No logs found"
            description="Ingest logs via POST /api/v1/logs to populate this view."
          />
        ) : (
          <>
            <div className="space-y-2">
              {logs.map((log) => (
                <div
                  key={log.id}
                  className="flex items-start gap-3 rounded-lg border border-slate-800 bg-slate-900/40 p-3 transition hover:border-slate-700"
                >
                  <LogLevelBadge level={log.level} />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-xs font-medium text-pulse-500">{log.service}</span>
                    </div>
                    <p className="mt-1 font-mono text-sm text-slate-200">{log.message}</p>
                    <p className="mt-1 text-xs text-slate-500">
                      {formatDateTime(log.timestamp)}
                      {log.trace_id && ` · trace ${log.trace_id.slice(0, 8)}…`}
                      {log.source && ` · ${log.source}`}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            {pages > 1 && (
              <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-4">
                <p className="text-sm text-slate-500">
                  Page {page} of {pages}
                </p>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => p - 1)}
                    className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 disabled:opacity-40 hover:bg-slate-800"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={page >= pages}
                    onClick={() => setPage((p) => p + 1)}
                    className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 disabled:opacity-40 hover:bg-slate-800"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
