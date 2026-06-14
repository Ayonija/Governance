import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { formatDistanceToNow, format, parseISO } from 'date-fns';
import type { Severity, ScanStatus, ScanType, ApprovalStatus } from './types';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatRelativeTime(isoString: string): string {
  try {
    return formatDistanceToNow(parseISO(isoString), { addSuffix: true });
  } catch {
    return isoString;
  }
}

export function formatDateTime(isoString: string): string {
  try {
    return format(parseISO(isoString), 'MMM d, yyyy · HH:mm');
  } catch {
    return isoString;
  }
}

export function formatDate(isoString: string): string {
  try {
    return format(parseISO(isoString), 'MMM d, yyyy');
  } catch {
    return isoString;
  }
}

export function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)}s`;
  return `${Math.floor(ms / 60_000)}m ${Math.floor((ms % 60_000) / 1000)}s`;
}

export function riskScoreLabel(score: number): 'Critical' | 'High' | 'Medium' | 'Low' | 'None' {
  if (score >= 80) return 'Critical';
  if (score >= 60) return 'High';
  if (score >= 40) return 'Medium';
  if (score > 0) return 'Low';
  return 'None';
}

export function riskScoreColor(score: number): string {
  if (score >= 80) return 'text-red-400';
  if (score >= 60) return 'text-orange-400';
  if (score >= 40) return 'text-yellow-400';
  return 'text-blue-400';
}

export function severityColor(severity: Severity): string {
  const map: Record<Severity, string> = {
    critical: 'text-red-400',
    high: 'text-orange-400',
    medium: 'text-yellow-400',
    low: 'text-blue-400',
    info: 'text-slate-400',
  };
  return map[severity];
}

export function severityBg(severity: Severity): string {
  const map: Record<Severity, string> = {
    critical: 'bg-red-500/10 text-red-400 border-red-500/20',
    high: 'bg-orange-500/10 text-orange-400 border-orange-500/20',
    medium: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20',
    low: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
    info: 'bg-slate-500/10 text-slate-400 border-slate-500/20',
  };
  return map[severity];
}

export function statusColor(status: ScanStatus): string {
  const map: Record<ScanStatus, string> = {
    pending: 'text-slate-400',
    running: 'text-violet-400',
    complete: 'text-emerald-400',
    failed: 'text-red-400',
  };
  return map[status];
}

export function statusBg(status: ScanStatus): string {
  const map: Record<ScanStatus, string> = {
    pending: 'bg-slate-500/10 text-slate-400 border-slate-500/20',
    running: 'bg-violet-500/10 text-violet-400 border-violet-500/20',
    complete: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    failed: 'bg-red-500/10 text-red-400 border-red-500/20',
  };
  return map[status];
}

export function approvalStatusBg(status: ApprovalStatus): string {
  const map: Record<ApprovalStatus, string> = {
    pending: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    approved: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    rejected: 'bg-red-500/10 text-red-400 border-red-500/20',
  };
  return map[status];
}

export function scanTypeLabel(type: ScanType): string {
  const map: Record<ScanType, string> = {
    prompt: 'Prompt',
    mcp_server: 'MCP Server',
    agent_workflow: 'Agent Workflow',
  };
  return map[type];
}

export function totalFindings(summary: { critical: number; high: number; medium: number; low: number; info: number }): number {
  return summary.critical + summary.high + summary.medium + summary.low + summary.info;
}
