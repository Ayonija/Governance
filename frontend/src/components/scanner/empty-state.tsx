import { ScanSearch } from 'lucide-react';

interface ScannerEmptyStateProps {
  message: string;
}

export function ScannerEmptyState({ message }: ScannerEmptyStateProps) {
  return (
    <div className="flex h-full min-h-[300px] flex-col items-center justify-center rounded-lg border border-dashed border-border bg-card/30 text-center">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-primary/10 ring-1 ring-primary/20">
        <ScanSearch className="h-6 w-6 text-primary" />
      </div>
      <p className="text-sm font-medium text-foreground">Awaiting submission</p>
      <p className="mt-1 max-w-[260px] text-xs leading-relaxed text-muted-foreground">{message}</p>
    </div>
  );
}
