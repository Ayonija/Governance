'use client';

import { Download } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { cn, formatDate, riskScoreColor } from '@/lib/utils';
import type { Report } from '@/lib/types';

interface ReportTableProps {
  reports: Report[];
}

export function ReportTable({ reports }: ReportTableProps) {
  if (reports.length === 0) {
    return (
      <Card>
        <CardContent className="flex flex-col items-center justify-center py-16">
          <p className="text-sm text-muted-foreground">No reports generated yet.</p>
          <p className="text-xs text-muted-foreground mt-1">Run scans first, then generate a report to summarise findings.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Title</TableHead>
              <TableHead className="text-center">Scans</TableHead>
              <TableHead className="text-center">Findings</TableHead>
              <TableHead className="text-center">Avg Risk</TableHead>
              <TableHead>Policies</TableHead>
              <TableHead className="text-right">Generated</TableHead>
              <TableHead className="w-[60px]" />
            </TableRow>
          </TableHeader>
          <TableBody>
            {reports.map(report => {
              const totalFindings = Object.values(report.findings_by_severity).reduce((a, b) => a + b, 0);
              return (
                <TableRow key={report.id}>
                  <TableCell className="font-medium text-sm">{report.title}</TableCell>
                  <TableCell className="text-center text-xs tabular-nums text-muted-foreground">
                    {report.scan_count}
                  </TableCell>
                  <TableCell className="text-center">
                    <div className="flex items-center justify-center gap-1">
                      {report.findings_by_severity.critical > 0 && (
                        <span className="text-[10px] font-semibold text-red-400">
                          {report.findings_by_severity.critical}C
                        </span>
                      )}
                      {report.findings_by_severity.high > 0 && (
                        <span className="text-[10px] font-semibold text-orange-400">
                          {report.findings_by_severity.high}H
                        </span>
                      )}
                      <span className="text-[10px] text-muted-foreground">({totalFindings})</span>
                    </div>
                  </TableCell>
                  <TableCell className="text-center">
                    <span className={cn('text-sm font-semibold tabular-nums', riskScoreColor(report.average_risk_score))}>
                      {report.average_risk_score}
                    </span>
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1">
                      {report.policy_ids.map(p => (
                        <Badge
                          key={p}
                          variant="outline"
                          className="text-[10px] capitalize border-violet-500/20 text-violet-400 bg-violet-500/10"
                        >
                          {p.replace(/-/g, ' ')}
                        </Badge>
                      ))}
                    </div>
                  </TableCell>
                  <TableCell className="text-right text-xs text-muted-foreground">
                    {formatDate(report.generated_at)}
                  </TableCell>
                  <TableCell>
                    <Button variant="ghost" size="icon" className="h-7 w-7">
                      <Download className="h-3.5 w-3.5" />
                    </Button>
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
