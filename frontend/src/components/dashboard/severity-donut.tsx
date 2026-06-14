'use client';

import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

const COLORS = {
  critical: 'hsl(0 84% 60%)',
  high: 'hsl(24 95% 53%)',
  medium: 'hsl(48 96% 53%)',
  low: 'hsl(217 91% 60%)',
  info: 'hsl(220 9% 46%)',
};

interface SeverityDonutProps {
  data: {
    critical: number;
    high: number;
    medium: number;
    low: number;
    info: number;
  };
}

function CustomTooltip({ active, payload }: { active?: boolean; payload?: { name: string; value: number }[] }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-md border border-border bg-popover px-3 py-2 shadow-md">
      <p className="text-xs capitalize font-medium text-foreground">{payload[0].name}</p>
      <p className="text-sm text-muted-foreground">{payload[0].value} findings</p>
    </div>
  );
}

export function SeverityDonut({ data }: SeverityDonutProps) {
  const chartData = Object.entries(data)
    .filter(([, v]) => v > 0)
    .map(([name, value]) => ({ name, value }));

  const total = chartData.reduce((s, d) => s + d.value, 0);

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-semibold">Findings by Severity</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-4">
          <div className="relative h-[120px] w-[120px] shrink-0">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={chartData}
                  cx="50%"
                  cy="50%"
                  innerRadius={38}
                  outerRadius={55}
                  paddingAngle={3}
                  cornerRadius={4}
                  dataKey="value"
                  strokeWidth={0}
                >
                  {chartData.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={COLORS[entry.name as keyof typeof COLORS]}
                    />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-xl font-bold text-foreground">{total}</span>
              <span className="text-[10px] text-muted-foreground">total</span>
            </div>
          </div>
          <div className="flex-1 space-y-1.5">
            {Object.entries(data).map(([severity, count]) => (
              <div key={severity} className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: COLORS[severity as keyof typeof COLORS] }}
                  />
                  <span className="capitalize text-muted-foreground">{severity}</span>
                </div>
                <span className="font-medium tabular-nums text-foreground">{count}</span>
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
