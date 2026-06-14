'use client';

import { useState } from 'react';
import { Copy, Trash2, Plus, KeyRound, Check } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { cn, formatDate, formatRelativeTime } from '@/lib/utils';
import { useQuery } from '@tanstack/react-query';
import { getApiKeys } from '@/lib/api';
import type { ApiKey } from '@/lib/types';

function ApiKeyRow({ apiKey }: { apiKey: ApiKey }) {
  const [copied, setCopied] = useState(false);
  const isRevoked = Boolean(apiKey.revoked_at);
  const isExpired = apiKey.expires_at ? new Date(apiKey.expires_at) < new Date() : false;

  function handleCopy() {
    navigator.clipboard.writeText(`gov_key_${apiKey.id.replace(/-/g, '')}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className={cn('flex items-start gap-4 rounded-md border border-border p-4', (isRevoked || isExpired) && 'opacity-50')}>
      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-muted">
        <KeyRound className="h-4 w-4 text-muted-foreground" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <p className="text-sm font-medium text-foreground">{apiKey.name}</p>
          {isRevoked && (
            <Badge variant="outline" className="text-[10px] border-red-500/20 text-red-400 bg-red-500/10">Revoked</Badge>
          )}
          {isExpired && !isRevoked && (
            <Badge variant="outline" className="text-[10px] border-orange-500/20 text-orange-400 bg-orange-500/10">Expired</Badge>
          )}
        </div>
        <div className="mt-1 flex flex-wrap gap-1">
          {apiKey.scopes.map(s => (
            <span key={s} className="rounded-full bg-muted px-2 py-0.5 text-[10px] font-mono text-muted-foreground">{s}</span>
          ))}
        </div>
        <div className="mt-1.5 flex gap-3 text-[11px] text-muted-foreground">
          <span>Created {formatDate(apiKey.created_at)}</span>
          {apiKey.last_used_at && <span>Last used {formatRelativeTime(apiKey.last_used_at)}</span>}
          {apiKey.expires_at && !isExpired && <span>Expires {formatDate(apiKey.expires_at)}</span>}
        </div>
      </div>
      <div className="flex shrink-0 gap-1">
        {!isRevoked && !isExpired && (
          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={handleCopy}>
            {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
          </Button>
        )}
        <Button variant="ghost" size="icon" className="h-8 w-8 text-red-400 hover:bg-red-500/10">
          <Trash2 className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}

export function ApiKeysPanel() {
  const [newKeyName, setNewKeyName] = useState('');
  const { data: keys = [] } = useQuery({ queryKey: ['api-keys'], queryFn: getApiKeys });

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Create New API Key</CardTitle>
          <CardDescription>Keys are shown once on creation. Store them securely — we never display the plaintext again.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-3">
            <div className="flex-1 space-y-1.5">
              <Label htmlFor="key-name">Key Name</Label>
              <Input
                id="key-name"
                placeholder="e.g. GitHub Actions prod"
                value={newKeyName}
                onChange={e => setNewKeyName(e.target.value)}
              />
            </div>
            <div className="flex items-end">
              <Button className="gap-2" disabled={!newKeyName.trim()}>
                <Plus className="h-4 w-4" /> Create
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="space-y-2">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Existing Keys</p>
        {keys.map(k => <ApiKeyRow key={k.id} apiKey={k} />)}
      </div>
    </div>
  );
}
