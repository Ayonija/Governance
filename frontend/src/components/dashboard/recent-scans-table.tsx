'use client';

import Link from 'next/link';
import { ArrowRight, Bot, MessageSquareCode, ServerCog } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  cn,
  formatRelativeTime,
  scanTypeLabel,
  statusBg,
  riskScoreColor,
  formatDuration,
  totalFindings,
} from '@/lib/utils';
import type { Scan, ScanType, SeveritySummary } from '@/lib/types';

const typeIcons: Record<ScanType, React.ElementType> = {
  prompt: MessageSquareCode,
  mcp_server: ServerCog,
  agent_workflow: Bot,
};

const severityDotColors: Array<{ key: keyof SeveritySummary; className: string }> = [
  { key: 'critical', className: 'bg-severity-critical' },
  { key: 'high', className: 'bg-severity-high' },
  { key: 'medium', className: 'bg-severity-medium' },
  { key: 'low', className: 'bg-severity-low' },
];

function SeverityDots({ summary }: { summary: SeveritySummary }) {
  const present = severityDotColors.filter(({ key }) => summary[key] > 0);
  const total = totalFindings(summary);
  if (total === 0) {
    return <span className="text-xs text-emerald-400">Clean</span>;
  }
  return (
    <span className="inline-flex items-center justify-end gap-1.5">
      <span className="inline-flex items-center gap-0.5">
        {present.map(({ key, className }) => (
          <span key={key} className={cn('h-1.5 w-1.5 rounded-full', className)} title={key} />
        ))}
      </span>
      <span className="text-xs tabular-nums text-muted-foreground">{total}</span>
    </span>
  );
}

interface RecentScansTableProps {
  scans: Scan[];
}

export function RecentScansTable({ scans }: RecentScansTableProps) {
  return (
    <Card className="col-span-full">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-semibold">Recent Scans</CardTitle>
        <Button variant="ghost" size="sm" asChild className="h-7 gap-1 text-xs">
          <Link href="/prompt-scanner">
            New scan <ArrowRight className="h-3 w-3" />
          </Link>
        </Button>
      </CardHeader>
      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead className="w-[160px]">Type</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Risk Score</TableHead>
              <TableHead className="text-right">Findings</TableHead>
              <TableHead className="hidden text-right md:table-cell">Duration</TableHead>
              <TableHead className="text-right">Submitted</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {scans.slice(0, 6).map(scan => {
              const TypeIcon = typeIcons[scan.type];
              return (
                <TableRow key={scan.id} className="group cursor-pointer">
                  <TableCell className="font-medium">
                    <span className="flex items-center gap-2 text-xs">
                      <span className="flex h-6 w-6 items-center justify-center rounded-md bg-accent/80 text-muted-foreground transition-colors group-hover:text-foreground">
                        <TypeIcon className="h-3.5 w-3.5" />
                      </span>
                      {scanTypeLabel(scan.type)}
                    </span>
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant="outline"
                      className={cn('text-[10px] capitalize', statusBg(scan.status))}
                    >
                      {scan.status === 'running' && (
                        <span className="mr-1 h-1.5 w-1.5 animate-pulse rounded-full bg-current" />
                      )}
                      {scan.status}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    {scan.risk_score !== null ? (
                      <span
                        className={cn(
                          'text-sm font-semibold tabular-nums',
                          riskScoreColor(scan.risk_score),
                        )}
                      >
                        {scan.risk_score}
                      </span>
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </TableCell>
                  <TableCell className="text-right">
                    {scan.severity_summary ? (
                      <SeverityDots summary={scan.severity_summary} />
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </TableCell>
                  <TableCell className="hidden text-right md:table-cell">
                    <span className="text-xs tabular-nums text-muted-foreground">
                      {scan.duration_ms ? formatDuration(scan.duration_ms) : '—'}
                    </span>
                  </TableCell>
                  <TableCell className="text-right text-xs text-muted-foreground">
                    {formatRelativeTime(scan.submitted_at)}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
