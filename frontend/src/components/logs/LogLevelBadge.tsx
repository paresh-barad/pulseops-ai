interface LogLevelBadgeProps {
  level: string;
}

const styles: Record<string, string> = {
  DEBUG: 'bg-slate-700 text-slate-400',
  INFO: 'bg-blue-900/50 text-blue-400',
  WARN: 'bg-amber-900/50 text-amber-400',
  ERROR: 'bg-red-900/50 text-red-400',
  FATAL: 'bg-red-900/80 text-red-300',
};

export default function LogLevelBadge({ level }: LogLevelBadgeProps) {
  return (
    <span className={`badge font-mono ${styles[level] ?? styles.INFO}`}>
      {level}
    </span>
  );
}
