'use client';

import { cn, riskScoreLabel } from '@/lib/utils';

const SIZE = 88;
const STROKE = 7;
const RADIUS = (SIZE - STROKE) / 2;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

function gaugeColor(score: number): string {
  if (score >= 80) return 'hsl(0 84% 60%)';
  if (score >= 60) return 'hsl(24 95% 53%)';
  if (score >= 40) return 'hsl(48 96% 53%)';
  return 'hsl(160 84% 39%)';
}

function gaugeTextClass(score: number): string {
  if (score >= 80) return 'text-red-400';
  if (score >= 60) return 'text-orange-400';
  if (score >= 40) return 'text-yellow-400';
  return 'text-emerald-400';
}

interface RiskGaugeProps {
  score: number;
  className?: string;
}

export function RiskGauge({ score, className }: RiskGaugeProps) {
  const clamped = Math.max(0, Math.min(100, score));
  const offset = CIRCUMFERENCE * (1 - clamped / 100);
  const color = gaugeColor(clamped);

  return (
    <div
      className={cn('relative inline-flex items-center justify-center', className)}
      role="meter"
      aria-valuenow={clamped}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={`Risk score ${clamped} out of 100 — ${riskScoreLabel(clamped)}`}
    >
      <svg width={SIZE} height={SIZE} className="-rotate-90">
        <circle
          cx={SIZE / 2}
          cy={SIZE / 2}
          r={RADIUS}
          fill="none"
          stroke="hsl(var(--border))"
          strokeWidth={STROKE}
        />
        <circle
          cx={SIZE / 2}
          cy={SIZE / 2}
          r={RADIUS}
          fill="none"
          stroke={color}
          strokeWidth={STROKE}
          strokeLinecap="round"
          strokeDasharray={CIRCUMFERENCE}
          strokeDashoffset={offset}
          style={{
            transition: 'stroke-dashoffset 0.8s cubic-bezier(0.4, 0, 0.2, 1), stroke 0.3s',
            filter: `drop-shadow(0 0 6px ${color.replace(')', ' / 0.45)')})`,
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={cn('text-2xl font-bold leading-none tabular-nums', gaugeTextClass(clamped))}>
          {clamped}
        </span>
        <span className="mt-0.5 text-[9px] font-semibold uppercase tracking-widest text-muted-foreground">
          {riskScoreLabel(clamped)}
        </span>
      </div>
    </div>
  );
}
