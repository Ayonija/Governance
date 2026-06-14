'use client';

import { AppShell } from '@/components/layout/app-shell';
import { KpiCards } from '@/components/dashboard/kpi-cards';
import { RiskTrendChart } from '@/components/dashboard/risk-trend-chart';
import { SeverityDonut } from '@/components/dashboard/severity-donut';
import { RecentScansTable } from '@/components/dashboard/recent-scans-table';
import { ApprovalQueueCard } from '@/components/dashboard/approval-queue-card';
import { useDashboardStats, useRiskTrend } from '@/hooks/use-dashboard';
import { useScans } from '@/hooks/use-scans';
import { useFindings } from '@/hooks/use-findings';
import { MOCK_APPROVALS } from '@/lib/mock-data';

function SkeletonCard({ className = '' }: { className?: string }) {
  return (
    <div className={`skeleton-shimmer rounded-lg border border-border/80 bg-card ${className}`}>
      <div className="p-5 space-y-3">
        <div className="h-3 w-1/3 rounded bg-muted" />
        <div className="h-8 w-1/2 rounded bg-muted" />
        <div className="h-2 w-2/3 rounded bg-muted" />
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { data: stats, isLoading: statsLoading } = useDashboardStats();
  const { data: trend, isLoading: trendLoading } = useRiskTrend();
  const { data: scansData, isLoading: scansLoading } = useScans({ limit: 10 });
  const { data: findingsData, isLoading: findingsLoading } = useFindings({ status: 'open' });

  const aggregatedSeverity = {
    critical: 0, high: 0, medium: 0, low: 0, info: 0,
  };
  if (findingsData) {
    for (const f of findingsData.items) {
      aggregatedSeverity[f.severity]++;
    }
  }

  return (
    <AppShell
      title="Dashboard"
      description="AI governance posture — real-time scan activity and risk overview"
    >
      <div className="space-y-6">
        {/* KPI Row */}
        {statsLoading || !stats ? (
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            {[...Array(4)].map((_, i) => <SkeletonCard key={i} />)}
          </div>
        ) : (
          <KpiCards stats={stats} />
        )}

        {/* Charts Row */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          {trendLoading || !trend ? (
            <>
              <SkeletonCard className="col-span-2 h-64" />
              <SkeletonCard className="h-64" />
            </>
          ) : (
            <>
              <RiskTrendChart data={trend} />
              <SeverityDonut data={aggregatedSeverity} />
            </>
          )}
        </div>

        {/* Bottom Row */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          {scansLoading || !scansData ? (
            <SkeletonCard className="col-span-2 h-72" />
          ) : (
            <div className="col-span-2">
              <RecentScansTable scans={scansData.items} />
            </div>
          )}
          <ApprovalQueueCard approvals={MOCK_APPROVALS} />
        </div>
      </div>
    </AppShell>
  );
}
