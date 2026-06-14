import { Badge } from '@/components/ui/badge';
import { cn, severityBg } from '@/lib/utils';
import type { Severity } from '@/lib/types';

interface SeverityBadgeProps {
  severity: Severity;
  className?: string;
}

export function SeverityBadge({ severity, className }: SeverityBadgeProps) {
  return (
    <Badge
      variant="outline"
      className={cn('text-[10px] font-semibold capitalize', severityBg(severity), className)}
    >
      {severity}
    </Badge>
  );
}
