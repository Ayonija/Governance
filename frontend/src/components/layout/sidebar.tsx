'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard,
  MessageSquareCode,
  Bot,
  ServerCog,
  FileText,
  Settings,
  ShieldCheck,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const navSections = [
  {
    label: 'Overview',
    items: [{ href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard }],
  },
  {
    label: 'Scanners',
    items: [
      { href: '/prompt-scanner', label: 'Prompt Scanner', icon: MessageSquareCode },
      { href: '/agent-scanner', label: 'Agent Scanner', icon: Bot },
      { href: '/mcp-scanner', label: 'MCP Scanner', icon: ServerCog },
    ],
  },
  {
    label: 'Governance',
    items: [
      { href: '/reports', label: 'Reports', icon: FileText },
      { href: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex h-full w-60 flex-col border-r border-border/70 bg-card/40 backdrop-blur-sm">
      {/* Brand */}
      <div className="flex h-16 items-center gap-3 border-b border-border/70 px-5">
        <div className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-indigo-600 shadow-glow">
          <ShieldCheck className="h-[18px] w-[18px] text-white" />
        </div>
        <div className="leading-tight">
          <p className="text-sm font-semibold tracking-tight text-foreground">Governance</p>
          <p className="text-[10px] font-medium uppercase tracking-[0.18em] text-muted-foreground">
            Copilot
          </p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {navSections.map(section => (
          <div key={section.label}>
            <p className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-muted-foreground/70">
              {section.label}
            </p>
            <div className="space-y-0.5">
              {section.items.map(({ href, label, icon: Icon }) => {
                const active = pathname === href || pathname.startsWith(href + '/');
                return (
                  <Link
                    key={href}
                    href={href}
                    aria-current={active ? 'page' : undefined}
                    className={cn(
                      'group relative flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-all duration-150',
                      active
                        ? 'bg-gradient-to-r from-primary/15 to-primary/5 text-foreground'
                        : 'text-muted-foreground hover:bg-accent/60 hover:text-foreground',
                    )}
                  >
                    {/* Active indicator rail */}
                    <span
                      className={cn(
                        'absolute left-0 top-1/2 h-4 w-[3px] -translate-y-1/2 rounded-full bg-primary transition-all duration-200',
                        active ? 'opacity-100' : 'opacity-0 group-hover:opacity-30',
                      )}
                    />
                    <Icon
                      className={cn(
                        'h-4 w-4 shrink-0 transition-colors',
                        active ? 'text-primary' : 'text-muted-foreground group-hover:text-foreground',
                      )}
                    />
                    <span className="flex-1">{label}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Compliance posture mini-card */}
      <div className="mx-3 mb-3 rounded-lg border border-border/70 bg-gradient-to-br from-accent/50 to-transparent p-3">
        <div className="flex items-center justify-between">
          <p className="text-[11px] font-medium text-foreground">Compliance posture</p>
          <span className="text-[11px] font-semibold tabular-nums text-emerald-400">86%</span>
        </div>
        <div className="mt-2 h-1 overflow-hidden rounded-full bg-border">
          <div className="h-full w-[86%] rounded-full bg-gradient-to-r from-emerald-500 to-emerald-400" />
        </div>
        <p className="mt-1.5 text-[10px] text-muted-foreground">OWASP LLM Top 10 · 2 gaps open</p>
      </div>

      {/* User */}
      <div className="border-t border-border/70 p-3">
        <button className="flex w-full items-center gap-3 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-accent/60">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-violet-500/30 to-indigo-500/30 text-xs font-bold text-violet-300 ring-1 ring-violet-400/30">
            AY
          </div>
          <div className="min-w-0 flex-1 leading-tight">
            <p className="truncate text-xs font-medium text-foreground">Ayonija</p>
            <p className="truncate text-[10px] text-muted-foreground">AI Platform Engineer</p>
          </div>
        </button>
      </div>
    </aside>
  );
}
