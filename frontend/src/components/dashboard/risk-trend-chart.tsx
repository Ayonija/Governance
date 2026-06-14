'use client';

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
} from 'recharts';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { RiskTrendPoint } from '@/lib/types';
import { format, parseISO } from 'date-fns';

interface RiskTrendChartProps {
  data: RiskTrendPoint[];
}

function CustomTooltip({ active, payload, label }: { active?: boolean; payload?: { value: number }[]; label?: string }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-md border border-border bg-popover px-3 py-2 shadow-md">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="text-sm font-semibold text-foreground">
        Risk score: <span className={payload[0].value >= 60 ? 'text-orange-400' : 'text-emerald-400'}>{payload[0].value}</span>
      </p>
    </div>
  );
}

export function RiskTrendChart({ data }: RiskTrendChartProps) {
  const formatted = data.map(d => ({
    ...d,
    label: format(parseISO(d.date), 'MMM d'),
  }));

  const latest = formatted[formatted.length - 1]?.avg_score ?? 0;

  return (
    <Card className="col-span-2">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-semibold">Risk Score Trend — Last 30 Days</CardTitle>
        <div className="flex items-center gap-2 text-xs">
          <span className="text-muted-foreground">Latest</span>
          <span
            className={
              latest >= 60
                ? 'font-semibold tabular-nums text-orange-400'
                : 'font-semibold tabular-nums text-emerald-400'
            }
          >
            {latest}
          </span>
        </div>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width="100%" height={200}>
          <AreaChart data={formatted} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="riskGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.35} />
                <stop offset="60%" stopColor="hsl(var(--primary))" stopOpacity={0.08} />
                <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="riskStroke" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="hsl(258 84% 66%)" />
                <stop offset="100%" stopColor="hsl(217 91% 60%)" />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
            <XAxis
              dataKey="label"
              tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
              tickLine={false}
              axisLine={false}
              interval={4}
            />
            <YAxis
              domain={[0, 100]}
              tick={{ fontSize: 10, fill: 'hsl(var(--muted-foreground))' }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<CustomTooltip />} />
            <ReferenceLine y={60} stroke="hsl(var(--destructive))" strokeDasharray="4 2" strokeOpacity={0.5} />
            <Area
              type="monotone"
              dataKey="avg_score"
              stroke="url(#riskStroke)"
              strokeWidth={2.5}
              fill="url(#riskGradient)"
              dot={false}
              activeDot={{
                r: 4,
                fill: 'hsl(var(--primary))',
                stroke: 'hsl(var(--background))',
                strokeWidth: 2,
              }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
