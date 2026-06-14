'use client';

import { useQuery } from '@tanstack/react-query';
import { getPolicyPacks } from '@/lib/api';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

export function PolicyPacksPanel() {
  const { data: packs = [] } = useQuery({ queryKey: ['policy-packs'], queryFn: getPolicyPacks });

  return (
    <div className="space-y-3">
      {packs.map(pack => (
        <Card key={pack.id} className={cn('transition-colors', pack.enabled && 'border-primary/30')}>
          <CardContent className="flex items-start gap-4 p-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <p className="text-sm font-medium text-foreground">{pack.name}</p>
                {pack.is_builtin && (
                  <Badge variant="outline" className="text-[10px] border-violet-500/20 text-violet-400 bg-violet-500/10">
                    Built-in
                  </Badge>
                )}
                <span className="text-[10px] text-muted-foreground">v{pack.version}</span>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">{pack.description}</p>
              <p className="mt-1.5 text-[10px] text-muted-foreground">{pack.rule_count} rules</p>
            </div>
            <label className="flex cursor-pointer items-center gap-2">
              <span className={cn('text-xs font-medium', pack.enabled ? 'text-primary' : 'text-muted-foreground')}>
                {pack.enabled ? 'Enabled' : 'Disabled'}
              </span>
              <div className={cn(
                'relative h-5 w-9 rounded-full transition-colors',
                pack.enabled ? 'bg-primary' : 'bg-muted',
              )}>
                <div className={cn(
                  'absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-transform',
                  pack.enabled ? 'translate-x-4' : 'translate-x-0.5',
                )} />
              </div>
            </label>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
