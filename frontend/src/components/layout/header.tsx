'use client';

import { Bell, Search, LogOut } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/providers/auth-provider';

interface HeaderProps {
  title: string;
  description?: string;
}

const USE_MOCK = process.env.NEXT_PUBLIC_MOCK !== 'false';

export function Header({ title, description }: HeaderProps) {
  const { user, logout } = useAuth();

  return (
    <header className="sticky top-0 z-20 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-border/70 bg-background/75 px-6 backdrop-blur-md">
      <div className="min-w-0">
        <h1 className="truncate text-base font-semibold tracking-tight text-foreground">{title}</h1>
        {description && (
          <p className="truncate text-xs text-muted-foreground">{description}</p>
        )}
      </div>

      <div className="flex shrink-0 items-center gap-2.5">
        <button
          className="hidden h-9 w-60 items-center gap-2 rounded-lg border border-border/80 bg-card/60 px-3 text-sm text-muted-foreground transition-colors hover:border-border hover:bg-accent/50 sm:flex"
          aria-label="Search scans and findings"
        >
          <Search className="h-3.5 w-3.5" />
          <span className="flex-1 text-left text-xs">Search scans, findings…</span>
          <kbd className="rounded border border-border bg-muted px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
            ⌘K
          </kbd>
        </button>

        <Button variant="ghost" size="icon" className="relative h-9 w-9 rounded-lg">
          <Bell className="h-4 w-4" />
          <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-orange-500 ring-2 ring-background" />
        </Button>

        {USE_MOCK && (
          <div className="hidden items-center gap-1.5 rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1 sm:flex">
            <span className="h-1.5 w-1.5 animate-pulse-slow rounded-full bg-amber-400" />
            <span className="text-[11px] font-medium text-amber-400">Mock data</span>
          </div>
        )}

        {user && (
          <div className="flex items-center gap-2 pl-1">
            <span className="hidden max-w-[180px] truncate text-xs text-muted-foreground sm:inline">
              {user.email}
            </span>
            <Button
              variant="ghost"
              size="icon"
              className="h-9 w-9 rounded-lg"
              onClick={logout}
              aria-label="Sign out"
              title="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        )}
      </div>
    </header>
  );
}
