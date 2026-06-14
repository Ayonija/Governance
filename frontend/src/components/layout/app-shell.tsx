import { Sidebar } from './sidebar';
import { Header } from './header';
import { AuthGuard } from '@/components/auth/auth-guard';

interface AppShellProps {
  children: React.ReactNode;
  title: string;
  description?: string;
}

export function AppShell({ children, title, description }: AppShellProps) {
  return (
    <AuthGuard>
      <div className="flex h-screen overflow-hidden bg-background">
        <Sidebar />
        <div className="flex flex-1 flex-col overflow-hidden">
          <Header title={title} description={description} />
          <main className="flex-1 overflow-y-auto">
            <div className="animate-enter mx-auto w-full max-w-[1440px] p-6">{children}</div>
          </main>
        </div>
      </div>
    </AuthGuard>
  );
}
