'use client';

import { ArrowDownRight, ArrowUpRight, AlertTriangle, Gauge, ShieldCheck, Clock } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import type { DashboardStats } from '@/lib/types';

type Tone = 'violet' | 'orange' | 'red' | 'amber' | 'emerald';

const toneStyles: Record<Tone, { chip: string; icon: string; glow: string }> = {
  violet: { chip: 'bg-violet-500/10 ring-violet-500/20', icon: 'text-violet-400', glow: 'from-violet-500/10' },
  orange: { chip: 'bg-orange-500/10 ring-orange-500/20', icon: 'text-orange-400', glow: 'from-orange-500/10' },
  red: { chip: 'bg-red-500/10 ring-red-500/20', icon: 'text-red-400', glow: 'from-red-500/10' },
  amber: { chip: 'bg-amber-500/10 ring-amber-500/20', icon: 'text-amber-400', glow: 'from-amber-500/10' },
  emerald: { chip: 'bg-emerald-500/10 ring-emerald-500/20', icon: 'text-emerald-400', glow: 'from-emerald-500/10' },
};

interface KpiCardProps {
  title: string;
  value: number | string;
  subtitle: string;
  icon: React.ElementType;
  tone: Tone;
  delta?: { value: string; direction: 'up' | 'down'; good: boolean };
  urgent?: boolean;
}

function KpiCard({ title, value, subtitle, icon: Icon, tone, delta, urgent }: KpiCardProps) {
  const t = toneStyles[tone];
  return (
    <Card
      className={cn(
        'group relative overflow-hidden hover:shadow-card-hover',
        urgent && 'border-red-500/30',
      )}
    >
      {/* Corner glow keyed to the card's tone */}
      <div
        className={cn(
          'pointer-events-none absolute -right-8 -top-8 h-28 w-28 rounded-full bg-gradient-to-br to-transparent opacity-60 blur-2xl transition-opacity group-hover:opacity-100',
          t.glow,
        )}
      />
      <CardContent className="relative p-5">
        <div className="flex items-start justify-between">
          <div className="space-y-1">
            <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
              {title}
            </p>
            <div className="flex items-baseline gap-2">
              <p
                className={cn(
                  'text-3xl font-bold tabular-nums tracking-tight',
                  urgent ? 'text-red-400' : 'text-foreground',
                )}
              >
                {value}
              </p>
              {delta && (
                <span
                  className={cn(
                    'flex items-center gap-0.5 rounded-full px-1.5 py-0.5 text-[10px] font-semibold',
                    delta.good
                      ? 'bg-emerald-500/10 text-emerald-400'
                      : 'bg-red-500/10 text-red-400',
                  )}
                >
                  {delta.direction === 'up' ? (
                    <ArrowUpRight className="h-2.5 w-2.5" />
                  ) : (
                    <ArrowDownRight className="h-2.5 w-2.5" />
                  )}
                  {delta.value}
                </span>
              )}
            </div>
            <p className="text-xs text-muted-foreground">{subtitle}</p>
          </div>
          <div
            className={cn(
              'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ring-1 transition-transform duration-200 group-hover:scale-105',
              t.chip,
            )}
          >
            <Icon className={cn('h-5 w-5', t.icon)} />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

interface KpiCardsProps {
  stats: DashboardStats;
}

export function KpiCards({ stats }: KpiCardsProps) {
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <KpiCard
        title="Total Scans"
        value={stats.total_scans}
        subtitle={`${stats.scans_today} scans today`}
        icon={ShieldCheck}
        tone="violet"
        delta={{ value: '12%', direction: 'up', good: true }}
      />
      <KpiCard
        title="Open Findings"
        value={stats.open_findings}
        subtitle="Across all scan types"
        icon={AlertTriangle}
        tone="orange"
      />
      <KpiCard
        title="Critical Issues"
        value={stats.critical_findings}
        subtitle="Require immediate action"
        icon={Gauge}
        tone="red"
        urgent={stats.critical_findings > 0}
      />
      <KpiCard
        title="Pending Approvals"
        value={stats.pending_approvals}
        subtitle="Awaiting reviewer"
        icon={Clock}
        tone="amber"
      />
    </div>
  );
}
