interface StatusBadgeProps {
  status: string;
}

const styles: Record<string, string> = {
  open: 'bg-red-900/50 text-red-400',
  investigating: 'bg-amber-900/50 text-amber-400',
  resolved: 'bg-emerald-900/50 text-emerald-400',
};

export default function StatusBadge({ status }: StatusBadgeProps) {
  return (
    <span className={`badge ${styles[status] ?? styles.open}`}>
      {status}
    </span>
  );
}
