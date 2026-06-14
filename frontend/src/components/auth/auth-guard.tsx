'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { ShieldCheck } from 'lucide-react';
import { useAuth } from '@/providers/auth-provider';
import { getToken } from '@/lib/api';

/**
 * Gates authenticated pages. If there is no stored token, redirect to /login.
 * While the token is being validated (getMe), render a lightweight splash.
 */
export function AuthGuard({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { user, isLoading } = useAuth();
  const hasToken = getToken() !== null;

  useEffect(() => {
    if (!isLoading && !user && !hasToken) {
      router.replace('/login');
    }
  }, [isLoading, user, hasToken, router]);

  if (isLoading || (!user && hasToken)) {
    return (
      <div className="flex h-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-3 text-muted-foreground">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-indigo-600 shadow-glow">
            <ShieldCheck className="h-5 w-5 animate-pulse-slow text-white" />
          </div>
          <p className="text-xs">Authenticating…</p>
        </div>
      </div>
    );
  }

  if (!user && !hasToken) {
    return null; // redirect in flight
  }

  return <>{children}</>;
}
