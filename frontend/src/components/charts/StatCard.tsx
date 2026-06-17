interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  trend?: 'up' | 'down' | 'neutral';
}

export default function StatCard({ title, value, subtitle, trend = 'neutral' }: StatCardProps) {
  const trendColors = {
    up: 'text-red-400',
    down: 'text-emerald-400',
    neutral: 'text-slate-400',
  };

  return (
    <div className="card">
      <p className="text-sm font-medium text-slate-400">{title}</p>
      <p className="mt-2 text-3xl font-bold text-white">{value}</p>
      {subtitle && <p className={`mt-1 text-xs ${trendColors[trend]}`}>{subtitle}</p>}
    </div>
  );
}
