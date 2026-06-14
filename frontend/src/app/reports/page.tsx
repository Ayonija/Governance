'use client';

import { AppShell } from '@/components/layout/app-shell';
import { ReportTable } from '@/components/reports/report-table';
import { GenerateReportDialog } from '@/components/reports/generate-dialog';
import { useReports } from '@/hooks/use-reports';

export default function ReportsPage() {
  const { data: reports = [], isLoading } = useReports();

  return (
    <AppShell
      title="Reports"
      description="Generate governance reports from completed scans. Export as PDF or JSON for compliance audits."
    >
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">
              {reports.length} report{reports.length !== 1 ? 's' : ''} generated
            </p>
          </div>
          <GenerateReportDialog />
        </div>

        {isLoading ? (
          <div className="h-48 animate-pulse rounded-lg border border-border bg-card" />
        ) : (
          <ReportTable reports={reports} />
        )}
      </div>
    </AppShell>
  );
}
