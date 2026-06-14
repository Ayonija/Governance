'use client';

import { CheckCircle2, ChevronDown, MapPin, Wrench } from 'lucide-react';
import { useState } from 'react';
import { SeverityBadge } from './severity-badge';
import { cn } from '@/lib/utils';
import type { Finding, Severity } from '@/lib/types';

const accentBySeverity: Record<Severity, string> = {
  critical: 'border-l-severity-critical',
  high: 'border-l-severity-high',
  medium: 'border-l-severity-medium',
  low: 'border-l-severity-low',
  info: 'border-l-severity-info',
};

interface FindingRowProps {
  finding: Finding;
}

function FindingRow({ finding }: FindingRowProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      className={cn(
        'overflow-hidden rounded-lg border border-border/80 border-l-2 bg-card transition-colors',
        accentBySeverity[finding.severity],
        expanded && 'border-border',
      )}
    >
      <button
        className="flex w-full items-start gap-3 p-4 text-left transition-colors hover:bg-accent/30"
        onClick={() => setExpanded(e => !e)}
        aria-expanded={expanded}
      >
        <SeverityBadge severity={finding.severity} className="mt-0.5 shrink-0" />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[10px] text-muted-foreground">{finding.rule_id}</span>
            {finding.location?.line && (
              <span className="flex items-center gap-1 text-[10px] text-muted-foreground">
                <MapPin className="h-2.5 w-2.5" />
                {finding.location.path}:{finding.location.line}
              </span>
            )}
          </div>
          <p className="text-sm font-medium text-foreground">{finding.title}</p>
          {!expanded && (
            <p className="mt-0.5 line-clamp-1 text-xs text-muted-foreground">
              {finding.description}
            </p>
          )}
        </div>
        <ChevronDown
          className={cn(
            'h-4 w-4 shrink-0 text-muted-foreground transition-transform duration-200',
            expanded && 'rotate-180',
          )}
        />
      </button>

      {expanded && (
        <div className="animate-enter space-y-3 border-t border-border/80 bg-background/40 p-4">
          <div>
            <p className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              Description
            </p>
            <p className="text-sm leading-relaxed text-foreground">{finding.description}</p>
          </div>
          <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3">
            <div className="mb-1 flex items-center gap-1.5">
              <Wrench className="h-3.5 w-3.5 text-emerald-400" />
              <p className="text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
                Remediation
              </p>
            </div>
            <p className="text-sm leading-relaxed text-foreground">{finding.remediation}</p>
          </div>
          {finding.policy_refs.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {finding.policy_refs.map(ref => (
                <span
                  key={ref}
                  className="rounded-full border border-violet-500/30 bg-violet-500/10 px-2 py-0.5 font-mono text-[10px] text-violet-300"
                >
                  {ref}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

interface FindingsListProps {
  findings: Finding[];
  className?: string;
}

export function FindingsList({ findings, className }: FindingsListProps) {
  const severityOrder = { critical: 0, high: 1, medium: 2, low: 3, info: 4 };
  const sorted = [...findings].sort(
    (a, b) => (severityOrder[a.severity] ?? 5) - (severityOrder[b.severity] ?? 5),
  );

  if (findings.length === 0) {
    return (
      <div
        className={cn(
          'flex flex-col items-center justify-center rounded-lg border border-dashed border-emerald-500/30 bg-emerald-500/[0.03] py-12 text-center',
          className,
        )}
      >
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-emerald-500/10 ring-1 ring-emerald-500/20">
          <CheckCircle2 className="h-6 w-6 text-emerald-400" />
        </div>
        <p className="text-sm font-medium text-foreground">No findings detected</p>
        <p className="text-xs text-muted-foreground">
          This scan passed all enabled policy checks.
        </p>
      </div>
    );
  }

  return (
    <div className={cn('space-y-2', className)}>
      {sorted.map(f => (
        <FindingRow key={f.id} finding={f} />
      ))}
    </div>
  );
}
