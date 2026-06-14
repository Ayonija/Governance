'use client';

import { CheckCircle, ShieldAlert, XCircle, Loader2 } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { RiskGauge } from './risk-gauge';
import { FindingsList } from './findings-list';
import { cn, formatDateTime, formatDuration } from '@/lib/utils';
import type { Scan } from '@/lib/types';

const severityBarStyles = [
  { key: 'critical', label: 'Critical', text: 'text-red-400', bar: 'bg-severity-critical' },
  { key: 'high', label: 'High', text: 'text-orange-400', bar: 'bg-severity-high' },
  { key: 'medium', label: 'Medium', text: 'text-yellow-400', bar: 'bg-severity-medium' },
  { key: 'low', label: 'Low', text: 'text-blue-400', bar: 'bg-severity-low' },
  { key: 'info', label: 'Info', text: 'text-slate-400', bar: 'bg-severity-info' },
] as const;

interface SeverityBarProps {
  label: string;
  count: number;
  max: number;
  textClass: string;
  barClass: string;
}

function SeverityBar({ label, count, max, textClass, barClass }: SeverityBarProps) {
  const pct = max > 0 ? (count / max) * 100 : 0;
  return (
    <div className="flex items-center gap-3 text-xs">
      <span className={cn('w-14', textClass)}>{label}</span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-border/70">
        <div
          className={cn('h-full rounded-full transition-all duration-700 ease-out', barClass)}
          style={{ width: `${pct}%`, opacity: count > 0 ? 1 : 0 }}
        />
      </div>
      <span className="w-4 text-right tabular-nums text-muted-foreground">{count}</span>
    </div>
  );
}

interface ScanResultsProps {
  scan: Scan;
}

export function ScanResults({ scan }: ScanResultsProps) {
  const isRunning = scan.status === 'running' || scan.status === 'pending';
  const isFailed = scan.status === 'failed';
  const ss = scan.severity_summary;
  const maxCount = ss ? Math.max(ss.critical, ss.high, ss.medium, ss.low, ss.info, 1) : 1;

  return (
    <div className="animate-enter space-y-4">
      {/* Status header */}
      <Card>
        <CardContent className="p-5">
          {isRunning ? (
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/10 ring-1 ring-violet-500/20">
                <Loader2 className="h-5 w-5 animate-spin text-violet-400" />
              </div>
              <div>
                <p className="text-sm font-medium text-foreground">Scan in progress…</p>
                <p className="text-xs text-muted-foreground">
                  Running policy checks against your submission.
                </p>
              </div>
            </div>
          ) : isFailed ? (
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-500/10 ring-1 ring-red-500/20">
                <XCircle className="h-5 w-5 text-red-400" />
              </div>
              <div>
                <p className="text-sm font-medium text-red-400">Scan failed</p>
                <p className="text-xs text-muted-foreground">An error occurred during analysis.</p>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/10 ring-1 ring-emerald-500/20">
                  <CheckCircle className="h-5 w-5 text-emerald-400" />
                </div>
                <div>
                  <p className="text-sm font-medium text-foreground">Scan complete</p>
                  {scan.completed_at && (
                    <p className="text-xs text-muted-foreground">
                      Completed {formatDateTime(scan.completed_at)}
                      {scan.duration_ms && ` · ${formatDuration(scan.duration_ms)}`}
                    </p>
                  )}
                </div>
              </div>
              {scan.risk_score !== null && <RiskGauge score={scan.risk_score} />}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Severity summary */}
      {ss && !isRunning && !isFailed && (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Severity Breakdown
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {severityBarStyles.map(({ key, label, text, bar }) => (
              <SeverityBar
                key={key}
                label={label}
                count={ss[key]}
                max={maxCount}
                textClass={text}
                barClass={bar}
              />
            ))}
          </CardContent>
        </Card>
      )}

      {/* Approval banner */}
      {scan.approval?.status === 'pending' && (
        <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/30 bg-gradient-to-r from-amber-500/10 to-transparent px-4 py-3">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <p className="text-xs font-medium leading-relaxed text-amber-300">
            This scan requires reviewer approval before the artifact can be promoted to
            production.
          </p>
        </div>
      )}

      {/* Findings */}
      {scan.findings && !isRunning && (
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Findings ({scan.findings.length})
          </p>
          <FindingsList findings={scan.findings} />
        </div>
      )}
    </div>
  );
}
