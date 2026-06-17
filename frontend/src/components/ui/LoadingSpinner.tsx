interface LoadingSpinnerProps {
  label?: string;
}

export default function LoadingSpinner({ label = 'Loading…' }: LoadingSpinnerProps) {
  return (
    <div className="flex h-48 flex-col items-center justify-center gap-3">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-pulse-500 border-t-transparent" />
      <p className="text-sm text-slate-400">{label}</p>
    </div>
  );
}
