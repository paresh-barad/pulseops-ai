import { useEffect, useState } from 'react';
import { api } from '@/api';

export default function Header() {
  const [apiStatus, setApiStatus] = useState<'loading' | 'ok' | 'error'>('loading');

  useEffect(() => {
    api
      .health()
      .then(() => setApiStatus('ok'))
      .catch(() => setApiStatus('error'));
  }, []);

  return (
    <header className="flex h-16 items-center justify-between border-b border-slate-800 bg-slate-900/80 px-6 backdrop-blur">
      <div>
        <h1 className="text-lg font-semibold text-white">Observability Dashboard</h1>
        <p className="text-xs text-slate-400">Real-time service health & incident monitoring</p>
      </div>

      <div className="flex items-center gap-4">
        <StatusBadge status={apiStatus} />
        <a
          href={`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/docs`}
          target="_blank"
          rel="noopener noreferrer"
          className="text-sm text-slate-400 hover:text-pulse-500"
        >
          API Docs
        </a>
      </div>
    </header>
  );
}

function StatusBadge({ status }: { status: 'loading' | 'ok' | 'error' }) {
  const config = {
    loading: { label: 'Connecting…', className: 'bg-slate-700 text-slate-300' },
    ok: { label: 'API Online', className: 'bg-emerald-900/50 text-emerald-400' },
    error: { label: 'API Offline', className: 'bg-red-900/50 text-red-400' },
  }[status];

  return (
    <span className={`badge ${config.className}`}>
      <span className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-current" />
      {config.label}
    </span>
  );
}
