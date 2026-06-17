interface SeverityBadgeProps {
  severity: string;
}

const styles: Record<string, string> = {
  low: 'bg-slate-700 text-slate-300',
  medium: 'bg-amber-900/50 text-amber-400',
  high: 'bg-orange-900/50 text-orange-400',
  critical: 'bg-red-900/50 text-red-400',
};

export default function SeverityBadge({ severity }: SeverityBadgeProps) {
  return (
    <span className={`badge ${styles[severity] ?? styles.low}`}>
      {severity}
    </span>
  );
}
