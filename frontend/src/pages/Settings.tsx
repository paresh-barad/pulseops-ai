export default function Settings() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">Settings</h2>
        <p className="text-sm text-slate-400">Webhook endpoints and platform configuration</p>
      </div>

      <div className="card">
        <h3 className="mb-3 text-sm font-medium text-slate-300">Webhook Endpoints</h3>
        <p className="text-sm text-slate-500">
          Webhook management will be available after Phase 4 implementation.
          Configure endpoints via POST /api/v1/webhooks/endpoints.
        </p>
      </div>

      <div className="card">
        <h3 className="mb-3 text-sm font-medium text-slate-300">Environment</h3>
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between">
            <dt className="text-slate-400">API Base URL</dt>
            <dd className="font-mono text-slate-200">
              {import.meta.env.VITE_API_BASE_URL || '(proxy)'}
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-slate-400">Webhook Simulation</dt>
            <dd className="text-emerald-400">Enabled (default)</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
