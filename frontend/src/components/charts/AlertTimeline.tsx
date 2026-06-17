import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

interface TimelinePoint {
  name: string;
  count: number;
  severity?: string;
}

interface AlertTimelineProps {
  data: TimelinePoint[];
}

export default function AlertTimeline({ data }: AlertTimelineProps) {
  return (
    <div className="card">
      <h3 className="mb-4 text-sm font-medium text-slate-300">Alert Timeline</h3>
      {data.length === 0 ? (
        <div className="flex h-64 items-center justify-center text-sm text-slate-500">
          No alerts in the last 24 hours
        </div>
      ) : (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
              <XAxis dataKey="name" stroke="#64748b" fontSize={11} tickLine={false} />
              <YAxis stroke="#64748b" fontSize={11} tickLine={false} allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                  fontSize: '12px',
                }}
                formatter={(value: number) => [value, 'Alerts']}
              />
              <Bar dataKey="count" fill="#f59e0b" radius={[4, 4, 0, 0]} maxBarSize={40} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
